"""
Training pipeline (runs daily and when the Drift Agent asks for it).

  1. Features and observations from the Hopsworks Feature Store
  2. Same feature code as the Forecast Agent (build_feature_frame)
  3. Time-based train / validation / test split (no shuffling)
  4. Naive baseline (the value of 24 hours before the forecast time)
  5. Three model families: SARIMAX (statistical), Random Forest
     (classical ML) and LSTM (deep learning), plus the two extra metrics
  6. Comparison with RMSE, MAE and R2 and the explanations (SHAP, LIME)
  7. Model Registry: a model is replaced only when the new one is better
  8. Artifacts for the dashboard and a log of the run
"""

import os
import sys
import json
import argparse
import traceback
import pandas as pd
from datetime import datetime

from dotenv import load_dotenv

from monitoring import store
from feature_engineering.f_engineering import build_feature_frame
from feature_store.hopsworks_feature_store import (
    FEATURE_COLUMNS,
    FEATURE_GROUP_NAME,
    FEATURE_GROUP_VERSION,
    TIME_COLUMN,
)
from training.retraining_requests import (
    complete_request,
    pending_requests,
)
from training import artifacts

load_dotenv()

TRAINING_DATA_PATH = "data/processed/training_weather.csv"

LOCAL_OBSERVATIONS_PATH = "data/processed/combined_weather.csv"

# One week of hourly data is the minimum for a daily pattern (SARIMAX)
MIN_ROWS = 24 * 7 + 48


# ---------------------------------------
# Step 1: Observations from the Feature Store
# ---------------------------------------

def load_observations(local=False):

    if local or not store.fs_enabled():

        if not os.path.exists(LOCAL_OBSERVATIONS_PATH):
            raise FileNotFoundError(
                f"No Hopsworks connection and no {LOCAL_OBSERVATIONS_PATH}"
            )

        print(f"\nObservations from the local file: {LOCAL_OBSERVATIONS_PATH}")

        return pd.read_csv(LOCAL_OBSERVATIONS_PATH)

    feature_store = store.get_project().get_feature_store()

    group = feature_store.get_feature_group(
        FEATURE_GROUP_NAME,
        version=FEATURE_GROUP_VERSION
    )

    observations = group.read()

    # Back to the column names of the data pipeline
    observations = observations.rename(
        columns={new: old for old, new in FEATURE_COLUMNS.items()}
    )

    print(f"\nObservations from the Feature Store: {len(observations)} rows")

    return observations


# ---------------------------------------
# Steps 2 to 7
# ---------------------------------------

def run_step(name, step, required=False):

    # A failed model family must not stop the others
    print("\n" + "=" * 50)
    print(f"  {name}")
    print("=" * 50)

    try:
        return step()

    except Exception as error:

        print(f"\n{name} FAILED: {error}")
        traceback.print_exc()

        if required:
            raise

        return None


