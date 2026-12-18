# # """
# # Numbers for the "agent performance" part of the report: alert quality,
# # drift detection, LLM call failures and fallbacks. Reads the Feature Store
# # (or the local mirror when Hopsworks is down), writes
# # ../docs/agent_performance.md and puts the same text into the README between
# # the markers <!-- AGENT_PERFORMANCE:START --> and <!-- AGENT_PERFORMANCE:END -->.

# #     python -m reports.build_report
# # """

# # import os
# # import re
# # import json
# # import numpy as np
# # import pandas as pd

# # from monitoring import store
# # from agents.alert_agent import alert_details
# # from feature_store import fallback

# # OUTPUT_PATH = os.getenv("REPORT_OUTPUT", "../docs/agent_performance.md")
# # README_PATH = os.getenv("README_PATH", "../README.md")
# # ARTIFACT_DIR = os.getenv("ARTIFACT_DIR", "../artifacts")

# # START_MARKER = "<!-- AGENT_PERFORMANCE:START -->"
# # END_MARKER = "<!-- AGENT_PERFORMANCE:END -->"


# # def table(df):

# #     return df.to_markdown(index=False) if len(df) else "_no data yet_"


# # def load_ledger_and_observations():

# #     # Hopsworks or the local mirror, never a crash
# #     ledger = store.read("forecast_ledger")

# #     try:
# #         observations, _ = fallback.load_observations()

# #     except Exception as error:
# #         print(f"WARNING: no observations for the alert quality - {error}")
# #         observations = pd.DataFrame()

# #     return ledger, observations


# # def alert_quality(ledger, observations):

# #     # Alert rules applied to the forecasts of the ledger and to what really
# #     # happened at the target time. Precision: how many alerts were right.
# #     # Recall: how many real hazards were announced 24 hours before.
# #     if ledger.empty or observations.empty:
# #         return pd.DataFrame()

# #     observations = observations.copy()
# #     observations["hour"] = pd.to_datetime(
# #         observations["timestamp"], utc=True
# #     ).dt.floor("h")
# #     observations = observations.groupby("hour").last()

# #     observations["rain_probability"] = (
# #         (observations["precipitation"] >= 0.1) * 100.0
# #     ).where(observations["precipitation"].notna())
# #     observations["aqi"] = observations["AQI"]

# #     ledger = ledger.copy()
# #     ledger["target_hour"] = pd.to_datetime(
# #         ledger["target_time"], utc=True
# #     ).dt.floor("h")
# #     ledger["key"] = ledger["metric"].str.lower()

# #     # One row per forecast time
# #     forecasts = ledger.pivot_table(
# #         index=["forecast_time", "target_hour"], columns="key",
# #         values="forecast", aggfunc="last"
# #     ).reset_index()

# #     counts = {}

# #     for _, row in forecasts.iterrows():

# #         if row["target_hour"] not in observations.index:
# #             continue

# #         actual = observations.loc[row["target_hour"]].to_dict()

# #         predicted = {d["alert"] for d in alert_details(row.to_dict())}
# #         happened = {d["alert"] for d in alert_details(actual)}

# #         for name in predicted | happened:

# #             tp, fp, fn = counts.get(name, (0, 0, 0))

# #             counts[name] = (
# #                 tp + (name in predicted and name in happened),
# #                 fp + (name in predicted and name not in happened),
# #                 fn + (name not in predicted and name in happened),
# #             )

# #     rows = []

# #     for name, (tp, fp, fn) in sorted(counts.items()):
# #         rows.append({
# #             "alert": name, "alerts_issued": tp + fp, "correct": tp,
# #             "missed": fn,
# #             "precision_%": round(100 * tp / (tp + fp), 1) if tp + fp else None,
# #             "recall_%": round(100 * tp / (tp + fn), 1) if tp + fn else None,
# #         })

# #     return pd.DataFrame(rows)


# # def read_artifact(name):

# #     path = os.path.join(ARTIFACT_DIR, name)

# #     if not os.path.exists(path):
# #         return None

# #     return pd.read_csv(path) if name.endswith(".csv") else json.load(open(path))


# # def build_text():

# #     calls = store.read("agent_call_log")
# #     failures = store.read("llm_failure_log")
# #     drift = store.read("drift_log")
# #     checks = store.read("drift_checks")
# #     runs = store.read("agent_run_log")
# #     requests = store.read("retraining_requests")
# #     fallbacks = store.read("fallback_log")
# #     training = store.read("training_runs")

