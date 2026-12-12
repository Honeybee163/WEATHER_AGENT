import os
import json
import re
from datetime import datetime
from dotenv import load_dotenv

from agents.shared_state import get_logger, load_state, update_state
from monitoring import store
from monitoring.llm_client import LLM_MODEL as GROQ_MODEL, LLM_TIMEOUT_SECONDS, call_llm

load_dotenv()

logger = get_logger("alert_agent")


# ---------------------------------------
# Configuration
# ---------------------------------------

# Fixed thresholds
# precipitation: mm per hour, wind_speed: m/s (10.8 m/s = 39 km/h),
# rain_probability: percent, temperature: degrees Celsius
THRESHOLDS = {
    "aqi_sensitive": 100,
    "aqi_unhealthy": 150,
    "aqi_hazardous": 300,
    "heat": 40,
    "cold": 5,
    "uv_high": 8,
    "uv_extreme": 11,
    "rain_light": 0.5,
    "rain_heavy": 7.6,
    "rain_likely": 70,
    "humidity_high": 85,
    "humidity_low": 20,
    "wind_strong": 10.8,
    "wind_gale": 17.2,
}

UNITS = {
    "temperature": "°C",
    "humidity": "%",
    "precipitation": "mm per hour",
    "rain_probability": "%",
    "aqi": "AQI",
    "uv_index": "UV index",
    "wind_speed": "m/s",
    "wind_direction": "degrees",
}

# The three groups every alert is written for
AUDIENCES = ["general_public", "sensitive_groups", "outdoor_workers"]

AUDIENCE_NAMES = {
    "general_public": "General public",
    "sensitive_groups": "Sensitive groups (children, elderly, asthma, heart conditions, pregnancy)",
    "outdoor_workers": "Outdoor workers (construction, delivery riders, farmers, traffic police)",
}

SEVERITY_ORDER = {"watch": 1, "warning": 2, "severe": 3}


def messages(general_public, sensitive_groups, outdoor_workers):

    return {
        "general_public": general_public,
        "sensitive_groups": sensitive_groups,
        "outdoor_workers": outdoor_workers,
    }


