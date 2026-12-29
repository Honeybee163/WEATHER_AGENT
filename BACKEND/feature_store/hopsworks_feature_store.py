# 


import os
import pandas as pd
from dotenv import load_dotenv

load_dotenv()


# ---------------------------------------
# Configuration
# ---------------------------------------

INPUT_PATH = "data/processed/training_weather.csv"

FEATURE_GROUP_NAME = "weather_features"
# Version 2: pollutants added, the Random Forest models need them
FEATURE_GROUP_VERSION = 2

# Processed column -> Hopsworks feature name
# (Hopsworks feature names must be lowercase)
FEATURE_COLUMNS = {
    "timestamp": "timestamp",
    "temperature": "temperature",
    "humidity": "humidity",
    "precipitation": "precipitation",
    "rain_probability": "rain_probability",
    "AQI": "aqi",
    "uv_index": "uv_index",
    "wind_speed": "wind_speed",
    "wind_direction": "wind_direction",
    "PM2.5": "pm25",
    "PM10": "pm10",
    "O3": "o3",
    "NO2": "no2",
    "SO2": "so2",
    "CO": "co",
    "hour": "hour",
    "month": "month",
    "temperature_rolling_3h": "temp_rolling_3h",
}

# ---------------------------------------
# Engineered features and targets (second feature group)
# ---------------------------------------
# weather_features holds the raw observations. This group holds the model
# features (time features, rolling means, rates of change) and the targets
# (the value 24 hours later). The newest 24 hours have no target (empty):
# they are used for forecasting only.

ENGINEERED_GROUP_NAME = "weather_engineered_features"
# Version 2: a stream group (written through Kafka). Version 1 wrote directly
# to HDFS and failed with "RPC listener disconnected" (a group cannot change
# its write mode, so a new version is needed).
ENGINEERED_GROUP_VERSION = 2

ENGINEERED_COLUMNS = [
    "timestamp", "temperature", "humidity", "precipitation",
    "rain_probability", "uv_index", "wind_speed", "wind_direction", "AQI",
    "PM2.5", "PM10", "O3", "NO2", "SO2", "CO", "hour", "day", "month",
    "day_of_week", "hour_sin", "hour_cos", "month_sin", "month_cos",
    "temperature_rolling_3h", "humidity_rolling_3h", "AQI_rolling_3h",
    "wind_speed_rolling_3h", "temperature_change", "humidity_change",
    "AQI_change", "wind_speed_change", "rain_flag", "wind_dir_sin",
    "wind_dir_cos", "target_temperature", "target_humidity",
    "target_precipitation", "target_uv_index", "target_AQI",
    "target_wind_speed", "target_rain_probability", "target_wind_dir_sin",
    "target_wind_dir_cos",
]

ENGINEERED_INTEGERS = ["hour", "day", "month", "day_of_week"]


def engineered_name(column):

    # Hopsworks feature names are lowercase without dots
    return column.lower().replace(".", "")


def prepare_engineered(frame):

    # Fixed schema: missing columns (for example the targets of the newest
    # 24 hours) are empty, never missing
    data = frame.reindex(columns=ENGINEERED_COLUMNS).copy()

    data["timestamp"] = pd.to_datetime(data["timestamp"], utc=True)

    data = data.dropna(subset=["timestamp"]).drop_duplicates(
        subset=["timestamp"], keep="last"
    ).sort_values("timestamp").reset_index(drop=True)

    for column in ENGINEERED_COLUMNS[1:]:

        data[column] = (
            data[column].fillna(0).astype("int64")
            if column in ENGINEERED_INTEGERS
            else pd.to_numeric(data[column], errors="coerce").astype("float64")
        )

    return data.rename(columns={c: engineered_name(c) for c in data.columns})


def get_engineered_group(feature_store):

    return feature_store.get_or_create_feature_group(
        name=ENGINEERED_GROUP_NAME,
        version=ENGINEERED_GROUP_VERSION,
        description="Engineered features and 24-hour targets of the models",
        primary_key=[TIME_COLUMN],
        event_time=TIME_COLUMN,
        stream=True,
    )


def write_engineered_features(feature_store, frame, last_rows=None):

    # Not essential for the forecast: the Forecast Agent and the training
    # run rebuild the same frame from the observations. A failure is logged
    # and returned, it never stops a run.
    try:
        data = prepare_engineered(
            frame.tail(last_rows) if last_rows else frame
        )

        get_engineered_group(feature_store).insert(
            data,
            write_options={"wait_for_job": False}
        )

        print(f"Engineered features written: {len(data)} rows")

        return True

    except Exception as error:

        print(f"WARNING: engineered features not written - {error}")

        return False


# Each row is one hour, so the time is the unique key
TIME_COLUMN = "timestamp"

