"""
LLM fault injection: how do the Alert Agent and the Weather Report Agent
behave when the LLM fails in the ways that happen in real life?

A fake LLM client raises timeouts, rate limits (429), server errors (503),
returns broken JSON, or invents numbers. For every scenario the script
reports what the agents produced and what was logged. It uses a temporary
log folder and no network, so it can be run anywhere:

    python -m reports.fault_injection            # prints the table
    python -m reports.fault_injection --write    # also writes docs/fault_injection.md
"""

import os
import sys
import json
import time
import tempfile

# Temporary logs: set before the project modules are imported
os.environ["MIRROR_DIR"] = tempfile.mkdtemp(prefix="fault_")
os.environ["AGENT_LOG_PATH"] = os.path.join(os.environ["MIRROR_DIR"], "agents.log")
os.environ["DISABLE_HOPSWORKS"] = "1"
os.environ.pop("LLM_DISABLED", None)

import pandas as pd

from monitoring import llm_client, store
from agents import alert_agent, weather_report_agent
from agents.alert_agent import AUDIENCES, check_alerts

OUTPUT_PATH = os.getenv("FAULT_REPORT", "../docs/fault_injection.md")

FORECAST = {
    "temperature": 42.0, "humidity": 15.0, "precipitation": 0.0,
    "rain_probability": 80.0, "aqi": 320.0, "uv_index": 11.5,
    "wind_speed": 11.0, "wind_direction": 300.0,
}


class Fake:
    # Answers from a list of items; an exception item is raised
    def __init__(self, items, error_every_time=None):
        self.items, self.error, self.calls = list(items), error_every_time, []
        self.chat = self
        self.completions = self

    def create(self, **kwargs):
        self.calls.append(kwargs["model"])
        if self.error:
            raise self.error
        item = self.items.pop(0) if len(self.items) > 1 else self.items[0]
        if isinstance(item, Exception):
            raise item
        message = type("M", (), {"content": item})
        return type("R", (), {"choices": [type("C", (), {"message": message})]})


def good_alert_json():
    texts = {}
    for name in check_alerts(FORECAST):
        texts[name] = {a: "Please stay safe and follow local advice." for a in AUDIENCES}
    return json.dumps(texts)


def good_report():
    # A report that passes the validation: the agent's own template
    values = weather_report_agent.get_forecast_values(FORECAST)
    alerts = check_alerts(FORECAST)
    warnings = {n: {a: "Stay safe." for a in AUDIENCES} for n in alerts}
    return weather_report_agent.template_report(values, alerts, warnings)


def bad_alert_json():
    data = json.loads(good_alert_json())
    first = next(iter(data))
    data[first] = {a: "It will be 99 degrees." for a in AUDIENCES}
    return json.dumps(data)


class RateLimit(Exception):
    pass


SCENARIOS = [
    ("LLM healthy", lambda: Fake([good_alert_json()]), lambda: Fake([good_report()])),
    ("Main model overloaded (503), backup model answers",
     lambda: Fake([RuntimeError("503 service unavailable"), good_alert_json()]),
     lambda: Fake([RuntimeError("503 service unavailable"), good_report()])),
    ("Rate limit (429) on every model",
     lambda: Fake([], RateLimit("429 rate limit exceeded")),
     lambda: Fake([], RateLimit("429 rate limit exceeded"))),
    ("Timeout on every model",
     lambda: Fake([], TimeoutError("timed out")),
     lambda: Fake([], TimeoutError("timed out"))),
    ("Answer is not JSON / has no sections",
     lambda: Fake(["Sorry, I cannot help with that."]),
     lambda: Fake(["Tomorrow will be hot."])),
    ("LLM invents a number (validation)",
     lambda: Fake([bad_alert_json()]),
     lambda: Fake(["Lahore will see 77 degrees. Weather overview ..."])),
    ("API key missing (no call is possible)", None, None),
]


def valid_alerts(state):
    names = state.get("alerts", [])
    warnings = state.get("warnings", {})
    return bool(names) and all(
        set(warnings.get(n, {})) == set(AUDIENCES)
        and all(len(t) > 10 for t in warnings[n].values())
        for n in names
    )


def valid_report(state):
    text = state.get("weather_report", "").lower()
    return all(section.lower() in text for section in weather_report_agent.SECTIONS)


ORIGINAL_MAKE_CLIENT = llm_client.make_client


def run_scenario(name, alert_client, report_client):

    store.reset_buffer()

    for table in ("agent_call_log", "llm_failure_log"):
        path = store.local_path(table)
        if os.path.exists(path):
            os.remove(path)

    started = time.perf_counter()

    # No key: the real client factory runs and refuses (no call is made)
    if alert_client is None:
        os.environ.pop("GROQ_API_KEY", None)
        llm_client.make_client = ORIGINAL_MAKE_CLIENT
    else:
        alert = alert_client()
        llm_client.make_client = lambda: alert

    state = alert_agent.run_alert_agent({"forecast": FORECAST})

    if report_client is not None:
        report = report_client()
        llm_client.make_client = lambda: report

    state = weather_report_agent.run_weather_report_agent(state)

    elapsed = time.perf_counter() - started

    calls = store.read_local("agent_call_log")

    return {
        "scenario": name,
        "alert texts by": state.get("warning_source"),
        "report by": state.get("report_source"),
        "LLM calls": len(calls),
        "failed calls": int((calls["status"] == "failed").sum()) if len(calls) else 0,
        "valid alerts": valid_alerts(state),
        "valid report": valid_report(state),
    }


def main():

    import io
    import contextlib

    # No waiting between attempts in this offline test
    llm_client.time.sleep = lambda seconds: None

    rows = []

    for name, alert_client, report_client in SCENARIOS:

        with contextlib.redirect_stdout(io.StringIO()):
            row = run_scenario(name, alert_client, report_client)

        rows.append(row)

    table = pd.DataFrame(rows)

    text = (
        "### LLM fault injection (offline, reproducible)\n\n"
        "Fake LLM client, one scenario per row, both agents. `valid alerts` = "
        "every alert has texts for the general public, sensitive groups and "
        "outdoor workers; `valid report` = the news-style report has all four "
        "sections. The main model is tried first, then the backup models, "
        "then the template.\n\n"
        + table.to_markdown(index=False)
        + "\n"
    )

    print(text)

    if "--write" in sys.argv:
        os.makedirs(os.path.dirname(OUTPUT_PATH) or ".", exist_ok=True)
        with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
            file.write(text)
        print(f"Saved {OUTPUT_PATH}")

    return bool(table["valid alerts"].all() and table["valid report"].all())


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