# (alert, forecast key, condition, severity, messages used when the LLM fails)
# Conditions of one metric never overlap. All six metrics are checked
# (wind direction is not dangerous alone, it is added to the wind alerts).
RULES = [
    (
        "Hazardous AQI", "aqi",
        lambda v: v > THRESHOLDS["aqi_hazardous"], "severe",
        messages(
            "Air quality is forecast to be hazardous (AQI {value:.0f}). Stay "
            "indoors, keep windows closed and avoid all outdoor activity.",
            "Air quality is forecast to be hazardous (AQI {value:.0f}). Stay "
            "indoors in a room with clean air, keep medicines at hand and "
            "call a doctor if breathing becomes difficult.",
            "Air quality is forecast to be hazardous (AQI {value:.0f}). Stop "
            "non-essential outdoor work. If work is unavoidable, wear a "
            "properly fitted N95 mask and take frequent breaks indoors."
        ),
    ),
    (
        "Unhealthy AQI", "aqi",
        lambda v: THRESHOLDS["aqi_unhealthy"] < v <= THRESHOLDS["aqi_hazardous"],
        "warning",
        messages(
            "Air quality is forecast to be unhealthy (AQI {value:.0f}). Limit "
            "outdoor activity and wear a mask outside.",
            "Air quality is forecast to be unhealthy (AQI {value:.0f}). "
            "Children, elderly people and people with asthma should stay "
            "indoors and keep their medicines close.",
            "Air quality is forecast to be unhealthy (AQI {value:.0f}). Wear "
            "an N95 mask at work, reduce heavy physical effort and rest in "
            "cleaner air often."
        ),
    ),
    (
        "Poor Air For Sensitive Groups", "aqi",
        lambda v: THRESHOLDS["aqi_sensitive"] < v <= THRESHOLDS["aqi_unhealthy"],
        "watch",
        messages(
            "Air quality is forecast to be poor (AQI {value:.0f}). Most people "
            "can continue normal activity, but long outdoor exercise is not "
            "advised.",
            "Air quality is forecast to be unhealthy for sensitive groups "
            "(AQI {value:.0f}). Limit time outdoors and keep windows closed.",
            "Air quality is forecast to be poor (AQI {value:.0f}). Take "
            "breaks away from traffic and dust, and wear a mask if you "
            "feel throat or chest irritation."
        ),
    ),
    (
        "Extreme Heat", "temperature",
        lambda v: v > THRESHOLDS["heat"], "warning",
        messages(
            "Extreme heat is forecast (about {value:.0f}°C). Drink plenty of "
            "water, avoid the afternoon sun and check on elderly neighbours.",
            "Extreme heat is forecast (about {value:.0f}°C). Stay in a cool "
            "room, drink water often and watch for dizziness or confusion.",
            "Extreme heat is forecast (about {value:.0f}°C). Work in the "
            "early morning or evening, rest in the shade every hour and "
            "drink water before you feel thirsty."
        ),
    ),
    (
        "Cold Wave", "temperature",
        lambda v: v < THRESHOLDS["cold"], "warning",
        messages(
            "Very cold weather is forecast (about {value:.0f}°C). Wear warm "
            "layers and use heaters safely, with some ventilation.",
            "Very cold weather is forecast (about {value:.0f}°C). Keep the "
            "home warm, wear layers and avoid going out early in the morning.",
            "Very cold weather is forecast (about {value:.0f}°C). Wear "
            "gloves and warm layers and take warm breaks, especially if you "
            "ride a motorbike."
        ),
    ),
    (
        "High UV Risk", "uv_index",
        lambda v: THRESHOLDS["uv_high"] <= v < THRESHOLDS["uv_extreme"],
        "warning",
        messages(
            "The UV index is forecast to be high ({value:.0f}). Use "
            "sunscreen, wear a hat and avoid direct sun around midday.",
            "The UV index is forecast to be high ({value:.0f}). Keep children "
            "and elderly people out of direct sun around midday.",
            "The UV index is forecast to be high ({value:.0f}). Cover your "
            "skin, wear a hat and sunglasses and take breaks in the shade."
        ),
    ),
    (
        "Extreme UV Risk", "uv_index",
        lambda v: v >= THRESHOLDS["uv_extreme"], "severe",
        messages(
            "The UV index is forecast to be extreme ({value:.0f}). Avoid "
            "the sun around midday and use strong sunscreen.",
            "The UV index is forecast to be extreme ({value:.0f}). Keep "
            "children and elderly people indoors around midday.",
            "The UV index is forecast to be extreme ({value:.0f}). Move heavy "
            "outdoor work away from midday and cover all exposed skin."
        ),
    ),
    (
        "Heavy Rain", "precipitation",
        lambda v: v >= THRESHOLDS["rain_heavy"], "severe",
        messages(
            "Heavy rain is forecast ({value:.1f} mm per hour). Avoid "
            "low-lying roads, expect waterlogging and travel only if "
            "necessary.",
            "Heavy rain is forecast ({value:.1f} mm per hour). Stay at home "
            "and plan ahead for medicines and food.",
            "Heavy rain is forecast ({value:.1f} mm per hour). Stop work in "
            "open areas, stay away from electric poles and flooded roads."
        ),
    ),
    (
        "Rain Expected", "precipitation",
        lambda v: THRESHOLDS["rain_light"] <= v < THRESHOLDS["rain_heavy"],
        "watch",
        messages(
            "Rain is forecast ({value:.1f} mm per hour). Keep an umbrella "
            "with you and drive carefully on wet roads.",
            "Rain is forecast ({value:.1f} mm per hour). Wet and cold "
            "weather can worsen breathing problems, so dress warmly.",
            "Rain is forecast ({value:.1f} mm per hour). Protect equipment, "
            "wear non-slip shoes and take care on wet surfaces."
        ),
    ),
    (
        "Rain Likely", "rain_probability",
        lambda v: v >= THRESHOLDS["rain_likely"], "watch",
        messages(
            "Rain is likely ({value:.0f}% chance). Plan your travel and keep "
            "an umbrella ready.",
            "Rain is likely ({value:.0f}% chance). Plan outings for dry "
            "hours and avoid getting wet.",
            "Rain is likely ({value:.0f}% chance). Plan outdoor tasks around "
            "the rain and keep rain gear ready."
        ),
    ),
    (
        "High Humidity", "humidity",
        lambda v: v > THRESHOLDS["humidity_high"], "watch",
        messages(
            "Humidity is forecast to be very high ({value:.0f}%). It will "
            "feel hotter than the temperature shows, so rest in the shade "
            "and drink water.",
            "Humidity is forecast to be very high ({value:.0f}%). Stay in a "
            "ventilated room and avoid heavy activity.",
            "Humidity is forecast to be very high ({value:.0f}%). Sweat "
            "dries slowly, so take more water and rest breaks."
        ),
    ),
    (
        "Very Dry Air", "humidity",
        lambda v: v < THRESHOLDS["humidity_low"], "watch",
        messages(
            "The air is forecast to be very dry ({value:.0f}% humidity). "
            "Drink water often and protect your skin and eyes.",
            "The air is forecast to be very dry ({value:.0f}% humidity). "
            "Dry air can irritate the chest, so drink water and keep the "
            "room air moist.",
            "The air is forecast to be very dry ({value:.0f}% humidity). "
            "Drink water often and cover your nose and mouth in dusty work."
        ),
    ),
    (
        "Gale Force Winds", "wind_speed",
        lambda v: v >= THRESHOLDS["wind_gale"], "severe",
        messages(
            "Very strong winds{wind_from} are forecast ({value:.1f} m/s). Stay "
            "indoors and stay away from trees, signboards and power lines.",
            "Very strong winds{wind_from} are forecast ({value:.1f} m/s). "
            "Stay indoors, windows closed, as dust will be in the air.",
            "Very strong winds{wind_from} are forecast ({value:.1f} m/s). Stop "
            "work at heights and with cranes, and secure loose materials."
        ),
    ),
    (
        "Strong Winds", "wind_speed",
        lambda v: THRESHOLDS["wind_strong"] <= v < THRESHOLDS["wind_gale"],
        "warning",
        messages(
            "Strong winds{wind_from} are forecast ({value:.1f} m/s). Secure "
            "loose objects outside and take care when riding or driving.",
            "Strong winds{wind_from} are forecast ({value:.1f} m/s). Dust can "
            "trigger breathing problems, so keep windows closed.",
            "Strong winds{wind_from} are forecast ({value:.1f} m/s). Secure "
            "tools and materials and take care when riding a motorbike."
        ),
    ),
]