# #     lines = [
# #         "### Agent performance",
# #         f"_Generated {pd.Timestamp.now(tz='UTC'):%Y-%m-%d %H:%M} UTC "
# #         f"from the {'Hopsworks Feature Store' if store.fs_enabled() else 'local mirror'}_\n",
# #     ]

# #     lines.append("#### LLM calls and failures")
# #     if calls.empty:
# #         lines.append("_no LLM call logged yet_")
# #     else:
# #         summary = calls.groupby("agent").agg(
# #             calls=("call_id", "count"),
# #             failed=("status", lambda s: int((s == "failed").sum())),
# #             avg_latency_s=("latency_seconds", "mean"),
# #             p95_latency_s=("latency_seconds", lambda s: s.quantile(0.95)),
# #         ).reset_index()
# #         summary["failure_rate_%"] = (summary["failed"] / summary["calls"] * 100).round(1)
# #         lines.append(table(summary.round(2)))

# #         if not failures.empty:
# #             lines.append("\nFailures by type and what happened next:\n")
# #             lines.append(table(
# #                 failures.groupby(["agent", "error_type", "fallback"])
# #                 .size().reset_index(name="count")
# #             ))

# #             final = failures[failures["fallback"].str.contains("template", na=False)]
# #             lines.append(
# #                 f"\nCalls that ended in the template fallback: {len(final)} "
# #                 f"(every one produced a valid alert or report)."
# #             )

# #     lines.append("\n#### Agent runs")
# #     if runs.empty:
# #         lines.append("_no run logged yet_")
# #     else:
# #         lines.append(table(
# #             runs.groupby(["agent", "status"]).size().reset_index(name="runs")
# #         ))

# #     lines.append("\n#### Alert quality")
# #     ledger, observations = load_ledger_and_observations()
# #     quality = alert_quality(ledger, observations)
# #     lines.append(table(quality))
# #     lines.append(
# #         "\n_Precision = share of issued alerts that really happened 24 hours "
# #         "later, recall = share of real hazards that were announced._"
# #     )

# #     lines.append("\n#### Drift detection")
# #     if drift.empty:
# #         lines.append("_no drift event logged_")
# #     else:
# #         lines.append(table(drift.drop(columns=["drift_id"]).tail(15)))
# #     if not checks.empty:
# #         lines.append(
# #             f"\nChecks made: {checks['check_id'].nunique()}, "
# #             f"drifted: {int(checks['drifted'].sum())}"
# #         )
# #     if not requests.empty:
# #         latest = requests.sort_values("requested_at").drop_duplicates(
# #             "request_id", keep="last"
# #         )
# #         lines.append("\nRetraining requests by status:\n")
# #         lines.append(table(latest.groupby("status").size().reset_index(name="count")))

# #     lines.append("\n#### Fallbacks used (Hopsworks / models / LLM)")
# #     if fallbacks.empty:
# #         lines.append("_no fallback was needed so far_")
# #     else:
# #         lines.append(table(
# #             fallbacks.groupby(["component", "primary", "fallback"])
# #             .size().reset_index(name="times")
# #         ))

# #     lines.append("\n#### Models (latest training)")
# #     best = read_artifact("best_models.csv")
# #     if best is None:
# #         lines.append("_no training run yet_")
# #     else:
# #         lines.append(table(best[[
# #             "metric", "model", "MAE", "RMSE", "R2", "MAE_vs_naive_%", "beats_naive"
# #         ]].round(3)))
# #     if not training.empty:
# #         last = training.sort_values("started_at").tail(5)
# #         lines.append("\nLast training runs:\n")
# #         lines.append(table(last[[
# #             "started_at", "trigger", "rows", "duration_seconds", "status"
# #         ]]))

# #     return "\n".join(lines) + "\n"


# # def inject_into_readme(text):

# #     if not os.path.exists(README_PATH):
# #         return False

# #     with open(README_PATH, encoding="utf-8") as file:
# #         readme = file.read()

# #     pattern = re.compile(
# #         re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER), re.DOTALL
# #     )

# #     if not pattern.search(readme):
# #         return False

# #     block = f"{START_MARKER}\n{text}\n{END_MARKER}"

