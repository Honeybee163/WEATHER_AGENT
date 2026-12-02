"""
Log tables of the system.

Every table is written twice:
  1. a local CSV copy (data/processed/logs/<table>.csv), so nothing is lost
     when Hopsworks is down, and
  2. the Hopsworks Feature Store (one feature group per table).

Rows are collected in memory and sent to Hopsworks by flush(), so one
workflow run makes one insert per table, not one insert per row.
Nothing in this file may crash an agent: every Hopsworks error is logged
and the run continues.
"""

import os
import json
import logging
import uuid
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger("store")

LOG_DIR = "data/processed/logs"

# table -> primary key, event time column, schema (column -> type)
# Types: str, float, int, time (UTC timestamp)
TABLES = {
    # Every LLM call (prompt, response, latency, status)
    "agent_call_log": {
        "primary_key": ["call_id"],
        "event_time": "call_time",
        "schema": {
            "call_id": "str", "call_time": "time", "agent": "str",
            "provider": "str", "model": "str", "attempt": "int",
            "prompt": "str", "response": "str", "latency_seconds": "float",
            "status": "str", "error": "str",
        },
    },
    # Only the failed LLM calls
    "llm_failure_log": {
        "primary_key": ["failure_id"],
        "event_time": "failure_time",
        "schema": {
            "failure_id": "str", "failure_time": "time", "call_id": "str",
            "agent": "str", "model": "str", "error_type": "str",
            "error": "str", "latency_seconds": "float", "fallback": "str",
        },
    },
    # Every drift event
    "drift_log": {
        "primary_key": ["drift_id"],
        "event_time": "event_time",
        "schema": {
            "drift_id": "str", "event_time": "time", "metric": "str",
            "drift_type": "str", "score": "float", "threshold": "float",
            "action_taken": "str", "detail": "str",
        },
    },
    # Every drift check, also when nothing drifted (for the score charts)
    "drift_checks": {
        "primary_key": ["check_id"],
        "event_time": "check_time",
        "schema": {
            "check_id": "str", "check_time": "time", "metric": "str",
            "drift_type": "str", "score": "float", "threshold": "float",
            "drifted": "int", "detail": "str",
        },
    },
    # One row for every agent execution (the agent decisions)
    "agent_run_log": {
        "primary_key": ["run_key"],
        "event_time": "started_at",
        "schema": {
            "run_key": "str", "run_id": "str", "trigger": "str",
            "agent": "str", "status": "str", "started_at": "time",
            "duration_seconds": "float", "message": "str",
        },
    },
    # Alerts that were issued
    "alert_log": {
        "primary_key": ["alert_id"],
        "event_time": "alert_time",
        "schema": {
            "alert_id": "str", "alert_time": "time", "forecast_time": "time",
            "target_time": "time", "alert": "str", "metric": "str",
            "forecast_value": "float", "severity": "str", "source": "str",
            "general_public": "str", "sensitive_groups": "str",
            "outdoor_workers": "str",
        },
    },
    # Shared state of the agents between two runs
    "agent_state": {
        "primary_key": ["state_key"],
        "event_time": "updated_at",
        "schema": {
            "state_key": "str", "updated_at": "time", "state_json": "str",
        },
    },
    # Drift-triggered and daily training requests
    "retraining_requests": {
        "primary_key": ["request_id"],
        "event_time": "requested_at",
        "schema": {
            "request_id": "str", "requested_at": "time", "drift_type": "str",
            "reason": "str", "status": "str", "completed_at": "time",
            "note": "str",
        },
    },
    # Result of every training run (champion decisions)
    "training_runs": {
        "primary_key": ["run_id"],
        "event_time": "started_at",
        "schema": {
            "run_id": "str", "started_at": "time", "trigger": "str",
            "request_id": "str", "rows": "int", "duration_seconds": "float",
            "status": "str", "decisions_json": "str",
        },
    },
}

FEATURE_GROUP_VERSION = 1

# Text columns are cut to this length (LLM prompts can be long)
MAX_TEXT_LENGTH = 30000

_BUFFER = {}
_PROJECT = None


# ---------------------------------------
# Hopsworks connection
# ---------------------------------------

def fs_enabled():

    if os.getenv("DISABLE_HOPSWORKS") == "1":
        return False

    return bool(
        os.getenv("HOPSWORKS_API_KEY", "").strip()
        and os.getenv("HOPSWORKS_PROJECT", "").strip()
    )