RULE_BY_NAME = {rule[0]: rule for rule in RULES}

COMPASS = [
    "north", "north-north-east", "north-east", "east-north-east", "east",
    "east-south-east", "south-east", "south-south-east", "south",
    "south-south-west", "south-west", "west-south-west", "west",
    "west-north-west", "north-west", "north-north-west",
]


def compass(degrees):

    return COMPASS[int((degrees % 360) / 22.5 + 0.5) % 16]


# ---------------------------------------
# Step 1: Fixed threshold rules
# ---------------------------------------

def is_number(value):

    # NaN is not equal to itself
    return isinstance(value, (int, float)) and value == value


def check_alerts(forecast):

    return [detail["alert"] for detail in alert_details(forecast)]


def alert_details(forecast):

    details = []

    for name, key, condition, severity, _ in RULES:

        value = forecast.get(key)

        if is_number(value) and condition(value):
            details.append({
                "alert": name,
                "metric": key,
                "value": float(value),
                "severity": severity,
            })

    return details


def format_values(forecast, key):

    direction = forecast.get("wind_direction")

    return {
        "value": forecast[key],
        "wind_from": (
            f" from the {compass(direction)}" if is_number(direction) else ""
        ),
    }


# ---------------------------------------
# Step 2: Warnings from the LLM (Groq)
# ---------------------------------------

def extract_json(text):

    # The model may add text around the JSON
    start = text.find("{")
    end = text.rfind("}")

    if start == -1 or end == -1:
        raise ValueError("no JSON found in LLM response")

    return json.loads(text[start:end + 1])


def allowed_numbers(forecast):

    allowed = {24.0}

    for value in forecast.values():

        if is_number(value):

            for digits in (0, 1, 2):
                allowed.add(round(float(f"{value:.{digits}f}"), 2))

    for limit in THRESHOLDS.values():
        allowed.add(round(float(limit), 2))

    return allowed


def invented_numbers(text, allowed):

    return sorted({
        number for number in re.findall(r"\d+(?:\.\d+)?", text)
        if round(float(number), 2) not in allowed
    })


