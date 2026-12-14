# import os
# import json
# import numpy as np
# import pandas as pd
# import requests
# from datetime import datetime
# from dotenv import load_dotenv
# from scipy.stats import ks_2samp

# from feature_store import fallback, model_cache
# from feature_store.hopsworks_feature_store import TIME_COLUMN
# from feature_store.model_registry import MODEL_NAMES, get_champion
# from models.baseline_model import METRICS, TIMEZONE
# from models.extra_models import EXTRA_METRICS, angle_difference
# from agents.shared_state import get_logger, load_state, update_state
# from monitoring import store
# from training.retraining_requests import create_request

# load_dotenv()

# logger = get_logger("drift_agent")


# # ---------------------------------------
# # Configuration
# # ---------------------------------------

# # Data drift: training data against the latest days of live data
# LIVE_WINDOW_DAYS = 7
# MIN_LIVE_ROWS = 24
# PSI_BINS = 10

# # PSI: below 0.1 no change, 0.1 to 0.25 moderate, above 0.25 large
# PSI_THRESHOLD = 0.25
# KS_P_VALUE = 0.05

# # Data drift is reported when at least this many features drifted
# MIN_DRIFTED_FEATURES = 2

# # Model drift: forecasts of the last days against what really happened
# RECENT_DAYS = 7
# MIN_RECENT_FORECASTS = 5

# # Observation must be this close to the target time of the forecast
# MATCH_TOLERANCE = pd.Timedelta("30min")

# # Model drift when recent MAE is above validation MAE x ratio and
# # also above a minimum error that matters for the metric
# MODEL_DRIFT_RATIO = 2.0

# # Reference data of the training period (written by the training run).
# # The first existing file is used (the folder differs between a local run
# # in BACKEND/ and a run from the repository root).
# DRIFT_REFERENCE_CANDIDATES = [
#     path for path in (
#         os.getenv("DRIFT_REFERENCE_PATH"),
#         "../artifacts/drift_reference.json",
#         "artifacts/drift_reference.json",
#     ) if path
# ]

# # Before the first training run there is no reference file: the oldest part
# # of the observations is the reference (the training period is the oldest
# # 70 % of the data)
# FALLBACK_REFERENCE_SHARE = 0.70

# # Features checked for data drift (live values against training values)
# DRIFT_FEATURES = METRICS + ["PM2.5", "PM10"]

# ALL_METRICS = METRICS + EXTRA_METRICS

# MIN_ERROR = {
#     "rain_probability": 15.0,
#     "wind_direction": 30.0,
#     "temperature": 1.0,
#     "humidity": 5.0,
#     "precipitation": 0.5,
#     "uv_index": 1.0,
#     "AQI": 10.0,
#     "wind_speed": 1.0,
# }

# DRIFT_EVENTS_PATH = os.path.join(store.MIRROR_DIR, "drift_events.csv")
# TEAM_ALERTS_PATH = os.path.join(store.MIRROR_DIR, "team_alerts.log")

# # Optional Slack / Discord webhook for the team alert
# TEAM_WEBHOOK_URL = os.getenv("TEAM_WEBHOOK_URL")


# # ---------------------------------------
# # Helpers
# # ---------------------------------------

# def to_float(value):

#     return None if pd.isna(value) else float(value)


# def to_utc(series):

#     return pd.to_datetime(
#         series,
#         utc=True
#     ).astype("datetime64[ns, UTC]")


# def load_reference(observations=None):

#     for path in DRIFT_REFERENCE_CANDIDATES:

#         if os.path.exists(path):

#             with open(path, encoding="utf-8") as file:
#                 reference = json.load(file)["values"]

#             return pd.DataFrame(
#                 {col: pd.Series(v) for col, v in reference.items()}
#             ), f"training reference ({path})"

#     # Fallback: no training run has written the reference yet
#     if observations is None or len(observations) < 24 * 14:
#         raise FileNotFoundError(
#             "drift_reference.json not found and too few observations for a "
#             "fallback reference, run the training pipeline first"
#         )

#     cut = int(len(observations) * FALLBACK_REFERENCE_SHARE)

#     logger.warning(
#         "No drift_reference.json: the oldest 70 % of the observations are "
#         "the reference."
#     )

#     store.log_fallback(
#         "drift_agent", "drift_reference.json",
#         "oldest 70 % of the observations", "file not found"
#     )

#     return observations.iloc[:cut], "oldest 70 % of the observations"


# def load_observations(feature_store=None):

#     # Hopsworks + local mirror (see feature_store/fallback.py)
#     observations, source = fallback.load_observations(feature_store)

#     observations[TIME_COLUMN] = to_utc(observations[TIME_COLUMN])

#     # Rain probability is forecast as a probability, what really happened
#     # is rain (100) or no rain (0)
#     observations["rain_probability"] = (
#         (observations["precipitation"] >= 0.1) * 100.0
#     ).where(observations["precipitation"].notna())

#     return observations.sort_values(TIME_COLUMN).reset_index(drop=True), source


# def champion_of(registry, metric):