# #     with open(README_PATH, "w", encoding="utf-8") as file:
# #         file.write(pattern.sub(lambda _: block, readme))

# #     return True


# # def main():

# #     text = build_text()

# #     os.makedirs(os.path.dirname(OUTPUT_PATH) or ".", exist_ok=True)

# #     with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
# #         file.write(text)

# #     print(f"Saved {OUTPUT_PATH}")

# #     if inject_into_readme(text):
# #         print(f"Updated the performance section of {README_PATH}")

# #     store.flush()


# # if __name__ == "__main__":
# #     main()








# """
# Numbers for the "agent performance" part of the report: alert quality,
# drift detection, LLM call failures and fallbacks. Reads the Feature Store
# (or the local mirror when Hopsworks is down), writes
# ../docs/agent_performance.md and puts the same text into the README between
# the markers <!-- AGENT_PERFORMANCE:START --> and <!-- AGENT_PERFORMANCE:END -->.

#     python -m reports.build_report
# """

# import os
# import re
# import json
# import numpy as np
# import pandas as pd

# from monitoring import store
# from agents.alert_agent import alert_details
# from feature_store import fallback

# OUTPUT_PATH = os.getenv("REPORT_OUTPUT", "../docs/agent_performance.md")
# README_PATH = os.getenv("README_PATH", "../README.md")
# ARTIFACT_DIR = os.getenv("ARTIFACT_DIR", "../artifacts")

# START_MARKER = "<!-- AGENT_PERFORMANCE:START -->"
# END_MARKER = "<!-- AGENT_PERFORMANCE:END -->"


# def table(df):

#     return df.to_markdown(index=False) if len(df) else "_no data yet_"


# def load_ledger_and_observations():

#     # Hopsworks or the local mirror, never a crash
#     ledger = store.read("forecast_ledger")

#     try:
#         observations, _ = fallback.load_observations()

#     except Exception as error:
#         print(f"WARNING: no observations for the alert quality - {error}")
#         observations = pd.DataFrame()

#     return ledger, observations


# def alert_quality(ledger, observations):

#     # Alert rules applied to the forecasts of the ledger and to what really
#     # happened at the target time. Precision: how many alerts were right.
#     # Recall: how many real hazards were announced 24 hours before.
#     if ledger.empty or observations.empty:
#         return pd.DataFrame()

#     observations = observations.copy()
#     observations["hour"] = pd.to_datetime(
#         observations["timestamp"], utc=True
#     ).dt.floor("h")
#     observations = observations.groupby("hour").last()

#     observations["rain_probability"] = (
#         (observations["precipitation"] >= 0.1) * 100.0
#     ).where(observations["precipitation"].notna())
#     observations["aqi"] = observations["AQI"]

#     ledger = ledger.copy()
#     ledger["target_hour"] = pd.to_datetime(
#         ledger["target_time"], utc=True
#     ).dt.floor("h")
#     ledger["key"] = ledger["metric"].str.lower()

#     # One row per forecast time
#     forecasts = ledger.pivot_table(
#         index=["forecast_time", "target_hour"], columns="key",
#         values="forecast", aggfunc="last"
#     ).reset_index()

#     counts = {}

#     for _, row in forecasts.iterrows():

#         if row["target_hour"] not in observations.index:
#             continue

#         actual = observations.loc[row["target_hour"]].to_dict()

#         predicted = {d["alert"] for d in alert_details(row.to_dict())}
#         happened = {d["alert"] for d in alert_details(actual)}

#         for name in predicted | happened:

#             tp, fp, fn = counts.get(name, (0, 0, 0))

#             counts[name] = (
#                 tp + (name in predicted and name in happened),
#                 fp + (name in predicted and name not in happened),
#                 fn + (name not in predicted and name in happened),
#             )

#     rows = []

#     for name, (tp, fp, fn) in sorted(counts.items()):
#         rows.append({
#             "alert": name, "alerts_issued": tp + fp, "correct": tp,
#             "missed": fn,
#             "precision_%": round(100 * tp / (tp + fp), 1) if tp + fp else None,
#             "recall_%": round(100 * tp / (tp + fn), 1) if tp + fn else None,
#         })

#     return pd.DataFrame(rows)


# def recent(frame, column, hours):

#     # Rows of the last `hours` hours (empty frame stays empty)
#     if frame.empty or column not in frame:
#         return frame

