"""
Hourly ingestion (GitHub Actions, every hour).

  1. fetch OpenWeather + AQICN and fuse them into one record
  2. save the record to the local mirror (always)
  3. send it to the Hopsworks Feature Store (observations + engineered
     features)

Step 3 is the part that can fail (Hopsworks down, network, quota). It does
not fail the run: the record is already safe in the mirror, the failure is
written to the fallback log, and the next successful run sends the newest
mirror rows again.
"""

import os
import sys
import traceback
import numpy as np
import pandas as pd

from data_cleaning.cleaning import clean_dataframe
from data_processing.merge_data import merge_datasets
from data_sources.historical_data import TIMEZONE, fetch_recent_gap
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

# Engineered features of this many newest hours are refreshed every hour
# (their 24-hour targets appear one day after the observation)
ENGINEERED_REFRESH_ROWS = 24 * 8


# GitHub starts scheduled runs late and sometimes skips them, so the hourly
# grid has holes (runs 4-8 hours apart). The LSTM needs 48 continuous hours
# and the rolling features need neighbours. Hours that no run has recorded
# are filled from the Open-Meteo recent-hours API (same variables, model
# analysis instead of a station). Live records are never overwritten.
GAP_FILL_HOURS = 72


def fill_gaps():

    # Number of hours added to the mirror. Never raises: the run goes on
    # without the extra hours.
    if os.getenv("GAP_FILL_DISABLED") == "1":
        return 0

    try:
        recent = fetch_recent_gap()

        if recent is None or recent.empty:
            return 0

        recent = recent.copy()

        recent["timestamp"] = pd.to_datetime(
            recent["timestamp"], utc=True
        ).dt.tz_convert(TIMEZONE)

        # The same imputation as for live data and the backfill
        cleaned = clean_dataframe(recent)

        local = pd.to_datetime(cleaned["timestamp"])

        cleaned["hour"] = local.dt.hour
        cleaned["month"] = local.dt.month

        cleaned["temperature_rolling_3h"] = (
            cleaned.set_index("timestamp")["temperature"]
            .rolling("3h", min_periods=3).mean().to_numpy()
        )

        mirror = fallback.read_mirror()

        have = (
            set(mirror["timestamp"].dt.floor("h")) if not mirror.empty else set()
        )

        hours = pd.to_datetime(cleaned["timestamp"], utc=True)

        newest = pd.Timestamp.now(tz="UTC").floor("h")

        missing = cleaned[
            (hours >= newest - pd.Timedelta(hours=GAP_FILL_HOURS))
            & ~hours.isin(have)
        ]

        if missing.empty:
            return 0

        features = prepare_features(missing)

        fallback.save_to_mirror(features)

        # Hopsworks gets these older hours too (resync starts here)
        fallback.mark_unsynced(features["timestamp"].min())

        print(f"Gap filling: {len(features)} missing hours added from Open-Meteo")

        return len(features)

    except Exception as error:

        print(f"WARNING: gap filling skipped - {type(error).__name__}: {error}")

        return 0


def fetch_record():

    # Fetch current weather and air quality and merge them
    combined_df = merge_datasets()

    if combined_df is None or combined_df.empty:
        raise RuntimeError("Weather or air quality data could not be fetched.")

    # The newest record is the observation of this run
    latest = combined_df.iloc[-1].to_dict()

    timestamp = pd.Timestamp(latest["timestamp"])

    latest["hour"] = timestamp.hour
    latest["month"] = timestamp.month

    # Needs the previous hours, the Forecast Agent calculates it again
    latest["temperature_rolling_3h"] = np.nan

    # Records of a down source have empty columns, never missing columns
    return prepare_features(
        pd.DataFrame([latest]).reindex(columns=list(latest))
    )


def engineered_from_mirror():

    # Features and targets of the newest days, built from the mirror (no
    # Hopsworks read). Needs the same function as training.
    mirror = fallback.read_mirror()

    if len(mirror) < 30:
        return None

    observations = mirror.rename(columns=fallback.PIPELINE_NAMES)

    return build_feature_frame(observations, with_targets=True)


def send_to_hopsworks(features):

    feature_store = connect_to_hopsworks()

    feature_group = create_feature_group(feature_store)

    # The new row and the newest mirror rows (heals an earlier outage)
    rows = fallback.resync_rows()

    insert_features(
        feature_group,
        rows if not rows.empty else features
    )

    frame = engineered_from_mirror()

    if frame is not None:
        write_engineered_features(
            feature_store, frame, last_rows=ENGINEERED_REFRESH_ROWS
        )


def run_ingestion():

    print("\nStarting hourly ingestion...")

    features = fetch_record()

    # 1. Mirror first: this copy cannot be lost by a Hopsworks problem
    rows = fallback.save_to_mirror(features)

    print(f"Observation saved to the local mirror ({rows} rows)")

    fill_gaps()

    # 2. Hopsworks Feature Store
    try:
        if not store.fs_enabled():
            raise RuntimeError("Hopsworks is not configured")

        send_to_hopsworks(features)

        fallback.clear_unsynced()

    except Exception as error:

        fallback.mark_unsynced(features["timestamp"].min())

        reason = f"{type(error).__name__}: {error}"

        print(
            "::warning::Hopsworks ingestion failed, the observation is in the "
            f"local mirror and will be sent by the next run - {reason}"
        )

        store.log_fallback(
            "ingestion", "Hopsworks Feature Store", "local mirror", reason
        )

    store.flush()

    print(f"\nIngestion completed: {features['timestamp'].iloc[0]}")

    return features


if __name__ == "__main__":

    try:
        run_ingestion()

    except Exception as error:

        # Nothing could be fetched at all: GitHub Actions marks the step failed
        print(f"::error::Ingestion failed - {error}")
        traceback.print_exc()
        sys.exit(1)