#     # Registry champion, or the cached champion when the registry is down
#     if registry is not None:

#         try:
#             champion = get_champion(registry, MODEL_NAMES[metric])

#             if champion is not None:
#                 return champion

#         except Exception as error:

#             store.log_fallback(
#                 f"drift.{metric}", "Hopsworks Model Registry",
#                 "local model cache", error
#             )

#     return model_cache.cached_champion(metric)


# # ---------------------------------------
# # Part A: Data drift (PSI and KS test)
# # ---------------------------------------

# def calculate_psi(training, live):

#     # Bins are decided by the training data
#     edges = np.unique(
#         np.quantile(training, np.linspace(0, 1, PSI_BINS + 1))
#     )

#     if len(edges) < 2:
#         return np.nan

#     edges[0], edges[-1] = -np.inf, np.inf

#     expected = np.histogram(training, bins=edges)[0] / len(training)
#     actual = np.histogram(live, bins=edges)[0] / len(live)

#     # Empty bins would give log(0)
#     expected = np.clip(expected, 1e-4, None)
#     actual = np.clip(actual, 1e-4, None)

#     return float(np.sum((actual - expected) * np.log(actual / expected)))


# def detect_data_drift(train_df, observations):

#     start = pd.Timestamp.now(tz="UTC") - pd.Timedelta(days=LIVE_WINDOW_DAYS)

#     live_df = observations[observations[TIME_COLUMN] >= start]

#     features = []

#     for metric in DRIFT_FEATURES:

#         if metric not in train_df.columns or metric not in live_df.columns:
#             continue

#         training = train_df[metric].dropna().to_numpy()
#         live = live_df[metric].dropna().to_numpy()

#         row = {
#             "feature": metric,
#             "train_mean": None,
#             "live_mean": None,
#             "psi": None,
#             "ks_statistic": None,
#             "ks_p_value": None,
#             "drifted": False,
#             "note": None,
#         }

#         if len(live) < MIN_LIVE_ROWS:
#             row["note"] = f"only {len(live)} live rows"

#         elif len(training) == 0:
#             row["note"] = "no training data"

#         else:
#             psi = calculate_psi(training, live)

#             if np.isnan(psi):
#                 row["note"] = "no variation in training data"

#             else:
#                 ks = ks_2samp(training, live)

#                 row.update({
#                     "train_mean": to_float(training.mean()),
#                     "live_mean": to_float(live.mean()),
#                     "psi": psi,
#                     "ks_statistic": float(ks.statistic),
#                     "ks_p_value": float(ks.pvalue),
#                     # Both tests must agree, to avoid false alarms
#                     "drifted": bool(
#                         psi >= PSI_THRESHOLD and ks.pvalue < KS_P_VALUE
#                     ),
#                 })

#         features.append(row)

#     drifted = [row["feature"] for row in features if row["drifted"]]

#     return {
#         "features": features,
#         "drifted_features": drifted,
#         "detected": len(drifted) >= MIN_DRIFTED_FEATURES,
#     }


# # ---------------------------------------
# # Part B: Model drift (recent error)
# # ---------------------------------------

# def detect_model_drift(registry, observations, ledger):

#     now = pd.Timestamp.now(tz="UTC")

#     ledger = ledger.copy()

#     ledger["target_time"] = to_utc(ledger["target_time"])

#     # Only forecasts whose target time has already passed in the
#     # last days. Newer forecasts have no actual value yet.
#     ledger = ledger[
#         (ledger["target_time"] <= now)
#         & (ledger["target_time"] >= now - pd.Timedelta(days=RECENT_DAYS))
#     ]

#     metrics = []

#     for metric in ALL_METRICS:

#         row = {
#             "metric": metric,
#             "validation_mae": None,
#             "recent_mae": None,
#             "forecasts": 0,
#             "matched": 0,
#             "drifted": False,
#             "note": None,
#         }

#         metrics.append(row)

#         champion = champion_of(registry, metric)

#         if champion is None:
#             row["note"] = "no registered model"
#             continue

#         row["validation_mae"] = to_float(
#             champion.training_metrics.get("MAE")
#         )

#         if row["validation_mae"] is None:
#             row["note"] = "champion has no validation MAE"
#             continue

#         # Forecasts of the current champion only (not the naive fallback)
#         forecasts = ledger[
#             (ledger["metric"] == metric)
#             & (ledger["model_name"] == MODEL_NAMES[metric])
#             & (ledger["model_version"] == champion.version)
#         ].sort_values("target_time")

#         row["forecasts"] = len(forecasts)

#         if forecasts.empty or metric not in observations.columns:
#             row["note"] = "no recent forecasts"
#             continue

#         actual = observations[[TIME_COLUMN, metric]].dropna().rename(
#             columns={metric: "actual"}
#         )

#         # Actual value measured at the target time of the forecast
#         matched = pd.merge_asof(
#             forecasts[["target_time", "forecast"]],
#             actual,
#             left_on="target_time",
#             right_on=TIME_COLUMN,
#             direction="nearest",
#             tolerance=MATCH_TOLERANCE
#         ).dropna(subset=["actual"])