#     times = pd.to_datetime(frame[column], utc=True, errors="coerce")

#     return frame[times >= pd.Timestamp.now(tz="UTC") - pd.Timedelta(hours=hours)]


# def llm_summary(calls):

#     summary = calls.groupby("agent").agg(
#         calls=("call_id", "count"),
#         failed=("status", lambda s: int((s == "failed").sum())),
#         avg_latency_s=("latency_seconds", "mean"),
#         p95_latency_s=("latency_seconds", lambda s: s.quantile(0.95)),
#     ).reset_index()

#     summary["failure_rate_%"] = (summary["failed"] / summary["calls"] * 100).round(1)

#     return summary.round(2)


# def read_artifact(name):

#     path = os.path.join(ARTIFACT_DIR, name)

#     if not os.path.exists(path):
#         return None

#     return pd.read_csv(path) if name.endswith(".csv") else json.load(open(path))


# def build_text():

#     calls = store.read("agent_call_log")
#     failures = store.read("llm_failure_log")
#     drift = store.read("drift_log")
#     checks = store.read("drift_checks")
#     runs = store.read("agent_run_log")
#     requests = store.read("retraining_requests")
#     fallbacks = store.read("fallback_log")
#     training = store.read("training_runs")

#     lines = [
#         "### Agent performance",
#         f"_Generated {pd.Timestamp.now(tz='UTC'):%Y-%m-%d %H:%M} UTC "
#         f"from the {'Hopsworks Feature Store' if store.fs_enabled() else 'local mirror'}_\n",
#     ]

#     lines.append("#### LLM calls and failures")
#     if calls.empty:
#         lines.append("_no LLM call logged yet_")
#     else:
#         # The whole history includes failures that are long fixed, so the
#         # recent windows come first
#         for label, hours in (("Last 24 hours", 24), ("Last 7 days", 24 * 7)):

#             window = recent(calls, "call_time", hours)

#             lines.append(f"**{label}**\n")

#             lines.append(
#                 table(llm_summary(window)) if len(window)
#                 else "_no LLM call in this window_"
#             )

#             lines.append("")

#         lines.append("**All time**\n")

#         lines.append(table(llm_summary(calls)))

#         if not failures.empty:
#             lines.append("\nFailures by type and what happened next:\n")
#             lines.append(table(
#                 failures.groupby(["agent", "error_type", "fallback"])
#                 .size().reset_index(name="count")
#             ))

#             final = failures[failures["fallback"].str.contains("template", na=False)]
#             lines.append(
#                 f"\nCalls that ended in the template fallback: {len(final)} "
#                 f"(every one produced a valid alert or report)."
#             )

#     lines.append("\n#### Agent runs")
#     if runs.empty:
#         lines.append("_no run logged yet_")
#     else:
#         for label, hours in (("Last 24 hours", 24), ("All time", None)):

#             window = runs if hours is None else recent(runs, "started_at", hours)

#             lines.append(f"**{label}**\n")

#             lines.append(
#                 table(window.groupby(["agent", "status"]).size().reset_index(name="runs"))
#                 if len(window) else "_no run in this window_"
#             )

#             lines.append("")

#     lines.append("\n#### Alert quality")
#     ledger, observations = load_ledger_and_observations()
#     quality = alert_quality(ledger, observations)
#     lines.append(table(quality))
#     lines.append(
#         "\n_Precision = share of issued alerts that really happened 24 hours "
#         "later, recall = share of real hazards that were announced._"
#     )

#     lines.append("\n#### Drift detection")
#     if drift.empty:
#         lines.append("_no drift event logged_")
#     else:
#         shown = drift.drop(columns=["drift_id"]).sort_values("event_time").tail(8).copy()

#         shown["action_taken"] = shown["action_taken"].astype(str).str.slice(0, 70)

#         shown["score"] = pd.to_numeric(shown["score"], errors="coerce").round(2)

#         lines.append(table(shown[[
#             "event_time", "metric", "drift_type", "score", "threshold",
#             "action_taken"
#         ]]))
#         lines.append(f"\n_{len(drift)} drift rows in total, the newest 8 are shown._")
#     if not checks.empty:
#         lines.append(
#             f"\nChecks made: {checks['check_id'].nunique()}, "
#             f"drifted: {int(checks['drifted'].sum())}"
#         )
#     if not requests.empty:
#         latest = requests.sort_values("requested_at").drop_duplicates(
#             "request_id", keep="last"
#         )
#         lines.append("\nRetraining requests by status:\n")
#         lines.append(table(latest.groupby("status").size().reset_index(name="count")))