INTEGER_COLUMNS = ["hour", "month"]


# ---------------------------------------
# Step 1: Connect to Hopsworks
# ---------------------------------------

def connect_to_hopsworks():

    # One shared login (monitoring.store): a down Hopsworks costs one
    # timeout per run, not one per call.
    from monitoring import store

    if not store.fs_enabled():
        raise ValueError(
            "HOPSWORKS_API_KEY and HOPSWORKS_PROJECT "
            "must be set (and DISABLE_HOPSWORKS must not be 1)."
        )

    project = store.get_project()

    print(f"Connected to Hopsworks project: {project.name}")

    return project.get_feature_store()


# ---------------------------------------
# Step 2: Load and prepare processed data
# ---------------------------------------

def prepare_features(df):

    df = df[list(FEATURE_COLUMNS)].rename(columns=FEATURE_COLUMNS)

    # Hopsworks stores time in UTC
    df[TIME_COLUMN] = pd.to_datetime(
        df[TIME_COLUMN],
        utc=True,
        errors="coerce"
    )

    df = df.dropna(
        subset=[TIME_COLUMN]
    ).drop_duplicates(
        subset=[TIME_COLUMN],
        keep="last"
    ).sort_values(TIME_COLUMN).reset_index(drop=True)

    # One fixed type for every feature
    for col in df.columns.drop(TIME_COLUMN):

        df[col] = (
            df[col].astype("int64")
            if col in INTEGER_COLUMNS
            else df[col].astype("float64")
        )

    return df


def load_features():

    if not os.path.exists(INPUT_PATH):
        raise FileNotFoundError(
            f"File not found: {INPUT_PATH}"
        )

    df = prepare_features(pd.read_csv(INPUT_PATH))

    print(f"\nFeatures loaded: {df.shape}")

    return df


# ---------------------------------------
# Step 3: Create Feature Group
# ---------------------------------------

def add_missing_features(feature_group):

    # An older version of this feature group may exist without some
    # columns (e.g. the pollutants). Insert then fails with
    # "does not exist in feature group", so the missing columns are
    # added to the existing group. Old rows keep null in them.

    existing = {
        feature.name.lower() for feature in (feature_group.features or [])
    }

    # New group: the schema is created by the first insert
    if not existing:
        return

    missing = [
        name for name in FEATURE_COLUMNS.values() if name not in existing
    ]

    if not missing:
        return

    from hsfs.feature import Feature

    print(f"Adding missing features to feature group: {missing}")

    try:
        feature_group.append_features([
            Feature(
                name=name,
                type="bigint" if name in INTEGER_COLUMNS else "double"
            )
            for name in missing
        ])

    except Exception as error:
        raise RuntimeError(
            f"Could not add {missing} to '{FEATURE_GROUP_NAME}' version "
            f"{FEATURE_GROUP_VERSION}: {error}. Set FEATURE_GROUP_VERSION "
            "to a new number (e.g. 3) to create a fresh feature group."
        ) from error


def create_feature_group(feature_store):

    feature_group = feature_store.get_or_create_feature_group(
        name=FEATURE_GROUP_NAME,
        version=FEATURE_GROUP_VERSION,
        description="Hourly weather and air quality features of Lahore",
        primary_key=[TIME_COLUMN],
        event_time=TIME_COLUMN
    )

    add_missing_features(feature_group)

    return feature_group


# ---------------------------------------
# Step 4: Insert data
# ---------------------------------------

def insert_features(feature_group, df):

    # Waits until Hopsworks has finished writing the data
    feature_group.insert(
        df,
        write_options={"wait_for_job": True}
    )

    print(
        f"Inserted {len(df)} rows into "
        f"'{FEATURE_GROUP_NAME}' (version {FEATURE_GROUP_VERSION})"
    )


# ---------------------------------------
# Step 5: Retrieve data
# ---------------------------------------

def retrieve_features(feature_group, expected_rows):

    retrieved = feature_group.read()

    retrieved = retrieved.sort_values(TIME_COLUMN).reset_index(drop=True)

    print(f"\nRetrieved rows: {len(retrieved)} (inserted: {expected_rows})")

    if len(retrieved) != expected_rows:
        print("WARNING: Retrieved row count is different.")

    print(retrieved.tail())

    return retrieved


# ---------------------------------------
# Main Feature Store pipeline
# ---------------------------------------

def run_feature_store():

    print("\nStarting Hopsworks Feature Store...")

    feature_store = connect_to_hopsworks()

    df = load_features()

    feature_group = create_feature_group(feature_store)

    insert_features(feature_group, df)

    retrieved = retrieve_features(feature_group, len(df))

    print("\nHopsworks Feature Store Completed!")

    return retrieved


if __name__ == "__main__":

    run_feature_store()