"""
Historical backfill: runs the SAME feature code for past dates and
stores the hourly records in the Hopsworks Feature Store (and in the local
mirror, which is the fallback when Hopsworks is down).

Targets (+24 hours) are created with the same function as in training
(create_targets, exact-timestamp shift). The newest 24 hours have no
target and are used for forecasting only.

    python -m src.ingestion.backfill --days 90
"""

import sys
import argparse
import traceback
import pandas as pd

from data_sources.historical_data import fetch_historical
from data_cleaning.cleaning import clean_dataframe
from feature_engineering.f_engineering import build_feature_frame
from feature_store.hopsworks_feature_store import (
    connect_to_hopsworks,
    create_feature_group,
    insert_features,
    prepare_features,
    write_engineered_features,
)
from feature_store import fallback
from monitoring import store


def run_backfill(days=90):

    print(f"\nBackfill of the last {days} days...")

    history = fetch_historical(days)

    if history is None or len(history) == 0:
        raise RuntimeError("No historical data could be fetched.")

    # Same imputation strategy as for the live data
    history = clean_dataframe(history)

    timestamps = pd.to_datetime(history["timestamp"])

    history["hour"] = timestamps.dt.hour
    history["month"] = timestamps.dt.month

    history["temperature_rolling_3h"] = (
        history.set_index("timestamp")["temperature"]
        .rolling("3h", min_periods=3).mean().to_numpy()
    )

    features = prepare_features(history)

    # 1. Mirror first (fallback copy)
    rows = fallback.save_to_mirror(features)

    print(f"Backfill saved to the local mirror ({rows} rows)")

    # 2. Feature Store: observations, then engineered features + targets
    try:
        if not store.fs_enabled():
            raise RuntimeError("Hopsworks is not configured")

        feature_store = connect_to_hopsworks()

        insert_features(create_feature_group(feature_store), features)

        frame = build_feature_frame(
            features.rename(columns=fallback.PIPELINE_NAMES),
            with_targets=True
        )

        write_engineered_features(feature_store, frame)

        fallback.clear_unsynced()

    except Exception as error:

        fallback.mark_unsynced(features["timestamp"].min())

        reason = f"{type(error).__name__}: {error}"

        print(
            "::warning::Hopsworks backfill failed, the history is in the "
            f"local mirror and is sent by the next hourly run - {reason}"
        )

        store.log_fallback(
            "backfill", "Hopsworks Feature Store", "local mirror", reason
        )

    store.flush()

    print(f"\nBackfill completed: {len(features)} rows")

    return features


if __name__ == "__main__":

    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=90)

    try:
        run_backfill(parser.parse_args().days)

    except Exception as error:
        print(f"::error::Backfill failed - {error}")
        traceback.print_exc()
        sys.exit(1)