def build_prompt(forecast, alerts):

    values = "\n".join(
        f"- {key}: {value} {UNITS.get(key, '')}"
        for key, value in forecast.items()
    )

    audiences = "\n".join(
        f"- {key}: {text}" for key, text in AUDIENCE_NAMES.items()
    )

    return [
        {
            "role": "system",
            "content": (
                "You write short public safety warnings for the people "
                f"of {os.getenv('CITY_NAME', '').strip() or 'Lahore'}. "
                "Use simple, calm and clear "
                "language. Use only the numbers you are given, and write "
                "no other numbers."
            )
        },
        {
            "role": "user",
            "content": (
                f"Forecast for about 24 hours from now:\n{values}\n\n"
                f"Triggered alerts: {', '.join(alerts)}\n\n"
                f"Write each alert for three groups:\n{audiences}\n\n"
                "For each group write 1-2 sentences with one practical "
                "advice for that group. Reply with JSON only, in this "
                "form: {\"<exact alert name>\": {\"general_public\": "
                "\"...\", \"sensitive_groups\": \"...\", "
                "\"outdoor_workers\": \"...\"}}"
            )
        },
    ]


def make_validator(forecast, alerts):

    allowed = allowed_numbers(forecast)

    def validate(text):

        data = extract_json(text)

        valid = {}

        for name in alerts:

            entry = data.get(name)

            if not isinstance(entry, dict):
                continue

            texts = {
                audience: entry.get(audience) for audience in AUDIENCES
            }

            if not all(isinstance(t, str) and t.strip() for t in texts.values()):
                continue

            # The LLM must not invent weather numbers
            if any(invented_numbers(t, allowed) for t in texts.values()):
                logger.warning(f"LLM warning for '{name}' had an invented number")
                continue

            valid[name] = {a: t.strip() for a, t in texts.items()}

        if not valid:
            raise ValueError("no valid warning in the LLM answer")

        return valid

    return validate


# ---------------------------------------
# Step 3: Fallback templates
# ---------------------------------------

def template_warning(name, forecast):

    _, key, _, _, texts = RULE_BY_NAME[name]

    values = format_values(forecast, key)

    return {
        audience: text.format(**values) for audience, text in texts.items()
    }


def generate_warnings(forecast, alerts):

    if not alerts:
        return {}, "none"

    llm = {}

    result = call_llm(
        "alert_agent",
        build_prompt(forecast, alerts),
        max_tokens=2500,
        validator=make_validator(forecast, alerts),
        fallback="rule templates"
    )

    if result.ok:
        llm = result.value

    else:
        # Groq can fail for many reasons, the system must continue
        logger.error(
            f"LLM call failed, using templates - {result.error_type}: "
            f"{result.error}"
        )

    warnings = {}
    template_used = 0

    for name in alerts:

        if name in llm:
            warnings[name] = llm[name]

        else:
            warnings[name] = template_warning(name, forecast)
            template_used += 1

    if template_used == len(alerts):
        source = "template"

    elif template_used == 0:
        source = "llm"

    else:
        source = "llm + template"
        logger.warning(f"{template_used} warning(s) used the template")

    return warnings, source


# ---------------------------------------
# Main Alert Agent
# ---------------------------------------

def run_alert_agent(state=None):

    print("\nStarting Alert Agent...")

    state = load_state() if state is None else state

    forecast = state.get("forecast")

    if not forecast:

        logger.error("No forecast in the shared state, alerts skipped")

        return update_state(
            state,
            alerts=[],
            alert_details=[],
            warnings={},
            warning_source="none",
            alert_status="skipped"
        )

    details = alert_details(forecast)

    alerts = [detail["alert"] for detail in details]

    warnings, source = generate_warnings(forecast, alerts)

    print("\nAlerts:", alerts if alerts else "none")

    for name, texts in warnings.items():
        for audience in AUDIENCES:
            print(f"- {name} [{audience}]: {texts[audience]}")

    # Every issued alert is logged (alert history of the dashboard)
    for detail in details:

        store.append("alert_log", {
            "alert_id": store.new_id("alert-"),
            "alert_time": store.now_utc(),
            "forecast_time": state.get("forecast_time"),
            "target_time": state.get("target_time"),
            "alert": detail["alert"],
            "metric": detail["metric"],
            "forecast_value": detail["value"],
            "severity": detail["severity"],
            "source": source,
            **warnings[detail["alert"]],
        })

    return update_state(
        state,
        alerts=alerts,
        alert_details=details,
        warnings=warnings,
        warning_source=source,
        alerts_checked_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        alert_status="ok"
    )


if __name__ == "__main__":

    run_alert_agent()
    store.flush()
