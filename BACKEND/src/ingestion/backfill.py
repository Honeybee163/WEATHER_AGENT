"""
Historical backfill: runs the SAME feature code for past dates and
stores the hourly records in the Hopsworks Feature Store. Targets
(+24 hours) are created later from this history by the training pipeline,
the newest 24 hours have no target and are used for forecasting only.

    python -m src.ingestion.backfill --days 90
"""

import sys
import argparse
import traceback
import pandas as pd

from data_sources.historical_data import fetch_historical
from data_cleaning.cleaning import clean_dataframe
from feature_store.hopsworks_feature_store import (
    connect_to_hopsworks,
    create_feature_group,
    insert_features,
    prepare_features,
)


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

    group = create_feature_group(connect_to_hopsworks())

    insert_features(group, features)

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