#         row["matched"] = len(matched)

#         # A forecast without an actual value has no error yet
#         if len(matched) < MIN_RECENT_FORECASTS:
#             row["note"] = (
#                 f"only {len(matched)} forecasts have an actual value"
#             )
#             continue

#         if metric == "wind_direction":
#             error = angle_difference(matched["forecast"], matched["actual"])
#         else:
#             error = (matched["forecast"] - matched["actual"]).to_numpy()

#         row["recent_mae"] = float(np.abs(error).mean())

#         limit = max(
#             row["validation_mae"] * MODEL_DRIFT_RATIO,
#             MIN_ERROR[metric]
#         )

#         row["drifted"] = bool(row["recent_mae"] > limit)

#     drifted = [row["metric"] for row in metrics if row["drifted"]]

#     return {
#         "metrics": metrics,
#         "drifted_metrics": drifted,
#         "detected": len(drifted) > 0,
#     }


# # ---------------------------------------
# # Part C: Drift actions
# # ---------------------------------------

# def describe_drift(data_drift, model_drift):

#     lines = []

#     # A single drifted feature is not reported as data drift
#     for row in data_drift["features"] if data_drift["detected"] else []:

#         if row["drifted"]:
#             lines.append(
#                 f"Data drift - {row['feature']}: PSI {row['psi']:.2f}, "
#                 f"mean {row['train_mean']:.1f} (training) -> "
#                 f"{row['live_mean']:.1f} (live)"
#             )

#     for row in model_drift["metrics"]:

#         if row["drifted"]:
#             lines.append(
#                 f"Model drift - {row['metric']}: recent MAE "
#                 f"{row['recent_mae']:.2f} vs validation MAE "
#                 f"{row['validation_mae']:.2f}"
#             )

#     return lines


# def record_event(event):

#     # Local copy in the mirror. The Feature Store copy of every drift event
#     # is the table `drift_log` (log_drift_events), sent by store.flush().
#     os.makedirs(os.path.dirname(DRIFT_EVENTS_PATH) or ".", exist_ok=True)

#     record = pd.DataFrame([event])

#     record.to_csv(
#         DRIFT_EVENTS_PATH,
#         mode="a",
#         header=not os.path.exists(DRIFT_EVENTS_PATH),
#         index=False
#     )

#     return {"local": True, "feature_store": "drift_log (store.flush)"}


# def describe_retraining(retraining):

#     if retraining.get("error"):
#         return f"request could not be created ({retraining['error']})"

#     if not retraining["created"]:
#         return f"a request is already pending ({retraining['request_id']})"

#     dispatch = retraining["dispatch"]

#     return (
#         f"request {retraining['request_id']} created, "
#         f"{dispatch['note']}"
#     )


# def open_github_issue(title, message):

#     # Team alert that needs no webhook: an issue in the repository (the
#     # team is notified by GitHub). Needs GITHUB_TOKEN with issues: write.
#     token = (os.getenv("GITHUB_TOKEN") or "").strip()

#     repository = (os.getenv("GITHUB_REPOSITORY") or "").strip()

#     if not token or not repository:
#         return False

#     try:
#         response = requests.post(
#             f"https://api.github.com/repos/{repository}/issues",
#             headers={
#                 "Authorization": f"Bearer {token}",
#                 "Accept": "application/vnd.github+json",
#                 "X-GitHub-Api-Version": "2022-11-28",
#             },
#             json={"title": title, "body": message, "labels": ["drift"]},
#             timeout=15
#         )

#         response.raise_for_status()

#         return True

#     except requests.exceptions.RequestException as error:
#         logger.error(f"GitHub issue for the team failed - {error}")
#         return False


# def alert_team(event, retraining):

#     message = "\n".join(
#         [f"DRIFT ALERT - AgentWeather ({event['event_time']})"]
#         + event["summary"].split(" | ")
#         + [f"Retraining: {describe_retraining(retraining)}"]
#     )

#     logger.warning(message)

#     os.makedirs(os.path.dirname(TEAM_ALERTS_PATH) or ".", exist_ok=True)

#     # 1. always: a log file (in the mirror)
#     with open(TEAM_ALERTS_PATH, "a", encoding="utf-8") as file:
#         file.write(message + "\n\n")

#     sent = False

#     # 2. optional: Slack / Discord webhook
#     if TEAM_WEBHOOK_URL:

#         try:
#             # "text" for Slack, "content" for Discord
#             response = requests.post(
#                 TEAM_WEBHOOK_URL,
#                 json={"text": message, "content": message},
#                 timeout=10
#             )

#             response.raise_for_status()

#             sent = True

#         except requests.exceptions.RequestException as error:
#             logger.error(f"Team webhook failed - {error}")

#     # 3. a GitHub issue (works without any webhook)
#     issue = open_github_issue(
#         f"Drift detected: {event['drift_type']} ({event['event_time'][:16]})",
#         message
#     )

#     return {"message": message, "webhook_sent": sent, "issue_opened": issue}


# def model_limit(row):

