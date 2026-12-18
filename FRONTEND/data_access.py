# """
# Data of the dashboard, with a fallback chain.

# 1. live    : the Hopsworks Feature Store (needs HOPSWORKS_API_KEY and
#              HOPSWORKS_PROJECT in the Streamlit secrets or the environment).
# 2. mirror  : when Hopsworks cannot be reached, the real data of the GitHub
#              branch `data-mirror` (written by every hourly run). Needs
#              GITHUB_REPOSITORY (owner/name), and GITHUB_TOKEN for a private
#              repository.
# 3. demo    : synthetic data, clearly marked, so the dashboard can be tried
#              and tested without any account.
# """

# import os
# import json
# from pathlib import Path

# import io
# import numpy as np
# import pandas as pd
# import requests

# ROOT = Path(__file__).resolve().parents[1]
# ARTIFACTS = ROOT / "artifacts"
# DEMO_ARTIFACTS = Path(__file__).resolve().parent / "demo_artifacts"

# TABLES = [
#     "agent_call_log", "llm_failure_log", "drift_log", "drift_checks",
#     "agent_run_log", "alert_log", "training_runs", "fallback_log",
#     "weather_report_log",
# ]

# MIRROR_BRANCH = "data-mirror"

# # Used when GITHUB_REPOSITORY is not set in the secrets
# DEFAULT_REPOSITORY = "Honeybee163/WEATHER_AGENT"

# TIMEZONE = "Asia/Karachi"

# # column of the Feature Store -> name used by the dashboard
# OBS_COLUMNS = {
#     "temperature": "temperature", "humidity": "humidity",
#     "precipitation": "precipitation", "rain_probability": "rain_probability",
#     "uv_index": "uv_index", "wind_speed": "wind_speed",
#     "wind_direction": "wind_direction", "aqi": "AQI",
#     "pm25": "PM2.5", "pm10": "PM10",
# }


# def secret(name):

#     try:
#         import streamlit as st
#         if name in st.secrets:
#             return str(st.secrets[name])
#     except Exception:
#         pass

#     return os.getenv(name, "")


# def mirror_enabled():

#     # The mirror needs no key for a public repository
#     return os.getenv("DISABLE_MIRROR") != "1"


# def live_enabled():

#     return bool(secret("HOPSWORKS_API_KEY") and secret("HOPSWORKS_PROJECT"))


# def artifacts_dir():

#     return ARTIFACTS if (ARTIFACTS / "model_comparison.csv").exists() or (
#         ARTIFACTS / "eda.json").exists() else DEMO_ARTIFACTS


# def read_artifact_csv(name):

#     path = artifacts_dir() / name

#     return pd.read_csv(path) if path.exists() else pd.DataFrame()


# def read_artifact_json(name):

#     path = artifacts_dir() / name

#     return json.loads(path.read_text()) if path.exists() else {}


# # ---------------------------------------
# # Live data
# # ---------------------------------------

# def read_group(feature_store, name, version):

#     group = feature_store.get_feature_group(name, version=version)

#     try:
#         return group.read()
#     except Exception:
#         return group.read(read_options={"use_hive": True})


# def load_live():

#     os.environ.setdefault("HOPSWORKS_HOSTNAME_VERIFICATION", "False")

#     import hopsworks

#     project = hopsworks.login(
#         project=secret("HOPSWORKS_PROJECT").strip(),
#         api_key_value=secret("HOPSWORKS_API_KEY").strip()
#     )

#     feature_store = project.get_feature_store()

#     data = {}

#     observations = read_group(feature_store, "weather_features", 2)

#     data["observations"] = observations.sort_values("timestamp").reset_index(drop=True)

#     try:
#         data["ledger"] = read_group(feature_store, "forecast_ledger", 2)
#     except Exception:
#         data["ledger"] = pd.DataFrame()

#     try:
#         state = read_group(feature_store, "agent_state", 1)
#         data["state"] = json.loads(
#             state.sort_values("updated_at").iloc[-1]["state_json"]
#         )
#     except Exception:
#         data["state"] = {}

