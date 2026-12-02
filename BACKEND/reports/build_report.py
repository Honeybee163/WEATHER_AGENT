"""
Numbers for the "agent performance" part of the report: alert quality,
drift detection and LLM call failures. Reads the Feature Store (or the
local log copies) and writes ../docs/agent_performance.md

    python -m reports.build_report
"""

import os
import numpy as np
import pandas as pd

from monitoring import store
from agents.alert_agent import alert_details
from feature_store.hopsworks_feature_store import FEATURE_COLUMNS

OUTPUT_PATH = os.getenv("REPORT_OUTPUT", "../docs/agent_performance.md")


def table(df):

    return df.to_markdown(index=False) if len(df) else "_no data yet_"


def load_ledger_and_observations():

    if not store.fs_enabled():
        return pd.DataFrame(), pd.DataFrame()

    feature_store = store.get_project().get_feature_store()

    observations = feature_store.get_feature_group(
        "weather_features", version=2
    ).read().rename(columns={n: o for o, n in FEATURE_COLUMNS.items()})

    ledger = feature_store.get_feature_group(
        "forecast_ledger", version=2
    ).read()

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


def main():

    calls = store.read("agent_call_log")
    failures = store.read("llm_failure_log")
    drift = store.read("drift_log")
    checks = store.read("drift_checks")
    runs = store.read("agent_run_log")
    requests = store.read("retraining_requests")

    lines = ["# Agent performance", f"_Generated {pd.Timestamp.now(tz='UTC'):%Y-%m-%d %H:%M} UTC_\n"]

    lines.append("## LLM calls and failures")
    if calls.empty:
        lines.append("_no LLM call logged yet_")
    else:
        summary = calls.groupby("agent").agg(
            calls=("call_id", "count"),
            failed=("status", lambda s: int((s == "failed").sum())),
            avg_latency_s=("latency_seconds", "mean"),
            p95_latency_s=("latency_seconds", lambda s: s.quantile(0.95)),
        ).reset_index()
        summary["failure_rate_%"] = (summary["failed"] / summary["calls"] * 100).round(1)
        lines.append(table(summary.round(2)))

        if not failures.empty:
            lines.append("\nFailures by type and fallback used:\n")
            lines.append(table(
                failures.groupby(["agent", "error_type", "fallback"])
                .size().reset_index(name="count")
            ))

    lines.append("\n## Agent runs")
    if not runs.empty:
        lines.append(table(
            runs.groupby(["agent", "status"]).size().reset_index(name="runs")
        ))

    lines.append("\n## Alert quality")
    ledger, observations = load_ledger_and_observations()
    lines.append(table(alert_quality(ledger, observations)))

    lines.append("\n## Drift detection")
    if drift.empty:
        lines.append("_no drift event logged_")
    else:
        lines.append(table(drift.drop(columns=["drift_id"]).tail(30)))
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

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)

    with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
        file.write("\n".join(lines) + "\n")

    print(f"Saved {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