#     return max(
#         row["validation_mae"] * MODEL_DRIFT_RATIO, MIN_ERROR[row["metric"]]
#     )


# def log_drift_checks(data_drift, model_drift):

#     # Every check, also without drift: the scores of the dashboard
#     now = store.now_utc()

#     for row in data_drift["features"]:

#         store.append("drift_checks", {
#             "check_id": store.new_id("chk-"), "check_time": now,
#             "metric": row["feature"], "drift_type": "data",
#             "score": row["psi"], "threshold": PSI_THRESHOLD,
#             "drifted": int(row["drifted"]), "detail": row["note"] or "",
#         })

#     for row in model_drift["metrics"]:

#         has_score = row["recent_mae"] is not None

#         store.append("drift_checks", {
#             "check_id": store.new_id("chk-"), "check_time": now,
#             "metric": row["metric"], "drift_type": "model",
#             "score": row["recent_mae"],
#             "threshold": model_limit(row) if has_score else None,
#             "drifted": int(row["drifted"]), "detail": row["note"] or "",
#         })


# def log_drift_events(event, data_drift, model_drift, action):

#     # Drift log: time, metric, drift type, score, threshold, action taken
#     if data_drift["detected"]:

#         for row in data_drift["features"]:

#             if row["drifted"]:
#                 store.append("drift_log", {
#                     "drift_id": store.new_id("drift-"),
#                     "event_time": event["event_time"],
#                     "metric": row["feature"], "drift_type": "data",
#                     "score": row["psi"], "threshold": PSI_THRESHOLD,
#                     "action_taken": action,
#                     "detail": f"PSI; mean {row['train_mean']:.2f} (training) "
#                               f"-> {row['live_mean']:.2f} (live)",
#                 })

#     for row in model_drift["metrics"]:

#         if row["drifted"]:
#             store.append("drift_log", {
#                 "drift_id": store.new_id("drift-"),
#                 "event_time": event["event_time"],
#                 "metric": row["metric"], "drift_type": "model",
#                 "score": row["recent_mae"], "threshold": model_limit(row),
#                 "action_taken": action,
#                 "detail": f"recent MAE vs validation MAE "
#                           f"{row['validation_mae']:.2f}",
#             })


# def handle_drift(data_drift, model_drift, feature_store):

#     drift_type = " + ".join(
#         name for name, result in (("data", data_drift), ("model", model_drift))
#         if result["detected"]
#     )

#     event = {
#         "event_time": pd.Timestamp.now(tz="UTC").floor("s").isoformat(),
#         "drift_type": drift_type,
#         "drifted_features": ", ".join(
#             data_drift["drifted_features"] if data_drift["detected"] else []
#         ),
#         "drifted_metrics": ", ".join(model_drift["drifted_metrics"]),
#         "summary": " | ".join(describe_drift(data_drift, model_drift)),
#     }

#     # 1. Record the drift event
#     saved = record_event(event)

#     # 3. Retraining request (and start of the training workflow)
#     try:
#         retraining = create_request(feature_store, event)

#     except Exception as error:

#         # The event and the team alert must not be lost
#         logger.error(f"Retraining request failed - {error}")

#         retraining = {"created": False, "request_id": None, "error": str(error)}

#     # 2. Team alert (also tells about the retraining request)
#     team = alert_team(event, retraining)

#     log_drift_events(
#         event,
#         data_drift,
#         model_drift,
#         "team alert sent; retraining: " + describe_retraining(retraining)
#     )

#     return {
#         "event": event,
#         "event_saved": saved,
#         "retraining": retraining,
#         "team_alert": team,
#     }


# # ---------------------------------------
# # Main Drift Agent
# # ---------------------------------------

# def open_registry():

#     if not store.fs_enabled():
#         return None

#     try:
#         return store.get_project().get_model_registry()

#     except Exception as error:

#         logger.warning(f"Model Registry not available - {error}")

#         store.log_fallback(
#             "drift_agent", "Hopsworks Model Registry",
#             "local model cache", error
#         )

#         return None


# def run_drift_agent(state=None):

#     print("\nStarting Drift Agent...")

#     state = load_state() if state is None else state

#     try:
#         observations, data_source = load_observations()

#         train_df, reference_source = load_reference(observations)

#         # Forecast Ledger: Hopsworks, or the local copy
#         ledger = store.read("forecast_ledger")

#         data_drift = detect_data_drift(train_df, observations)

#         model_drift = detect_model_drift(
#             open_registry(),
#             observations,
#             ledger
#         )

#     except Exception as error:

#         # The agents must never crash the whole system
#         logger.error(f"Drift agent failed - {error}")

#         return update_state(
#             state,
#             drift_status="failed",
#             drift_error=str(error)
#         )

#     log_drift_checks(data_drift, model_drift)

#     detected = data_drift["detected"] or model_drift["detected"]

#     actions = (
#         handle_drift(data_drift, model_drift, None)
#         if detected else None
#     )

#     print("\nData drift:", data_drift["drifted_features"] or "none")
#     print("Model drift:", model_drift["drifted_metrics"] or "none")