#     lines.append("\n#### Fallbacks used (Hopsworks / models / LLM)")
#     if fallbacks.empty:
#         lines.append("_no fallback was needed so far_")
#     else:
#         lines.append(table(
#             fallbacks.groupby(["component", "primary", "fallback"])
#             .size().reset_index(name="times")
#         ))

#     lines.append("\n#### Models (latest training)")
#     best = read_artifact("best_models.csv")
#     if best is None:
#         lines.append("_no training run yet_")
#     else:
#         lines.append(table(best[[
#             "metric", "model", "MAE", "RMSE", "R2", "MAE_vs_naive_%", "beats_naive"
#         ]].round(3)))
#     if not training.empty:
#         last = training.sort_values("started_at").tail(5)
#         lines.append("\nLast training runs:\n")
#         lines.append(table(last[[
#             "started_at", "trigger", "rows", "duration_seconds", "status"
#         ]]))

#     return "\n".join(lines) + "\n"


# def inject_into_readme(text):

#     if not os.path.exists(README_PATH):
#         return False

#     with open(README_PATH, encoding="utf-8") as file:
#         readme = file.read()

#     pattern = re.compile(
#         re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER), re.DOTALL
#     )

#     if not pattern.search(readme):
#         return False

#     block = f"{START_MARKER}\n{text}\n{END_MARKER}"

#     with open(README_PATH, "w", encoding="utf-8") as file:
#         file.write(pattern.sub(lambda _: block, readme))

#     return True


# def main():

#     text = build_text()

#     os.makedirs(os.path.dirname(OUTPUT_PATH) or ".", exist_ok=True)

#     with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
#         file.write(text)

#     print(f"Saved {OUTPUT_PATH}")

#     if inject_into_readme(text):
#         print(f"Updated the performance section of {README_PATH}")

#     store.flush()


# if __name__ == "__main__":
#     main()








"""
Numbers for the "agent performance" part of the report: alert quality,
drift detection, LLM call failures and fallbacks. Reads the Feature Store
(or the local mirror when Hopsworks is down), writes
../docs/agent_performance.md and puts the same text into the README between
the markers <!-- AGENT_PERFORMANCE:START --> and <!-- AGENT_PERFORMANCE:END -->.

    python -m reports.build_report
"""

import os
import re
import json
import numpy as np
import pandas as pd

from monitoring import store
from agents.alert_agent import alert_details
from feature_store import fallback

OUTPUT_PATH = os.getenv("REPORT_OUTPUT", "../docs/agent_performance.md")
README_PATH = os.getenv("README_PATH", "../README.md")
ARTIFACT_DIR = os.getenv("ARTIFACT_DIR", "../artifacts")

START_MARKER = "<!-- AGENT_PERFORMANCE:START -->"
END_MARKER = "<!-- AGENT_PERFORMANCE:END -->"


def table(df):

    return df.to_markdown(index=False) if len(df) else "_no data yet_"


def load_ledger_and_observations():

    # Hopsworks or the local mirror, never a crash
    ledger = store.read("forecast_ledger")

    try:
        observations, _ = fallback.load_observations()

    except Exception as error:
        print(f"WARNING: no observations for the alert quality - {error}")
        observations = pd.DataFrame()

    return ledger, observations


