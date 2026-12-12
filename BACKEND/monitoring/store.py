"""
Log tables of the system, with a Hopsworks fallback.

Every table is written twice:
  1. a local CSV copy in the MIRROR folder (data/mirror/tables/<table>.csv).
     On GitHub Actions this folder is the `data-mirror` branch, so the copy
     survives the runner, and
  2. the Hopsworks Feature Store (one feature group per table).

Rows are collected in memory and sent to Hopsworks by flush(), so one
workflow run makes one insert per table, not one insert per row.

Hopsworks fallback: when an insert fails (or Hopsworks is down) the rows
are written to a "pending" file (tables/_pending/<table>.csv). The next
flush() sends them together with the new rows, so nothing is lost and
nothing is sent twice (inserts are upserts by primary key). Reading uses
Hopsworks + pending rows, or the local mirror copy when Hopsworks cannot be
read. Nothing in this file may crash an agent.
"""

import os
import json
import logging
import uuid
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger("store")

# Local mirror of everything that is also in Hopsworks
MIRROR_DIR = os.getenv("MIRROR_DIR", "data/mirror")

LOG_DIR = os.getenv("LOG_DIR", os.path.join(MIRROR_DIR, "tables"))

PENDING_DIR = os.path.join(LOG_DIR, "_pending")