#     for table in TABLES:
#         try:
#             data[table] = read_group(feature_store, table, 1)
#         except Exception:
#             data[table] = pd.DataFrame()

#     data["mode"] = "live"

#     return data


# # ---------------------------------------
# # GitHub mirror (fallback of Hopsworks)
# # ---------------------------------------

# def mirror_get(path):

#     # MIRROR_LOCAL_DIR: a local copy of the mirror (development, tests)
#     local = os.getenv("MIRROR_LOCAL_DIR")

#     if local:
#         return (Path(local) / path).read_text(encoding="utf-8")

#     repository = secret("GITHUB_REPOSITORY").strip() or DEFAULT_REPOSITORY

#     token = secret("GITHUB_TOKEN").strip()

#     headers = {"Authorization": f"token {token}"} if token else {}

#     response = requests.get(
#         f"https://raw.githubusercontent.com/{repository}/{MIRROR_BRANCH}/{path}",
#         headers=headers,
#         timeout=20
#     )

#     response.raise_for_status()

#     return response.text


# def mirror_csv(path, required=False):

#     try:
#         return pd.read_csv(io.StringIO(mirror_get(path)))

#     except Exception:

#         if required:
#             raise

#         return pd.DataFrame()


# def load_mirror():

#     data = {}

#     observations = mirror_csv("observations.csv", required=True)

#     data["observations"] = observations.sort_values(
#         "timestamp"
#     ).reset_index(drop=True)

#     try:
#         data["state"] = json.loads(mirror_get("agent_state.json"))
#     except Exception:
#         data["state"] = {}

#     data["ledger"] = mirror_csv("tables/forecast_ledger.csv")

#     for table in TABLES:
#         data[table] = mirror_csv(f"tables/{table}.csv")

#     data["mode"] = "mirror"

#     return data


# # ---------------------------------------
# # Demo data
# # ---------------------------------------

# def load_demo():

#     rng = np.random.default_rng(3)

#     end = pd.Timestamp.now(tz="UTC").floor("h")

#     hours = pd.date_range(end=end, periods=24 * 21, freq="1h")
#     hour = hours.hour.to_numpy()
#     n = len(hours)

#     temperature = 18 + 6 * np.sin(2 * np.pi * (hour - 9) / 24) + rng.normal(0, 1, n)

#     obs = pd.DataFrame({
#         "timestamp": hours,
#         "temperature": temperature,
#         "humidity": np.clip(60 - 2 * (temperature - 18) + rng.normal(0, 4, n), 10, 100),
#         "precipitation": np.where(rng.random(n) < 0.04, rng.gamma(1.5, 1.2, n), 0),
#         "rain_probability": np.nan,
#         "uv_index": np.where((hour < 7) | (hour > 17), 0, 5 * np.sin(np.pi * (hour - 6) / 12)),
#         "wind_speed": rng.gamma(2, 1.3, n),
#         "wind_direction": (280 + rng.normal(0, 30, n)) % 360,
#         "AQI": np.clip(170 + 40 * np.cos(2 * np.pi * (hour - 4) / 24) + rng.normal(0, 20, n), 30, 450),
#     })

#     last = obs.iloc[-1]

#     forecast = {
#         "temperature": 17.2, "humidity": 58.0, "precipitation": 0.0,
#         "rain_probability": 22.0, "aqi": 182.0, "uv_index": 0.0,
#         "wind_speed": 2.9, "wind_direction": 292.0,
#     }

#     warnings = {
#         "Unhealthy AQI": {
#             "general_public": "DEMO: Air quality is forecast to be unhealthy (AQI 182). Limit outdoor activity.",
#             "sensitive_groups": "DEMO: Children, elderly people and people with asthma should stay indoors.",
#             "outdoor_workers": "DEMO: Wear an N95 mask and rest in cleaner air often.",
#         }
#     }

