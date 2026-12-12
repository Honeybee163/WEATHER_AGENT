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

import sys
import traceback
import numpy as np
import pandas as pd

from data_processing.merge_data import merge_datasets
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