#     return update_state(
#         state,
#         data_drift=data_drift,
#         model_drift=model_drift,
#         drift_detected=detected,
#         drift_actions=actions,
#         drift_sources={
#             "observations": data_source,
#             "reference": reference_source,
#         },
#         drift_status="ok",
#         drift_error=None
#     )


# if __name__ == "__main__":

#     run_drift_agent()
#     store.flush()









import os
import json
import numpy as np
import pandas as pd
import requests
from datetime import datetime
from dotenv import load_dotenv
from scipy.stats import ks_2samp

from feature_store import fallback, model_cache
from feature_store.hopsworks_feature_store import TIME_COLUMN
from feature_store.model_registry import MODEL_NAMES, get_champion
from models.baseline_model import METRICS, TIMEZONE
from models.extra_models import EXTRA_METRICS, angle_difference
from agents.shared_state import get_logger, load_state, update_state
from monitoring import store
from training.retraining_requests import create_request

load_dotenv()

logger = get_logger("drift_agent")


# ---------------------------------------
# Configuration
# ---------------------------------------

# Data drift: training data against the latest days of live data
LIVE_WINDOW_DAYS = 7
MIN_LIVE_ROWS = 24
PSI_BINS = 10

# PSI: below 0.1 no change, 0.1 to 0.25 moderate, above 0.25 large
PSI_THRESHOLD = 0.25
KS_P_VALUE = 0.05

# Data drift is reported when at least this many features drifted
MIN_DRIFTED_FEATURES = 2

# Model drift: forecasts of the last days against what really happened
RECENT_DAYS = 7
MIN_RECENT_FORECASTS = 5

# Observation must be this close to the target time of the forecast
MATCH_TOLERANCE = pd.Timedelta("30min")

# Model drift when recent MAE is above validation MAE x ratio and
# also above a minimum error that matters for the metric
MODEL_DRIFT_RATIO = 2.0

# Reference data of the training period (written by the training run).
# The first existing file is used (the folder differs between a local run
# in BACKEND/ and a run from the repository root).
DRIFT_REFERENCE_CANDIDATES = [
    path for path in (
        os.getenv("DRIFT_REFERENCE_PATH"),
        "../artifacts/drift_reference.json",
        "artifacts/drift_reference.json",
    ) if path
]

# Before the first training run there is no reference file: the oldest part
# of the observations is the reference (the training period is the oldest
# 70 % of the data)
FALLBACK_REFERENCE_SHARE = 0.70

# Features checked for data drift (live values against training values)
DRIFT_FEATURES = METRICS + ["PM2.5", "PM10"]

ALL_METRICS = METRICS + EXTRA_METRICS

MIN_ERROR = {
    "rain_probability": 15.0,
    "wind_direction": 30.0,
    "temperature": 1.0,
    "humidity": 5.0,
    "precipitation": 0.5,
    "uv_index": 1.0,
    "AQI": 10.0,
    "wind_speed": 1.0,
}

DRIFT_EVENTS_PATH = os.path.join(store.MIRROR_DIR, "drift_events.csv")
TEAM_ALERTS_PATH = os.path.join(store.MIRROR_DIR, "team_alerts.log")

# Optional Slack / Discord webhook for the team alert
TEAM_WEBHOOK_URL = os.getenv("TEAM_WEBHOOK_URL")


# ---------------------------------------
# Helpers
# ---------------------------------------

def to_float(value):

    return None if pd.isna(value) else float(value)


def to_utc(series):

    return pd.to_datetime(
        series,
        utc=True
    ).astype("datetime64[ns, UTC]")


def load_reference(observations=None):

    for path in DRIFT_REFERENCE_CANDIDATES:

        if os.path.exists(path):

            with open(path, encoding="utf-8") as file:
                reference = json.load(file)["values"]

            return pd.DataFrame(
                {col: pd.Series(v) for col, v in reference.items()}
            ), f"training reference ({path})"

    # Fallback: no training run has written the reference yet
    if observations is None or len(observations) < 24 * 14:
        raise FileNotFoundError(
            "drift_reference.json not found and too few observations for a "
            "fallback reference, run the training pipeline first"
        )

    store.log_fallback(
        "drift_agent", "drift_reference.json",
        "observations before the live window", "file not found"
    )

    # Best fallback: the 4 weeks right before the live window (same season)
    times = pd.to_datetime(observations[TIME_COLUMN], utc=True)

    live_start = times.max() - pd.Timedelta(days=LIVE_WINDOW_DAYS)

    window = observations[
        (times >= live_start - pd.Timedelta(days=28)) & (times < live_start)
    ]

    if len(window) >= 24 * 7:

        logger.warning(
            "No drift_reference.json: the 4 weeks before the live window "
            "are the reference."
        )

        return window, "4 weeks before the live window"

    cut = int(len(observations) * FALLBACK_REFERENCE_SHARE)

    logger.warning(
        "No drift_reference.json: the oldest 70 % of the observations are "
        "the reference."
    )

    return observations.iloc[:cut], "oldest 70 % of the observations"