#     state = {
#         "updated_at": end.strftime("%Y-%m-%d %H:%M:%S"),
#         "forecast": forecast,
#         "forecast_time": str(end),
#         "target_time": str(end + pd.Timedelta(hours=24)),
#         "forecast_models": {m: "demo" for m in forecast},
#         "alerts": list(warnings),
#         "alert_details": [{"alert": "Unhealthy AQI", "metric": "aqi", "value": 182, "severity": "warning"}],
#         "warnings": warnings,
#         "warning_source": "template",
#         "weather_report": "DEMO DATA - no Hopsworks keys are set.\n\nTomorrow in Lahore: cool and dry with poor air quality.",
#         "report_source": "template",
#         "report_generated_at": str(end),
#     }

#     now = end.isoformat()

#     def frame(rows):
#         return pd.DataFrame(rows)

#     data = {
#         "observations": obs,
#         "state": state,
#         "ledger": frame([
#             {"forecast_time": end - pd.Timedelta(hours=h + 24 * d), "target_time": end - pd.Timedelta(hours=h) + pd.Timedelta(hours=0),
#              "metric": "temperature", "forecast": 18 + rng.normal(0, 1.5), "unit": "°C",
#              "model_name": "temperature_model", "model_version": 1}
#             for d in range(1) for h in range(0, 120, 6)
#         ]),
#         "agent_run_log": frame([
#             {"run_key": f"r{i}-{a}", "run_id": f"r{i}", "trigger": "alert_check", "agent": a,
#              "status": "ok", "started_at": end - pd.Timedelta(hours=i), "duration_seconds": 1.5 + i % 3,
#              "message": "demo"} for i in range(6) for a in ("forecast", "alert")
#         ]),
#         "agent_call_log": frame([
#             {"call_id": f"c{i}", "call_time": end - pd.Timedelta(hours=i), "agent": "alert_agent",
#              "provider": "groq", "model": "demo", "attempt": 1, "prompt": "demo", "response": "demo",
#              "latency_seconds": 1.2 + 0.1 * i, "status": "failed" if i == 2 else "success",
#              "error": "TimeoutError: timed out" if i == 2 else ""} for i in range(8)
#         ]),
#         "llm_failure_log": frame([{
#             "failure_id": "f1", "failure_time": end - pd.Timedelta(hours=2), "call_id": "c2",
#             "agent": "alert_agent", "model": "demo", "error_type": "timeout",
#             "error": "TimeoutError: timed out", "latency_seconds": 30.0, "fallback": "rule templates"}]),
#         "alert_log": frame([{
#             "alert_id": "a1", "alert_time": end, "forecast_time": end, "target_time": end + pd.Timedelta(hours=24),
#             "alert": "Unhealthy AQI", "metric": "aqi", "forecast_value": 182, "severity": "warning",
#             "source": "template", **warnings["Unhealthy AQI"]}]),
#         "drift_log": frame([{
#             "drift_id": "d1", "event_time": end - pd.Timedelta(days=1), "metric": "AQI", "drift_type": "data",
#             "score": 0.41, "threshold": 0.25, "action_taken": "demo", "detail": "PSI"}]),
#         "drift_checks": frame([
#             {"check_id": f"k{i}{m}", "check_time": end - pd.Timedelta(days=i), "metric": m, "drift_type": "data",
#              "score": abs(rng.normal(0.12, 0.08)), "threshold": 0.25, "drifted": 0, "detail": ""}
#             for i in range(7) for m in ("temperature", "humidity", "AQI", "PM2.5")
#         ]),
#         "training_runs": frame([{
#             "run_id": "t1", "started_at": end - pd.Timedelta(hours=10), "trigger": "daily", "request_id": "",
#             "rows": 2100, "duration_seconds": 420, "status": "ok", "decisions_json": "[]"}]),
#         "mode": "demo",
#     }

#     return data