def run_training(trigger="daily", request_id=None, local=False,
                 skip_lstm=False, skip_registry=False, plots=False):

    started = pd.Timestamp.now(tz="UTC")

    run_id = store.new_id("train-")

    print(f"\nTraining run {run_id} (trigger: {trigger})")

    status, decisions, rows = "failed", None, 0

    try:
        observations = load_observations(local)

        frame = build_feature_frame(observations, with_targets=True)

        rows = len(frame)

        if rows < MIN_ROWS:
            raise RuntimeError(
                f"Only {rows} hourly rows, at least {MIN_ROWS} are needed. "
                "Run the historical backfill first."
            )

        os.makedirs("data/processed", exist_ok=True)

        frame.to_csv(TRAINING_DATA_PATH, index=False)

        print(
            f"\nTraining frame: {frame.shape} "
            f"({frame['timestamp'].min():%Y-%m-%d} -> "
            f"{frame['timestamp'].max():%Y-%m-%d})"
        )

        # Time-based split and the naive baseline
        from models.baseline_model import run_baseline
        run_step("Naive baseline and time-based split", run_baseline, required=True)

        # Three model families
        from models.random_forest import run_random_forest
        run_step("Random Forest (classical ML)", run_random_forest, required=True)

        from models.sarimax_model import run_sarimax
        run_step("SARIMAX (statistical)", run_sarimax)

        if not skip_lstm:
            from models.lstm_model import run_lstm
            run_step("LSTM (deep learning)", run_lstm)

        # Rain probability and wind direction
        from models.extra_models import run_extra_models
        run_step("Extra models (rain probability, wind direction)", run_extra_models)

        # Comparison, SHAP and the best model of each metric
        from models.model_comparison import run_comparison
        run_step("Model comparison and SHAP", run_comparison, required=True)

        # Model Registry: champion rule
        if skip_registry or not store.fs_enabled():
            print("\nModel Registry skipped (no Hopsworks connection).")

        else:
            from feature_store.model_registry import run_model_registry

            decisions = run_step(
                "Model Registry (champion rule)",
                lambda: run_model_registry(write_ledger=False),
                required=True
            )

        # Artifacts for the dashboard
        run_step("EDA summary", lambda: artifacts.write_eda(frame))
        run_step("Drift reference", artifacts.write_drift_reference)
        run_step("LIME explanations", artifacts.write_lime)

        artifacts.copy_results(with_plots=plots)

        status = "ok"

    except Exception as error:

        print(f"\nTRAINING FAILED: {error}")
        traceback.print_exc()

    duration = (pd.Timestamp.now(tz="UTC") - started).total_seconds()

    decisions_json = (
        decisions.drop(columns="checked_at", errors="ignore").to_json(
            orient="records"
        )
        if decisions is not None else "[]"
    )

    store.append("training_runs", {
        "run_id": run_id,
        "started_at": started.isoformat(),
        "trigger": trigger,
        "request_id": request_id or "",
        "rows": rows,
        "duration_seconds": round(duration, 1),
        "status": status,
        "decisions_json": decisions_json,
    })

    # The run answers the request that started it (and every other open one)
    if status == "ok":

        try:
            open_requests = pending_requests()

            ids = set(open_requests["request_id"]) if not open_requests.empty else set()

            if request_id:
                ids.add(request_id)

            for pending_id in ids:
                complete_request(pending_id, "done", f"trained in {run_id}")

        except Exception as error:
            print(f"Could not close the retraining requests - {error}")

    elif request_id:
        complete_request(request_id, "failed", f"training {run_id} failed")

    with open(artifacts.artifact_path("training_summary.json"), "w") as file:
        json.dump({
            "run_id": run_id,
            "trigger": trigger,
            "request_id": request_id,
            "status": status,
            "rows": rows,
            "finished_at": pd.Timestamp.now(tz="UTC").isoformat(),
            "duration_seconds": round(duration, 1),
            "decisions": json.loads(decisions_json),
        }, file, indent=2)

    store.flush()

    print(f"\nTraining {status} in {duration / 60:.1f} minutes")

    return status == "ok"


if __name__ == "__main__":

    parser = argparse.ArgumentParser(description="AgentWeather training")

    parser.add_argument("--reason", default="daily",
                        help="daily, drift or manual")
    parser.add_argument("--request-id", default=None,
                        help="retraining request of the Drift Agent")
    parser.add_argument("--local", action="store_true",
                        help="use data/processed/combined_weather.csv")
    parser.add_argument("--skip-lstm", action="store_true")
    parser.add_argument("--skip-registry", action="store_true")
    parser.add_argument("--plots", action="store_true",
                        help="also save the SHAP plots as images")

    arguments = parser.parse_args()

    ok = run_training(
        trigger=arguments.reason,
        request_id=arguments.request_id or None,
        local=arguments.local,
        skip_lstm=arguments.skip_lstm,
        skip_registry=arguments.skip_registry,
        plots=arguments.plots
    )

    # GitHub Actions marks the step as failed
    sys.exit(0 if ok else 1)