def load_observations(feature_store=None):

    # Hopsworks + local mirror (see feature_store/fallback.py)
    observations, source = fallback.load_observations(feature_store)

    observations[TIME_COLUMN] = to_utc(observations[TIME_COLUMN])

    # Rain probability is forecast as a probability, what really happened
    # is rain (100) or no rain (0)
    observations["rain_probability"] = (
        (observations["precipitation"] >= 0.1) * 100.0
    ).where(observations["precipitation"].notna())

    return observations.sort_values(TIME_COLUMN).reset_index(drop=True), source


def champion_of(registry, metric):

    # Registry champion, or the cached champion when the registry is down
    if registry is not None:

        try:
            champion = get_champion(registry, MODEL_NAMES[metric])

            if champion is not None:
                return champion

        except Exception as error:

            store.log_fallback(
                f"drift.{metric}", "Hopsworks Model Registry",
                "local model cache", error
            )

    return model_cache.cached_champion(metric)


# ---------------------------------------
# Part A: Data drift (PSI and KS test)
# ---------------------------------------

def calculate_psi(training, live):

    # Bins are decided by the training data
    edges = np.unique(
        np.quantile(training, np.linspace(0, 1, PSI_BINS + 1))
    )

    if len(edges) < 2:
        return np.nan

    edges[0], edges[-1] = -np.inf, np.inf

    expected = np.histogram(training, bins=edges)[0] / len(training)
    actual = np.histogram(live, bins=edges)[0] / len(live)

    # Empty bins would give log(0)
    expected = np.clip(expected, 1e-4, None)
    actual = np.clip(actual, 1e-4, None)

    return float(np.sum((actual - expected) * np.log(actual / expected)))


def detect_data_drift(train_df, observations):

    start = pd.Timestamp.now(tz="UTC") - pd.Timedelta(days=LIVE_WINDOW_DAYS)

    live_df = observations[observations[TIME_COLUMN] >= start]

    features = []

    for metric in DRIFT_FEATURES:

        if metric not in train_df.columns or metric not in live_df.columns:
            continue

        training = train_df[metric].dropna().to_numpy()
        live = live_df[metric].dropna().to_numpy()

        row = {
            "feature": metric,
            "train_mean": None,
            "live_mean": None,
            "psi": None,
            "ks_statistic": None,
            "ks_p_value": None,
            "drifted": False,
            "note": None,
        }

        if len(live) < MIN_LIVE_ROWS:
            row["note"] = f"only {len(live)} live rows"

        elif len(training) == 0:
            row["note"] = "no training data"

        else:
            psi = calculate_psi(training, live)

            if np.isnan(psi):
                row["note"] = "no variation in training data"

            else:
                ks = ks_2samp(training, live)

                row.update({
                    "train_mean": to_float(training.mean()),
                    "live_mean": to_float(live.mean()),
                    "psi": psi,
                    "ks_statistic": float(ks.statistic),
                    "ks_p_value": float(ks.pvalue),
                    # Both tests must agree, to avoid false alarms
                    "drifted": bool(
                        psi >= PSI_THRESHOLD and ks.pvalue < KS_P_VALUE
                    ),
                })

        features.append(row)

    drifted = [row["feature"] for row in features if row["drifted"]]

    return {
        "features": features,
        "drifted_features": drifted,
        "detected": len(drifted) >= MIN_DRIFTED_FEATURES,
    }


# ---------------------------------------
# Part B: Model drift (recent error)
# ---------------------------------------

def detect_model_drift(registry, observations, ledger):

    now = pd.Timestamp.now(tz="UTC")

    ledger = ledger.copy()

    ledger["target_time"] = to_utc(ledger["target_time"])

    # Only forecasts whose target time has already passed in the
    # last days. Newer forecasts have no actual value yet.
    ledger = ledger[
        (ledger["target_time"] <= now)
        & (ledger["target_time"] >= now - pd.Timedelta(days=RECENT_DAYS))
    ]

    metrics = []

    for metric in ALL_METRICS:

        row = {
            "metric": metric,
            "validation_mae": None,
            "recent_mae": None,
            "forecasts": 0,
            "matched": 0,
            "drifted": False,
            "note": None,
        }

        metrics.append(row)

        champion = champion_of(registry, metric)

        if champion is None:
            row["note"] = "no registered model"
            continue

        row["validation_mae"] = to_float(
            champion.training_metrics.get("MAE")
        )

        if row["validation_mae"] is None:
            row["note"] = "champion has no validation MAE"
            continue

        # Forecasts of the current champion only (not the naive fallback)
        forecasts = ledger[
            (ledger["metric"] == metric)
            & (ledger["model_name"] == MODEL_NAMES[metric])
            & (ledger["model_version"] == champion.version)
        ].sort_values("target_time")

        row["forecasts"] = len(forecasts)

        if forecasts.empty or metric not in observations.columns:
            row["note"] = "no recent forecasts"
            continue

        actual = observations[[TIME_COLUMN, metric]].dropna().rename(
            columns={metric: "actual"}
        )

        # Actual value measured at the target time of the forecast
        matched = pd.merge_asof(
            forecasts[["target_time", "forecast"]],
            actual,
            left_on="target_time",
            right_on=TIME_COLUMN,
            direction="nearest",
            tolerance=MATCH_TOLERANCE
        ).dropna(subset=["actual"])

        row["matched"] = len(matched)

        # A forecast without an actual value has no error yet
        if len(matched) < MIN_RECENT_FORECASTS:
            row["note"] = (
                f"only {len(matched)} forecasts have an actual value"
            )
            continue

        if metric == "wind_direction":
            error = angle_difference(matched["forecast"], matched["actual"])
        else:
            error = (matched["forecast"] - matched["actual"]).to_numpy()

        row["recent_mae"] = float(np.abs(error).mean())

        limit = max(
            row["validation_mae"] * MODEL_DRIFT_RATIO,
            MIN_ERROR[metric]
        )

        row["drifted"] = bool(row["recent_mae"] > limit)

    drifted = [row["metric"] for row in metrics if row["drifted"]]

    return {
        "metrics": metrics,
        "drifted_metrics": drifted,
        "detected": len(drifted) > 0,
    }