"""
Data of the dashboard, with a fallback chain.

1. live    : the Hopsworks Feature Store (needs HOPSWORKS_API_KEY and
             HOPSWORKS_PROJECT in the Streamlit secrets or the environment).
2. mirror  : when Hopsworks cannot be reached, the real data of the GitHub
             branch `data-mirror` (written by every hourly run). Needs
             GITHUB_REPOSITORY (owner/name), and GITHUB_TOKEN for a private
             repository.
3. demo    : synthetic data, clearly marked, so the dashboard can be tried
             and tested without any account.
"""

import os
import json
from pathlib import Path

import io
import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "artifacts"

# One line with a UTC time, for example 2026-12-18T08:00:00Z. Log entries
# (LLM calls, failures, fallbacks, agent runs, drift) before this time are
# hidden, so that new errors are easy to see after a fix. Nothing is deleted.
LOG_RESET_FILE = ROOT / "log_reset.txt"

# table -> its time column
RESET_TABLES = {
    "agent_call_log": "call_time",
    "llm_failure_log": "failure_time",
    "fallback_log": "event_time",
    "agent_run_log": "started_at",
    "drift_log": "event_time",
    "drift_checks": "check_time",
}
DEMO_ARTIFACTS = Path(__file__).resolve().parent / "demo_artifacts"

TABLES = [
    "agent_call_log", "llm_failure_log", "drift_log", "drift_checks",
    "agent_run_log", "alert_log", "training_runs", "fallback_log",
    "weather_report_log",
]

MIRROR_BRANCH = "data-mirror"

# Used when GITHUB_REPOSITORY is not set in the secrets
DEFAULT_REPOSITORY = "Honeybee163/WEATHER_AGENT"

TIMEZONE = "Asia/Karachi"

# column of the Feature Store -> name used by the dashboard
OBS_COLUMNS = {
    "temperature": "temperature", "humidity": "humidity",
    "precipitation": "precipitation", "rain_probability": "rain_probability",
    "uv_index": "uv_index", "wind_speed": "wind_speed",
    "wind_direction": "wind_direction", "aqi": "AQI",
    "pm25": "PM2.5", "pm10": "PM10",
}


def secret(name):

    try:
        import streamlit as st
        if name in st.secrets:
            return str(st.secrets[name])
    except Exception:
        pass

    return os.getenv(name, "")


def log_reset_time():

    # The reset time (UTC), or None (no file, empty file or unreadable)
    try:
        text = LOG_RESET_FILE.read_text(encoding="utf-8").strip()

        if not text:
            return None

        stamp = pd.Timestamp(text)

        return stamp.tz_localize("UTC") if stamp.tzinfo is None else stamp.tz_convert("UTC")

    except Exception:
        return None


def apply_reset(data, since):

    # A copy of the data without the log entries before `since`
    result = dict(data)

    for table, column in RESET_TABLES.items():

        frame = data.get(table)

        if frame is None or frame.empty or column not in frame:
            continue

        times = pd.to_datetime(frame[column], utc=True, errors="coerce")

        result[table] = frame[times >= since].reset_index(drop=True)

    return result


def mirror_enabled():

    # The mirror needs no key for a public repository
    return os.getenv("DISABLE_MIRROR") != "1"


def live_enabled():

    return bool(secret("HOPSWORKS_API_KEY") and secret("HOPSWORKS_PROJECT"))


def artifacts_dir():

    return ARTIFACTS if (ARTIFACTS / "model_comparison.csv").exists() or (
        ARTIFACTS / "eda.json").exists() else DEMO_ARTIFACTS


def read_artifact_csv(name):

    path = artifacts_dir() / name

    return pd.read_csv(path) if path.exists() else pd.DataFrame()


def read_artifact_json(name):

    path = artifacts_dir() / name

    return json.loads(path.read_text()) if path.exists() else {}


# ---------------------------------------
# Live data
# ---------------------------------------

def read_group(feature_store, name, version):

    group = feature_store.get_feature_group(name, version=version)

    try:
        return group.read()
    except Exception:
        return group.read(read_options={"use_hive": True})