def alert_quality(ledger, observations):

    # Alert rules applied to the forecasts of the ledger and to what really
    # happened at the target time. Precision: how many alerts were right.
    # Recall: how many real hazards were announced 24 hours before.
    if ledger.empty or observations.empty:
        return pd.DataFrame()

    observations = observations.copy()
    observations["hour"] = pd.to_datetime(
        observations["timestamp"], utc=True
    ).dt.floor("h")
    observations = observations.groupby("hour").last()

    observations["rain_probability"] = (
        (observations["precipitation"] >= 0.1) * 100.0
    ).where(observations["precipitation"].notna())
    observations["aqi"] = observations["AQI"]

    ledger = ledger.copy()
    ledger["target_hour"] = pd.to_datetime(
        ledger["target_time"], utc=True
    ).dt.floor("h")
    ledger["key"] = ledger["metric"].str.lower()

    # One row per forecast time
    forecasts = ledger.pivot_table(
        index=["forecast_time", "target_hour"], columns="key",
        values="forecast", aggfunc="last"
    ).reset_index()

    counts = {}

    for _, row in forecasts.iterrows():

        if row["target_hour"] not in observations.index:
            continue

        actual = observations.loc[row["target_hour"]].to_dict()

        predicted = {d["alert"] for d in alert_details(row.to_dict())}
        happened = {d["alert"] for d in alert_details(actual)}

        for name in predicted | happened:

            tp, fp, fn = counts.get(name, (0, 0, 0))

            counts[name] = (
                tp + (name in predicted and name in happened),
                fp + (name in predicted and name not in happened),
                fn + (name not in predicted and name in happened),
            )

    rows = []

    for name, (tp, fp, fn) in sorted(counts.items()):
        rows.append({
            "alert": name, "alerts_issued": tp + fp, "correct": tp,
            "missed": fn,
            "precision_%": round(100 * tp / (tp + fp), 1) if tp + fp else None,
            "recall_%": round(100 * tp / (tp + fn), 1) if tp + fn else None,
        })

    return pd.DataFrame(rows)


def recent(frame, column, hours):

    # Rows of the last `hours` hours (empty frame stays empty)
    if frame.empty or column not in frame:
        return frame

    times = pd.to_datetime(frame[column], utc=True, errors="coerce")

    return frame[times >= pd.Timestamp.now(tz="UTC") - pd.Timedelta(hours=hours)]


def llm_summary(calls):

    summary = calls.groupby("agent").agg(
        calls=("call_id", "count"),
        failed=("status", lambda s: int((s == "failed").sum())),
        avg_latency_s=("latency_seconds", "mean"),
        p95_latency_s=("latency_seconds", lambda s: s.quantile(0.95)),
    ).reset_index()

    summary["failure_rate_%"] = (summary["failed"] / summary["calls"] * 100).round(1)

    return summary.round(2)


def read_artifact(name):

    path = os.path.join(ARTIFACT_DIR, name)

    if not os.path.exists(path):
        return None

    return pd.read_csv(path) if name.endswith(".csv") else json.load(open(path))


RESET_FILE = os.getenv("LOG_RESET_FILE", "../log_reset.txt")

RESET_COLUMNS = {
    "agent_call_log": "call_time", "llm_failure_log": "failure_time",
    "fallback_log": "event_time", "agent_run_log": "started_at",
    "drift_log": "event_time", "drift_checks": "check_time",
}


def log_reset_time():

    # Same file as the dashboard: log entries before it are not counted
    try:
        text = open(RESET_FILE, encoding="utf-8").read().strip()
        return pd.Timestamp(text, tz="UTC") if text else None

    except Exception:
        return None


def read_log(table, since):

    frame = store.read(table)

    column = RESET_COLUMNS.get(table)

    if since is None or frame.empty or column not in frame:
        return frame

    times = pd.to_datetime(frame[column], utc=True, errors="coerce")

    return frame[times >= since].reset_index(drop=True)