# ---------------------------------------
# Part C: Drift actions
# ---------------------------------------

def describe_drift(data_drift, model_drift):

    lines = []

    # A single drifted feature is not reported as data drift
    for row in data_drift["features"] if data_drift["detected"] else []:

        if row["drifted"]:
            lines.append(
                f"Data drift - {row['feature']}: PSI {row['psi']:.2f}, "
                f"mean {row['train_mean']:.1f} (training) -> "
                f"{row['live_mean']:.1f} (live)"
            )

    for row in model_drift["metrics"]:

        if row["drifted"]:
            lines.append(
                f"Model drift - {row['metric']}: recent MAE "
                f"{row['recent_mae']:.2f} vs validation MAE "
                f"{row['validation_mae']:.2f}"
            )

    return lines


def record_event(event):

    # Local copy in the mirror. The Feature Store copy of every drift event
    # is the table `drift_log` (log_drift_events), sent by store.flush().
    os.makedirs(os.path.dirname(DRIFT_EVENTS_PATH) or ".", exist_ok=True)

    record = pd.DataFrame([event])

    record.to_csv(
        DRIFT_EVENTS_PATH,
        mode="a",
        header=not os.path.exists(DRIFT_EVENTS_PATH),
        index=False
    )

    return {"local": True, "feature_store": "drift_log (store.flush)"}


def describe_retraining(retraining):

    if retraining.get("error"):
        return f"request could not be created ({retraining['error']})"

    if retraining.get("cooldown"):
        return retraining["dispatch"]["note"]

    if not retraining["created"]:
        return f"a request is already pending ({retraining['request_id']})"

    dispatch = retraining["dispatch"]

    return (
        f"request {retraining['request_id']} created, "
        f"{dispatch['note']}"
    )


def open_github_issue(title, message):

    # Team alert that needs no webhook: an issue in the repository (the
    # team is notified by GitHub). Needs GITHUB_TOKEN with issues: write.
    token = (os.getenv("GITHUB_TOKEN") or "").strip()

    repository = (os.getenv("GITHUB_REPOSITORY") or "").strip()

    if not token or not repository:
        return False

    try:
        response = requests.post(
            f"https://api.github.com/repos/{repository}/issues",
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            },
            json={"title": title, "body": message, "labels": ["drift"]},
            timeout=15
        )

        response.raise_for_status()

        return True

    except requests.exceptions.RequestException as error:
        logger.error(f"GitHub issue for the team failed - {error}")
        return False


def alert_team(event, retraining):

    message = "\n".join(
        [f"DRIFT ALERT - AgentWeather ({event['event_time']})"]
        + event["summary"].split(" | ")
        + [f"Retraining: {describe_retraining(retraining)}"]
    )

    logger.warning(message)

    os.makedirs(os.path.dirname(TEAM_ALERTS_PATH) or ".", exist_ok=True)

    # 1. always: a log file (in the mirror)
    with open(TEAM_ALERTS_PATH, "a", encoding="utf-8") as file:
        file.write(message + "\n\n")

    sent = False

    # During a cooldown the same drift is only written to the log: no
    # webhook message and no GitHub issue every day
    if retraining.get("cooldown"):
        return {"message": message, "webhook_sent": False, "issue_opened": False}

    # 2. optional: Slack / Discord webhook
    if TEAM_WEBHOOK_URL:

        try:
            # "text" for Slack, "content" for Discord
            response = requests.post(
                TEAM_WEBHOOK_URL,
                json={"text": message, "content": message},
                timeout=10
            )

            response.raise_for_status()

            sent = True

        except requests.exceptions.RequestException as error:
            logger.error(f"Team webhook failed - {error}")

    # 3. a GitHub issue (works without any webhook)
    issue = open_github_issue(
        f"Drift detected: {event['drift_type']} ({event['event_time'][:16]})",
        message
    )

    return {"message": message, "webhook_sent": sent, "issue_opened": issue}


def model_limit(row):

    return max(
        row["validation_mae"] * MODEL_DRIFT_RATIO, MIN_ERROR[row["metric"]]
    )