# The mirror keeps the newest rows only (prompts are long)
MAX_LOCAL_ROWS = {"agent_call_log": 1500, "llm_failure_log": 3000}
DEFAULT_MAX_LOCAL_ROWS = 5000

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
        # a finished row (with a completion time) is newer than a pending one
        "order_by": ["requested_at", "completed_at"],
        "event_time": "requested_at",
        "schema": {
            "request_id": "str", "requested_at": "time", "drift_type": "str",
            "reason": "str", "status": "str", "completed_at": "time",
            "note": "str",
        },
    },
    # Every forecast of the models (the Forecast Ledger). Same feature
    # group as before (version 2), now with the Hopsworks fallback.
    "forecast_ledger": {
        "version": 2,
        "primary_key": ["forecast_time", "metric"],
        "event_time": "forecast_time",
        "schema": {
            "forecast_time": "time", "target_time": "time", "metric": "str",
            "forecast": "float", "unit": "str", "model_name": "str",
            "model_version": "int",
        },
    },
    # Every weather report that was written (news-style report history)
    "weather_report_log": {
        "primary_key": ["report_time"],
        "event_time": "report_time",
        "schema": {
            "report_time": "time", "forecast_time": "time",
            "target_time": "time", "report": "str", "source": "str",
            "model": "str", "alerts": "str",
        },
    },
    # Every time a fallback was used instead of the primary component
    # (Hopsworks down, LLM down, model missing, ...)
    "fallback_log": {
        "primary_key": ["event_id"],
        "event_time": "event_time",
        "schema": {
            "event_id": "str", "event_time": "time", "component": "str",
            "primary": "str", "fallback": "str", "reason": "str",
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
_LOGIN_ERROR = None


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

    # One login per process. A failed login is remembered, so that a down
    # Hopsworks costs one timeout per run and not one per call.
    global _PROJECT, _LOGIN_ERROR

    if _PROJECT is not None:
        return _PROJECT

    if _LOGIN_ERROR is not None:
        raise RuntimeError(f"Hopsworks login failed earlier: {_LOGIN_ERROR}")

    # Imported here so that the tests and the local mode work
    # without the hopsworks package
    try:
        os.environ.setdefault("HOPSWORKS_HOSTNAME_VERIFICATION", "False")

        import hopsworks

        # strip(): a pasted secret often carries a space, quotes or a newline
        api_key = os.getenv("HOPSWORKS_API_KEY", "").strip().strip("\"'").strip()
        project_name = os.getenv("HOPSWORKS_PROJECT", "").strip().strip("\"'").strip()

        _PROJECT = hopsworks.login(
            project=project_name,
            api_key_value=api_key
        )

    except Exception as error:

        _LOGIN_ERROR = f"{type(error).__name__}: {error}"

        log_fallback("hopsworks", "Hopsworks", "local mirror", _LOGIN_ERROR)

        raise

    return _PROJECT


def hopsworks_status():

    # "ok", "disabled" (no keys) or "down: <reason>". Never raises.
    if not fs_enabled():
        return "disabled"

    try:
        get_project()
        return "ok"

    except Exception as error:
        return f"down: {type(error).__name__}"


def get_feature_group(table, create=False):

    config = TABLES[table]

    feature_store = get_project().get_feature_store()

    version = config.get("version", FEATURE_GROUP_VERSION)

    if not create:
        return feature_store.get_feature_group(
            table,
            version=version
        )

    return feature_store.get_or_create_feature_group(
        name=table,
        version=version,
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


def pending_path(table):

    return os.path.join(PENDING_DIR, f"{table}.csv")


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


def log_fallback(component, primary, fallback, reason):

    # Written to the local table only (it is sent to Hopsworks by the next
    # flush). Must never raise, it is called from error handlers.
    try:
        append("fallback_log", {
            "event_id": new_id("fb-"),
            "event_time": now_utc(),
            "component": component,
            "primary": primary,
            "fallback": fallback,
            "reason": str(reason)[:500],
        })

    except Exception:
        pass


def read_pending(table):

    path = pending_path(table)

    if not os.path.exists(path):
        return pd.DataFrame()

    try:
        return pd.read_csv(path)

    except Exception:
        return pd.DataFrame()


def write_pending(table, frame):

    os.makedirs(PENDING_DIR, exist_ok=True)

    frame.to_csv(pending_path(table), index=False)


def clear_pending(table):

    if os.path.exists(pending_path(table)):
        os.remove(pending_path(table))


def flush(wait_for_job=False):

    # Send the buffered rows (and the rows of earlier failed flushes) to
    # Hopsworks. Returns {table: True/False}. A failure is not an error:
    # the rows wait in the pending file for the next flush.
    result = {}

    # Tables with new rows, and tables whose rows are still waiting from an
    # earlier failed flush (they are retried even when this run added none)
    tables = list(_BUFFER)

    if fs_enabled() and os.path.isdir(PENDING_DIR):
        tables += [
            table for table in TABLES
            if table not in tables and os.path.exists(pending_path(table))
        ]

    for table in tables:

        frames = _BUFFER.pop(table, [])

        if not fs_enabled():
            result[table] = False
            continue

        keys = TABLES[table]["primary_key"]

        try:
            waiting = read_pending(table)

            if not waiting.empty:
                frames = [prepare(table, waiting)] + frames

            data = pd.concat(frames, ignore_index=True).drop_duplicates(
                subset=keys,
                keep="last"
            )

        except Exception as error:
            logger.error(f"Could not prepare {table} for Hopsworks - {error}")
            result[table] = False
            continue

        try:
            get_feature_group(table, create=True).insert(
                data,
                write_options={"wait_for_job": wait_for_job}
            )

            clear_pending(table)

            result[table] = True

        except Exception as error:

            logger.error(f"Feature Store insert failed for {table} - {error}")

            # Fallback: keep the rows for the next flush
            try:
                write_pending(table, data)
            except Exception as pending_error:
                logger.error(f"Pending file failed for {table} - {pending_error}")

            if table != "fallback_log":
                log_fallback(
                    f"store.{table}", "Hopsworks insert",
                    "pending file (retried at the next run)", error
                )

            result[table] = False

    trim_local()

    return result


def trim_local():

    # The mirror keeps the newest rows only
    if not os.path.isdir(LOG_DIR):
        return

    for table in TABLES:

        path = local_path(table)

        if not os.path.exists(path):
            continue

        limit = MAX_LOCAL_ROWS.get(table, DEFAULT_MAX_LOCAL_ROWS)

        try:
            frame = pd.read_csv(path)

            if len(frame) > limit:
                frame.tail(limit).to_csv(path, index=False)

        except Exception:
            continue


# ---------------------------------------
# Reading
# ---------------------------------------

def read_local(table):

    path = local_path(table)

    if not os.path.exists(path):
        return pd.DataFrame()

    try:
        return pd.read_csv(path)

    except Exception as error:
        logger.warning(f"Local copy of {table} is not readable - {error}")
        return pd.DataFrame()


def read(table, limit=None):

    # Hopsworks (plus the rows that are still waiting to be sent) when it
    # can be read, otherwise the local mirror copy. Always returns a
    # DataFrame with the columns of the table.
    frame = None

    if fs_enabled():

        try:
            group = get_feature_group(table)

            try:
                frame = group.read()

            except Exception:
                frame = group.read(read_options={"use_hive": True})

            waiting = read_pending(table)

            if not waiting.empty:
                frame = pd.concat([frame, waiting], ignore_index=True)

        except Exception as error:
            logger.warning(f"Could not read {table} from Hopsworks - {error}")
            frame = None

    if frame is None:
        frame = read_local(table)

    columns = list(TABLES[table]["schema"])

    if frame.empty:
        return pd.DataFrame(columns=columns)

    frame = prepare(table, frame)

    frame = frame.sort_values(
        TABLES[table].get("order_by", [TABLES[table]["event_time"]]),
        kind="stable",
        na_position="first"
    ).drop_duplicates(
        subset=TABLES[table]["primary_key"],
        keep="last"
    ).reset_index(drop=True)

    return frame.tail(limit) if limit else frame


def reset_buffer():

    global _PROJECT, _LOGIN_ERROR

    _BUFFER.clear()
    _PROJECT = None
    _LOGIN_ERROR = None


def json_dumps(value):

    return json.dumps(value, default=str, ensure_ascii=False)