def load_live():

    os.environ.setdefault("HOPSWORKS_HOSTNAME_VERIFICATION", "False")

    import hopsworks

    project = hopsworks.login(
        project=secret("HOPSWORKS_PROJECT").strip(),
        api_key_value=secret("HOPSWORKS_API_KEY").strip()
    )

    feature_store = project.get_feature_store()

    data = {}

    observations = read_group(feature_store, "weather_features", 2)

    data["observations"] = observations.sort_values("timestamp").reset_index(drop=True)

    try:
        data["ledger"] = read_group(feature_store, "forecast_ledger", 2)
    except Exception:
        data["ledger"] = pd.DataFrame()

    try:
        state = read_group(feature_store, "agent_state", 1)
        data["state"] = json.loads(
            state.sort_values("updated_at").iloc[-1]["state_json"]
        )
    except Exception:
        data["state"] = {}

    for table in TABLES:
        try:
            data[table] = read_group(feature_store, table, 1)
        except Exception:
            data[table] = pd.DataFrame()

    data["mode"] = "live"

    return data


# ---------------------------------------
# GitHub mirror (fallback of Hopsworks)
# ---------------------------------------

def mirror_get(path):

    # MIRROR_LOCAL_DIR: a local copy of the mirror (development, tests)
    local = os.getenv("MIRROR_LOCAL_DIR")

    if local:
        return (Path(local) / path).read_text(encoding="utf-8")

    repository = secret("GITHUB_REPOSITORY").strip() or DEFAULT_REPOSITORY

    token = secret("GITHUB_TOKEN").strip()

    headers = {"Authorization": f"token {token}"} if token else {}

    response = requests.get(
        f"https://raw.githubusercontent.com/{repository}/{MIRROR_BRANCH}/{path}",
        headers=headers,
        timeout=20
    )

    response.raise_for_status()

    return response.text


def mirror_csv(path, required=False):

    try:
        return pd.read_csv(io.StringIO(mirror_get(path)))

    except Exception:

        if required:
            raise

        return pd.DataFrame()


def load_mirror():

    data = {}

    observations = mirror_csv("observations.csv", required=True)

    data["observations"] = observations.sort_values(
        "timestamp"
    ).reset_index(drop=True)

    try:
        data["state"] = json.loads(mirror_get("agent_state.json"))
    except Exception:
        data["state"] = {}

    data["ledger"] = mirror_csv("tables/forecast_ledger.csv")

    for table in TABLES:
        data[table] = mirror_csv(f"tables/{table}.csv")

    data["mode"] = "mirror"

    return data


# ---------------------------------------
# Demo data
# ---------------------------------------