def get_project():

    global _PROJECT

    if _PROJECT is not None:
        return _PROJECT

    # Imported here so that the tests and the local mode work
    # without the hopsworks package
    import hopsworks

    # strip(): a pasted secret often carries a space, quotes or a newline
    api_key = os.getenv("HOPSWORKS_API_KEY", "").strip().strip("\"'").strip()
    project_name = os.getenv("HOPSWORKS_PROJECT", "").strip().strip("\"'").strip()

    _PROJECT = hopsworks.login(
        project=project_name,
        api_key_value=api_key
    )

    return _PROJECT


def get_feature_group(table, create=False):

    config = TABLES[table]

    feature_store = get_project().get_feature_store()

    if not create:
        return feature_store.get_feature_group(
            table,
            version=FEATURE_GROUP_VERSION
        )

    return feature_store.get_or_create_feature_group(
        name=table,
        version=FEATURE_GROUP_VERSION,
        description=f"AgentWeather log table: {table}",
        primary_key=config["primary_key"],
        event_time=config["event_time"],
        # Same as the forecast ledger: write through Kafka
        stream=True
    )


# ---------------------------------------
# Types
# ---------------------------------------

def prepare(table, df):

    schema = TABLES[table]["schema"]

    df = df.copy()

    for column, kind in schema.items():

        if column not in df.columns:
            df[column] = None

        if kind == "time":
            df[column] = pd.to_datetime(
                df[column], utc=True, errors="coerce"
            ).astype("datetime64[us, UTC]")

        elif kind == "float":
            df[column] = pd.to_numeric(
                df[column], errors="coerce"
            ).astype("float64")

        elif kind == "int":
            df[column] = pd.to_numeric(
                df[column], errors="coerce"
            ).fillna(0).astype("int64")

        else:
            df[column] = df[column].map(
                lambda value: "" if value is None or (
                    isinstance(value, float) and value != value
                ) else str(value)[:MAX_TEXT_LENGTH]
            )

    return df[list(schema)]


def new_id(prefix=""):

    return prefix + pd.Timestamp.now(tz="UTC").strftime(
        "%Y%m%d%H%M%S"
    ) + "-" + uuid.uuid4().hex[:6]


def now_utc():

    return pd.Timestamp.now(tz="UTC").floor("s").isoformat()


# ---------------------------------------
# Writing
# ---------------------------------------

def local_path(table):

    return os.path.join(LOG_DIR, f"{table}.csv")


def append(table, row):

    # Add one row (dict). Saved locally now, sent to Hopsworks by flush().
    frame = prepare(table, pd.DataFrame([row]))

    os.makedirs(LOG_DIR, exist_ok=True)

    path = local_path(table)

    frame.to_csv(path, mode="a", header=not os.path.exists(path), index=False)

    _BUFFER.setdefault(table, []).append(frame)

    return frame


def replace_buffered(table, row):

    # For tables where only the newest row matters (agent_state)
    frame = prepare(table, pd.DataFrame([row]))

    _BUFFER[table] = [frame]

    os.makedirs(LOG_DIR, exist_ok=True)

    frame.to_csv(local_path(table), index=False)

    return frame


def flush(wait_for_job=False):

    # Send the buffered rows to Hopsworks. Returns {table: True/False}.
    result = {}

    for table in list(_BUFFER):

        frames = _BUFFER.pop(table)

        if not frames:
            continue

        if not fs_enabled():
            result[table] = False
            continue

        try:
            data = pd.concat(frames, ignore_index=True).drop_duplicates(
                subset=TABLES[table]["primary_key"],
                keep="last"
            )

            get_feature_group(table, create=True).insert(
                data,
                write_options={"wait_for_job": wait_for_job}
            )

            result[table] = True

        except Exception as error:

            logger.error(f"Feature Store insert failed for {table} - {error}")

            result[table] = False

    return result


# ---------------------------------------
# Reading
# ---------------------------------------

def read(table, limit=None):

    # From Hopsworks when it is available, otherwise from the local copy.
    # Always returns a DataFrame with the columns of the table.
    frame = None

    if fs_enabled():

        try:
            group = get_feature_group(table)

            try:
                frame = group.read()

            except Exception:
                frame = group.read(read_options={"use_hive": True})

        except Exception as error:
            logger.warning(f"Could not read {table} from Hopsworks - {error}")

    if frame is None:

        path = local_path(table)

        frame = pd.read_csv(path) if os.path.exists(path) else pd.DataFrame()

    columns = list(TABLES[table]["schema"])

    if frame.empty:
        return pd.DataFrame(columns=columns)

    frame = prepare(table, frame)

    frame = frame.sort_values(
        TABLES[table]["event_time"]
    ).reset_index(drop=True)

    return frame.tail(limit) if limit else frame


def reset_buffer():

    _BUFFER.clear()


def json_dumps(value):

    return json.dumps(value, default=str, ensure_ascii=False)