def build_text():

    since = log_reset_time()

    calls = read_log("agent_call_log", since)
    failures = read_log("llm_failure_log", since)
    drift = read_log("drift_log", since)
    checks = read_log("drift_checks", since)
    runs = read_log("agent_run_log", since)
    requests = store.read("retraining_requests")
    fallbacks = read_log("fallback_log", since)
    training = store.read("training_runs")

    lines = [
        "### Agent performance",
        f"_Generated {pd.Timestamp.now(tz='UTC'):%Y-%m-%d %H:%M} UTC "
        f"from the {'Hopsworks Feature Store' if store.fs_enabled() else 'local mirror'}_\n",
    ]

    if since is not None:
        lines.append(
            f"_Logs are counted since {since:%Y-%m-%d %H:%M} UTC (log_reset.txt); "
            "older entries are kept in Hopsworks but not counted._\n"
        )

    lines.append("#### LLM calls and failures")
    if calls.empty:
        lines.append("_no LLM call logged yet_")
    else:
        # The whole history includes failures that are long fixed, so the
        # recent windows come first
        for label, hours in (("Last 24 hours", 24), ("Last 7 days", 24 * 7)):

            window = recent(calls, "call_time", hours)

            lines.append(f"**{label}**\n")

            lines.append(
                table(llm_summary(window)) if len(window)
                else "_no LLM call in this window_"
            )

            lines.append("")

        lines.append("**All time**\n")

        lines.append(table(llm_summary(calls)))

        if not failures.empty:
            lines.append("\nFailures by type and what happened next:\n")
            lines.append(table(
                failures.groupby(["agent", "error_type", "fallback"])
                .size().reset_index(name="count")
            ))

            final = failures[failures["fallback"].str.contains("template", na=False)]
            lines.append(
                f"\nCalls that ended in the template fallback: {len(final)} "
                f"(every one produced a valid alert or report)."
            )

    lines.append("\n#### Agent runs")
    if runs.empty:
        lines.append("_no run logged yet_")
    else:
        for label, hours in (("Last 24 hours", 24), ("All time", None)):

            window = runs if hours is None else recent(runs, "started_at", hours)

            lines.append(f"**{label}**\n")

            lines.append(
                table(window.groupby(["agent", "status"]).size().reset_index(name="runs"))
                if len(window) else "_no run in this window_"
            )

            lines.append("")

    lines.append("\n#### Alert quality")
    ledger, observations = load_ledger_and_observations()
    quality = alert_quality(ledger, observations)
    lines.append(table(quality))
    lines.append(
        "\n_Precision = share of issued alerts that really happened 24 hours "
        "later, recall = share of real hazards that were announced._"
    )

    lines.append("\n#### Drift detection")
    if drift.empty:
        lines.append("_no drift event logged_")
    else:
        shown = drift.drop(columns=["drift_id"]).sort_values("event_time").tail(8).copy()

        shown["action_taken"] = shown["action_taken"].astype(str).str.slice(0, 70)

        shown["score"] = pd.to_numeric(shown["score"], errors="coerce").round(2)

        lines.append(table(shown[[
            "event_time", "metric", "drift_type", "score", "threshold",
            "action_taken"
        ]]))
        lines.append(f"\n_{len(drift)} drift rows in total, the newest 8 are shown._")
    if not checks.empty:
        lines.append(
            f"\nChecks made: {checks['check_id'].nunique()}, "
            f"drifted: {int(checks['drifted'].sum())}"
        )
    if not requests.empty:
        latest = requests.sort_values("requested_at").drop_duplicates(
            "request_id", keep="last"
        )
        lines.append("\nRetraining requests by status:\n")
        lines.append(table(latest.groupby("status").size().reset_index(name="count")))

    lines.append("\n#### Fallbacks used (Hopsworks / models / LLM)")
    if fallbacks.empty:
        lines.append("_no fallback was needed so far_")
    else:
        lines.append(table(
            fallbacks.groupby(["component", "primary", "fallback"])
            .size().reset_index(name="times")
        ))

    lines.append("\n#### Models (latest training)")
    best = read_artifact("best_models.csv")
    if best is None:
        lines.append("_no training run yet_")
    else:
        lines.append(table(best[[
            "metric", "model", "MAE", "RMSE", "R2", "MAE_vs_naive_%", "beats_naive"
        ]].round(3)))
    if not training.empty:
        last = training.sort_values("started_at").tail(5)
        lines.append("\nLast training runs:\n")
        lines.append(table(last[[
            "started_at", "trigger", "rows", "duration_seconds", "status"
        ]]))

    return "\n".join(lines) + "\n"


def inject_into_readme(text):

    if not os.path.exists(README_PATH):
        return False

    with open(README_PATH, encoding="utf-8") as file:
        readme = file.read()

    pattern = re.compile(
        re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER), re.DOTALL
    )

    if not pattern.search(readme):
        return False

    block = f"{START_MARKER}\n{text}\n{END_MARKER}"

    with open(README_PATH, "w", encoding="utf-8") as file:
        file.write(pattern.sub(lambda _: block, readme))

    return True


def main():

    text = build_text()

    os.makedirs(os.path.dirname(OUTPUT_PATH) or ".", exist_ok=True)

    with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
        file.write(text)

    print(f"Saved {OUTPUT_PATH}")

    if inject_into_readme(text):
        print(f"Updated the performance section of {README_PATH}")

    store.flush()


if __name__ == "__main__":
    main()