def load_demo():

    rng = np.random.default_rng(3)

    end = pd.Timestamp.now(tz="UTC").floor("h")

    hours = pd.date_range(end=end, periods=24 * 21, freq="1h")
    hour = hours.hour.to_numpy()
    n = len(hours)

    temperature = 18 + 6 * np.sin(2 * np.pi * (hour - 9) / 24) + rng.normal(0, 1, n)

    obs = pd.DataFrame({
        "timestamp": hours,
        "temperature": temperature,
        "humidity": np.clip(60 - 2 * (temperature - 18) + rng.normal(0, 4, n), 10, 100),
        "precipitation": np.where(rng.random(n) < 0.04, rng.gamma(1.5, 1.2, n), 0),
        "rain_probability": np.nan,
        "uv_index": np.where((hour < 7) | (hour > 17), 0, 5 * np.sin(np.pi * (hour - 6) / 12)),
        "wind_speed": rng.gamma(2, 1.3, n),
        "wind_direction": (280 + rng.normal(0, 30, n)) % 360,
        "AQI": np.clip(170 + 40 * np.cos(2 * np.pi * (hour - 4) / 24) + rng.normal(0, 20, n), 30, 450),
    })

    last = obs.iloc[-1]

    forecast = {
        "temperature": 17.2, "humidity": 58.0, "precipitation": 0.0,
        "rain_probability": 22.0, "aqi": 182.0, "uv_index": 0.0,
        "wind_speed": 2.9, "wind_direction": 292.0,
    }

    warnings = {
        "Unhealthy AQI": {
            "general_public": "DEMO: Air quality is forecast to be unhealthy (AQI 182). Limit outdoor activity.",
            "sensitive_groups": "DEMO: Children, elderly people and people with asthma should stay indoors.",
            "outdoor_workers": "DEMO: Wear an N95 mask and rest in cleaner air often.",
        }
    }

    state = {
        "updated_at": end.strftime("%Y-%m-%d %H:%M:%S"),
        "forecast": forecast,
        "forecast_time": str(end),
        "target_time": str(end + pd.Timedelta(hours=24)),
        "forecast_models": {m: "demo" for m in forecast},
        "alerts": list(warnings),
        "alert_details": [{"alert": "Unhealthy AQI", "metric": "aqi", "value": 182, "severity": "warning"}],
        "warnings": warnings,
        "warning_source": "template",
        "weather_report": "DEMO DATA - no Hopsworks keys are set.\n\nTomorrow in Lahore: cool and dry with poor air quality.",
        "report_source": "template",
        "report_generated_at": str(end),
    }

    now = end.isoformat()

    def frame(rows):
        return pd.DataFrame(rows)

    data = {
        "observations": obs,
        "state": state,
        "ledger": frame([
            {"forecast_time": end - pd.Timedelta(hours=h + 24 * d), "target_time": end - pd.Timedelta(hours=h) + pd.Timedelta(hours=0),
             "metric": "temperature", "forecast": 18 + rng.normal(0, 1.5), "unit": "°C",
             "model_name": "temperature_model", "model_version": 1}
            for d in range(1) for h in range(0, 120, 6)
        ]),
        "agent_run_log": frame([
            {"run_key": f"r{i}-{a}", "run_id": f"r{i}", "trigger": "alert_check", "agent": a,
             "status": "ok", "started_at": end - pd.Timedelta(hours=i), "duration_seconds": 1.5 + i % 3,
             "message": "demo"} for i in range(6) for a in ("forecast", "alert")
        ]),
        "agent_call_log": frame([
            {"call_id": f"c{i}", "call_time": end - pd.Timedelta(hours=i), "agent": "alert_agent",
             "provider": "groq", "model": "demo", "attempt": 1, "prompt": "demo", "response": "demo",
             "latency_seconds": 1.2 + 0.1 * i, "status": "failed" if i == 2 else "success",
             "error": "TimeoutError: timed out" if i == 2 else ""} for i in range(8)
        ]),
        "llm_failure_log": frame([{
            "failure_id": "f1", "failure_time": end - pd.Timedelta(hours=2), "call_id": "c2",
            "agent": "alert_agent", "model": "demo", "error_type": "timeout",
            "error": "TimeoutError: timed out", "latency_seconds": 30.0, "fallback": "rule templates"}]),
        "alert_log": frame([{
            "alert_id": "a1", "alert_time": end, "forecast_time": end, "target_time": end + pd.Timedelta(hours=24),
            "alert": "Unhealthy AQI", "metric": "aqi", "forecast_value": 182, "severity": "warning",
            "source": "template", **warnings["Unhealthy AQI"]}]),
        "drift_log": frame([{
            "drift_id": "d1", "event_time": end - pd.Timedelta(days=1), "metric": "AQI", "drift_type": "data",
            "score": 0.41, "threshold": 0.25, "action_taken": "demo", "detail": "PSI"}]),
        "drift_checks": frame([
            {"check_id": f"k{i}{m}", "check_time": end - pd.Timedelta(days=i), "metric": m, "drift_type": "data",
             "score": abs(rng.normal(0.12, 0.08)), "threshold": 0.25, "drifted": 0, "detail": ""}
            for i in range(7) for m in ("temperature", "humidity", "AQI", "PM2.5")
        ]),
        "training_runs": frame([{
            "run_id": "t1", "started_at": end - pd.Timedelta(hours=10), "trigger": "daily", "request_id": "",
            "rows": 2100, "duration_seconds": 420, "status": "ok", "decisions_json": "[]"}]),
        "mode": "demo",
    }

    return data