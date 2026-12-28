"""
Send everything that is in the local mirror (the data-mirror branch) to
Hopsworks, and say exactly what worked and what did not.

Use it when the Hopsworks data is older than the mirror (the dashboard shows
"The Hopsworks data is older than the mirror"). Every insert is an upsert by
primary key, so running it twice does no harm.

    python -m src.ingestion.sync_mirror            # all tables
    python -m src.ingestion.sync_mirror --wait     # wait for each Hopsworks job

The exit code is 1 when something failed. The error text of each failure is
printed in full: it is the reason why the hourly runs could not write.
"""

import sys
import argparse
import traceback
import pandas as pd

from feature_engineering.f_engineering import build_feature_frame
from feature_store import fallback
from feature_store.hopsworks_feature_store import (
    connect_to_hopsworks,
    create_feature_group,
    insert_features,
    write_engineered_features,
)
from monitoring import store

CHUNK_ROWS = 500


def sync_observations(feature_store):

    mirror = fallback.read_mirror()

    if mirror.empty:
        return "skipped (mirror has no observations)"

    rows = fallback.prepare_features_from_mirror(mirror)

    insert_features(create_feature_group(feature_store), rows)

    frame = build_feature_frame(
        rows.rename(columns=fallback.PIPELINE_NAMES), with_targets=True
    )

    engineered = write_engineered_features(feature_store, frame)

    return (
        f"{len(rows)} observation rows"
        + ("" if engineered else " (engineered features NOT written, see above)")
    )


def sync_table(table, wait):

    local = store.read_local(table)

    pending = store.read_pending(table)

    frames = [f for f in (local, pending) if not f.empty]

    if not frames:
        return "skipped (no local rows)"

    data = store.prepare(table, pd.concat(frames, ignore_index=True))

    data = data.drop_duplicates(
        subset=store.TABLES[table]["primary_key"], keep="last"
    ).reset_index(drop=True)

    group = store.get_feature_group(table, create=True)

    for start in range(0, len(data), CHUNK_ROWS):

        group.insert(
            data.iloc[start:start + CHUNK_ROWS],
            write_options={"wait_for_job": wait}
        )

    store.clear_pending(table)

    return f"{len(data)} rows"


def run_sync(wait=False):

    results = {}

    try:
        feature_store = connect_to_hopsworks()

    except Exception as error:

        print(f"::error::Cannot connect to Hopsworks - {type(error).__name__}: {error}")

        return {"connection": f"FAILED: {type(error).__name__}: {error}"}

    try:
        results["observations"] = sync_observations(feature_store)

    except Exception as error:

        results["observations"] = f"FAILED: {type(error).__name__}: {error}"

        traceback.print_exc()

    for table in store.TABLES:

        try:
            results[table] = sync_table(table, wait)

        except Exception as error:

            results[table] = f"FAILED: {type(error).__name__}: {error}"

            print(f"::warning::{table} failed - {error}")

    print("\nSync result")

    for name, outcome in results.items():
        print(f"  {name:22s} {outcome}")

    return results


if __name__ == "__main__":

    parser = argparse.ArgumentParser()
    parser.add_argument("--wait", action="store_true")

    outcome = run_sync(parser.parse_args().wait)

    failed = [k for k, v in outcome.items() if str(v).startswith("FAILED")]

    if failed:
        print(f"::error::Not synced: {', '.join(failed)}")
        sys.exit(1)