def log_drift_checks(data_drift, model_drift):

    # Every check, also without drift: the scores of the dashboard
    now = store.now_utc()

    for row in data_drift["features"]:

        store.append("drift_checks", {
            "check_id": store.new_id("chk-"), "check_time": now,
            "metric": row["feature"], "drift_type": "data",
            "score": row["psi"], "threshold": PSI_THRESHOLD,
            "drifted": int(row["drifted"]), "detail": row["note"] or "",
        })

    for row in model_drift["metrics"]:

        has_score = row["recent_mae"] is not None

        store.append("drift_checks", {
            "check_id": store.new_id("chk-"), "check_time": now,
            "metric": row["metric"], "drift_type": "model",
            "score": row["recent_mae"],
            "threshold": model_limit(row) if has_score else None,
            "drifted": int(row["drifted"]), "detail": row["note"] or "",
        })


def log_drift_events(event, data_drift, model_drift, action):

    # Drift log: time, metric, drift type, score, threshold, action taken
    if data_drift["detected"]:

        for row in data_drift["features"]:

            if row["drifted"]:
                store.append("drift_log", {
                    "drift_id": store.new_id("drift-"),
                    "event_time": event["event_time"],
                    "metric": row["feature"], "drift_type": "data",
                    "score": row["psi"], "threshold": PSI_THRESHOLD,
                    "action_taken": action,
                    "detail": f"PSI; mean {row['train_mean']:.2f} (training) "
                              f"-> {row['live_mean']:.2f} (live)",
                })

    for row in model_drift["metrics"]:

        if row["drifted"]:
            store.append("drift_log", {
                "drift_id": store.new_id("drift-"),
                "event_time": event["event_time"],
                "metric": row["metric"], "drift_type": "model",
                "score": row["recent_mae"], "threshold": model_limit(row),
                "action_taken": action,
                "detail": f"recent MAE vs validation MAE "
                          f"{row['validation_mae']:.2f}",
            })


def handle_drift(data_drift, model_drift, feature_store):

    drift_type = " + ".join(
        name for name, result in (("data", data_drift), ("model", model_drift))
        if result["detected"]
    )

    event = {
        "event_time": pd.Timestamp.now(tz="UTC").floor("s").isoformat(),
        "drift_type": drift_type,
        "drifted_features": ", ".join(
            data_drift["drifted_features"] if data_drift["detected"] else []
        ),
        "drifted_metrics": ", ".join(model_drift["drifted_metrics"]),
        "summary": " | ".join(describe_drift(data_drift, model_drift)),
    }

    # 1. Record the drift event
    saved = record_event(event)

    # 3. Retraining request (and start of the training workflow)
    try:
        retraining = create_request(feature_store, event)

    except Exception as error:

        # The event and the team alert must not be lost
        logger.error(f"Retraining request failed - {error}")

        retraining = {"created": False, "request_id": None, "error": str(error)}

    # 2. Team alert (also tells about the retraining request)
    team = alert_team(event, retraining)

    log_drift_events(
        event,
        data_drift,
        model_drift,
        ("logged only; " if retraining.get("cooldown") else "team alert sent; ")
        + "retraining: " + describe_retraining(retraining)
    )

    return {
        "event": event,
        "event_saved": saved,
        "retraining": retraining,
        "team_alert": team,
    }


# ---------------------------------------
# Main Drift Agent
# ---------------------------------------

def open_registry():

    if not store.fs_enabled():
        return None

    try:
        return store.get_project().get_model_registry()

    except Exception as error:

        logger.warning(f"Model Registry not available - {error}")

        store.log_fallback(
            "drift_agent", "Hopsworks Model Registry",
            "local model cache", error
        )

        return None


def run_drift_agent(state=None):

    print("\nStarting Drift Agent...")

    state = load_state() if state is None else state

    try:
        observations, data_source = load_observations()

        train_df, reference_source = load_reference(observations)

        # Forecast Ledger: Hopsworks, or the local copy
        ledger = store.read("forecast_ledger")

        data_drift = detect_data_drift(train_df, observations)

        model_drift = detect_model_drift(
            open_registry(),
            observations,
            ledger
        )

    except Exception as error:

        # The agents must never crash the whole system
        logger.error(f"Drift agent failed - {error}")

        return update_state(
            state,
            drift_status="failed",
            drift_error=str(error)
        )

    log_drift_checks(data_drift, model_drift)

    detected = data_drift["detected"] or model_drift["detected"]

    actions = (
        handle_drift(data_drift, model_drift, None)
        if detected else None
    )

    print("\nData drift:", data_drift["drifted_features"] or "none")
    print("Model drift:", model_drift["drifted_metrics"] or "none")

    return update_state(
        state,
        data_drift=data_drift,
        model_drift=model_drift,
        drift_detected=detected,
        drift_actions=actions,
        drift_sources={
            "observations": data_source,
            "reference": reference_source,
        },
        drift_status="ok",
        drift_error=None
    )


if __name__ == "__main__":

    run_drift_agent()
    store.flush()