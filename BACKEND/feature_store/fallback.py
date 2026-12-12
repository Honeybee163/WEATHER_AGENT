"""
Observations with a Hopsworks fallback.

Primary store : Hopsworks feature group `weather_features`.
Fallback      : the local mirror `observations.csv` (MIRROR_DIR). On GitHub
                Actions the mirror is the `data-mirror` branch, which is
                committed after every hourly run, so a Hopsworks outage
                does not lose observations and does not stop forecasts.

Writing : every observation is written to the mirror FIRST, then to
          Hopsworks. After an outage the newest mirror rows are sent again
          (inserts are upserts by timestamp), so Hopsworks heals itself.
Reading : Hopsworks and mirror are combined (Hopsworks wins on the same
          hour); when Hopsworks cannot be read the mirror is used alone.
"""

import os
import pandas as pd

from monitoring import store
from feature_store.hopsworks_feature_store import (
    FEATURE_COLUMNS,
    FEATURE_GROUP_NAME,
    FEATURE_GROUP_VERSION,
    TIME_COLUMN,
    prepare_features,
)

OBSERVATIONS_MIRROR = os.path.join(store.MIRROR_DIR, "observations.csv")

# Older runs of the project kept the observations here
LEGACY_OBSERVATIONS = "data/processed/combined_weather.csv"

MAX_MIRROR_ROWS = 20000

# File with the first hour that Hopsworks does not have yet (exists only
# after a failed send). Part of the mirror, so it survives the runner.
UNSYNCED_FILE = os.path.join(store.MIRROR_DIR, "unsynced_since.txt")

# Rows before the first unsynced hour that are sent again for safety
RESYNC_MARGIN_HOURS = 6

# Hopsworks feature name -> name used by the pipeline
PIPELINE_NAMES = {new: old for old, new in FEATURE_COLUMNS.items()}


# ---------------------------------------
# Mirror
# ---------------------------------------

def read_mirror():

    if not os.path.exists(OBSERVATIONS_MIRROR):
        return pd.DataFrame()

    try:
        mirror = pd.read_csv(OBSERVATIONS_MIRROR)

    except Exception as error:
        print(f"WARNING: observation mirror not readable - {error}")
        return pd.DataFrame()

    mirror[TIME_COLUMN] = pd.to_datetime(mirror[TIME_COLUMN], utc=True)

    return mirror


def save_to_mirror(features):

    # features: output of prepare_features() (Hopsworks column names).
    # Upsert by time: the new row replaces an old row of the same hour.
    os.makedirs(os.path.dirname(OBSERVATIONS_MIRROR) or ".", exist_ok=True)

    current = read_mirror()

    new = features.copy()

    new[TIME_COLUMN] = pd.to_datetime(new[TIME_COLUMN], utc=True)

    combined = pd.concat([current, new], ignore_index=True)

    combined = combined.drop_duplicates(
        subset=[TIME_COLUMN], keep="last"
    ).sort_values(TIME_COLUMN).tail(MAX_MIRROR_ROWS)

    combined.to_csv(OBSERVATIONS_MIRROR, index=False)

    return len(combined)


def mark_unsynced(since):

    # Remember the first hour that Hopsworks is missing
    since = pd.Timestamp(since)

    since = since.tz_localize("UTC") if since.tzinfo is None else since

    current = unsynced_since()

    if current is not None and current <= since:
        return

    os.makedirs(os.path.dirname(UNSYNCED_FILE) or ".", exist_ok=True)

    with open(UNSYNCED_FILE, "w") as file:
        file.write(since.isoformat())


def unsynced_since():

    if not os.path.exists(UNSYNCED_FILE):
        return None

    try:
        with open(UNSYNCED_FILE) as file:
            return pd.Timestamp(file.read().strip())

    except Exception:
        return None


def clear_unsynced():

    if os.path.exists(UNSYNCED_FILE):
        os.remove(UNSYNCED_FILE)


def resync_rows():

    # Mirror rows that Hopsworks may not have: everything since the first
    # unsynced hour, or the last few hours when nothing is known to be missing
    mirror = read_mirror()

    if mirror.empty:
        return mirror

    since = unsynced_since()

    if since is None:
        since = mirror[TIME_COLUMN].max()

    start = since - pd.Timedelta(hours=RESYNC_MARGIN_HOURS)

    return prepare_features_from_mirror(mirror[mirror[TIME_COLUMN] >= start])


def prepare_features_from_mirror(mirror):

    # The mirror already has the Hopsworks names, only the types are fixed
    renamed = mirror.rename(columns=PIPELINE_NAMES)

    return prepare_features(renamed)


# ---------------------------------------
# Reading
# ---------------------------------------

def read_remote(feature_store):

    group = feature_store.get_feature_group(
        FEATURE_GROUP_NAME,
        version=FEATURE_GROUP_VERSION
    )

    try:
        return group.read()

    except Exception:
        return group.read(read_options={"use_hive": True})


def load_observations(feature_store=None):

    # Returns (observations, source). Columns are the pipeline names
    # (temperature, AQI, PM2.5, ...). Raises only when no source has data.
    remote, reason = None, None

    if store.fs_enabled():

        try:
            if feature_store is None:
                feature_store = store.get_project().get_feature_store()

            remote = read_remote(feature_store)

        except Exception as error:

            reason = f"{type(error).__name__}: {error}"

            print(f"WARNING: Hopsworks observations not available - {reason}")

            store.log_fallback(
                "observations", "Hopsworks feature group", "local mirror",
                reason
            )

            remote = None

    mirror = read_mirror()

    frames, source = [], []

    if not mirror.empty:
        frames.append(mirror)
        source.append("mirror")

    if remote is not None and not remote.empty:
        remote = remote.copy()
        remote[TIME_COLUMN] = pd.to_datetime(remote[TIME_COLUMN], utc=True)
        frames.append(remote)          # last: wins on the same hour
        source.append("hopsworks")

    if not frames:

        if os.path.exists(LEGACY_OBSERVATIONS):

            print(f"Observations from the old local file: {LEGACY_OBSERVATIONS}")

            return pd.read_csv(LEGACY_OBSERVATIONS), "legacy_file"

        raise RuntimeError(
            "No observations: Hopsworks is not available "
            f"({reason or 'not configured'}) and the local mirror is empty."
        )

    data = pd.concat(frames, ignore_index=True)

    data[TIME_COLUMN] = pd.to_datetime(data[TIME_COLUMN], utc=True)

    data = data.sort_values(TIME_COLUMN, kind="stable").drop_duplicates(
        subset=[TIME_COLUMN], keep="last"
    ).reset_index(drop=True)

    data = data.rename(columns=PIPELINE_NAMES)

    label = "+".join(reversed(source))

    print(f"Observations: {len(data)} rows from {label}")

    return data, label
