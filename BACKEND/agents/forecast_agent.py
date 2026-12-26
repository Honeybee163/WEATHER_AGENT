import os
import joblib
import numpy as np
import pandas as pd
from datetime import datetime, timezone

from feature_engineering.f_engineering import build_feature_frame
from feature_store import fallback, model_cache
from feature_store.hopsworks_feature_store import TIME_COLUMN
from feature_store.model_registry import (
    MODEL_NAMES,
    UNITS,
    FORECAST_HOURS,
    get_champion
)
from models.baseline_model import METRICS, TIMEZONE
from models.extra_models import EXTRA_METRICS
from models.sarimax_model import serve_forecast
from agents.shared_state import get_logger, load_state, update_state
from monitoring import store

logger = get_logger("forecast_agent")


# ---------------------------------------
# Configuration
# ---------------------------------------

# Forecast is not reliable if the newest features are older
MAX_FEATURE_AGE_HOURS = 6

# LSTM input length and the minimum recent data for SARIMAX
LSTM_INPUT_HOURS = 48
SARIMAX_MIN_RECENT_HOURS = 24

# The six metrics of the models plus rain probability and wind direction
ALL_METRICS = METRICS + EXTRA_METRICS

# Name of the forecast in the shared state (alert agent keys)
STATE_KEYS = {metric: metric.lower() for metric in ALL_METRICS}

# Column of the latest observation used by the naive backup forecast
NAIVE_SOURCE = {
    "rain_probability": "rain_flag",
}


# ---------------------------------------
# Step 1: Latest features from Hopsworks
# ---------------------------------------

def load_latest_features(feature_store=None):

    # Observations: Hopsworks + local mirror (or the mirror alone when
    # Hopsworks cannot be read), see feature_store/fallback.py
    history, source = fallback.load_observations(feature_store)

    history[TIME_COLUMN] = pd.to_datetime(
        history[TIME_COLUMN],
        utc=True
    ).dt.tz_convert(TIMEZONE)

    history = history.sort_values(
        TIME_COLUMN
    ).drop_duplicates(
        subset=[TIME_COLUMN],
        keep="last"
    ).reset_index(drop=True)

    # Same hourly grid, cleaning and feature code as in training
    features = build_feature_frame(history, with_targets=False)

    latest = features.iloc[-1]

    age = (
        pd.Timestamp.now(tz=TIMEZONE) - latest[TIME_COLUMN]
    ) / pd.Timedelta(hours=1)

    if age > MAX_FEATURE_AGE_HOURS:
        logger.warning(
            f"Latest features are {age:.1f} hours old "
            f"(limit {MAX_FEATURE_AGE_HOURS}). Run the data pipeline first."
        )

    print(f"\nLatest features: {latest[TIME_COLUMN]} ({len(features)} rows)")

    return features, latest, age, source


def build_hourly(history):

    # Same hourly series as in the LSTM and SARIMAX training
    data = history.set_index(TIME_COLUMN)

    data.index = data.index.tz_localize(None)

    metrics = [col for col in METRICS if col in data.columns]

    hourly = data[metrics].resample("1h").mean()

    hourly["hour_sin"] = np.sin(2 * np.pi * hourly.index.hour / 24)
    hourly["hour_cos"] = np.cos(2 * np.pi * hourly.index.hour / 24)

    return hourly


# ---------------------------------------
# Step 2: Best (champion) models from Model Registry
# ---------------------------------------

def load_champion(registry, metric):

    # 1. the champion of the Hopsworks Model Registry (a download only when
    #    the cached copy is another version), 2. the model cache,
    #    3. LookupError (the caller uses the naive forecast)
    reason = None

    if registry is not None:

        try:
            champion = get_champion(registry, MODEL_NAMES[metric])

            if champion is None:
                raise LookupError(f"no model registered for {metric}")

            cached = model_cache.cached_files(metric)

            if cached is not None and cached["version"] == champion.version:
                return cached

            files = model_cache.find_files(champion.download())

            kind = next(
                (k for k in ("random_forest", "sarimax", "lstm") if files[k]),
                None
            )

            if kind is not None:
                try:
                    model_cache.cache_model(
                        metric, MODEL_NAMES[metric], kind, champion.version,
                        champion.training_metrics, files[kind],
                        files["scaler"], source="registry download"
                    )
                except Exception as error:
                    logger.warning(f"{metric}: model not cached - {error}")

            return {
                "name": MODEL_NAMES[metric],
                "version": champion.version,
                **files,
                "source": "registry",
            }

        except Exception as error:

            reason = f"{type(error).__name__}: {error}"

    cached = model_cache.cached_files(metric)

    if cached is not None:

        logger.warning(
            f"{metric}: using the cached model "
            f"(registry: {reason or 'not reachable'})"
        )

        # Only a real outage is a fallback event (no Hopsworks configured
        # is a plain local run)
        if store.fs_enabled():
            store.log_fallback(
                f"forecast.{metric}", "Hopsworks Model Registry",
                "local model cache", reason or "registry not reachable"
            )

        return cached

    raise LookupError(
        f"no model for {metric} (registry: {reason or 'not reachable'}, "
        "no cached model)"
    )


def model_type(files):

    # The registered model contains one model file
    for kind in ("random_forest", "sarimax", "lstm"):

        if files[kind]:
            return kind

    raise LookupError("no model file found")


# ---------------------------------------
# Step 3: Forecast of each model type
# ---------------------------------------

def predict_random_forest(model_file, latest):

    pipeline = joblib.load(model_file)

    names = list(pipeline.feature_names_in_)

    missing = [name for name in names if name not in latest.index]

    if missing:
        logger.warning(f"Missing features (filled by imputer): {missing}")

    X = pd.DataFrame(
        [latest.reindex(names).astype(float)]
    )

    return float(pipeline.predict(X)[0])


# Longest hole in the LSTM input window that is bridged by interpolation
LSTM_MAX_GAP_HOURS = 3


def predict_lstm(model_file, scaler_file, hourly):

    from tensorflow import keras

    window = hourly.iloc[-LSTM_INPUT_HOURS:].copy()

    if len(window) < LSTM_INPUT_HOURS:
        raise ValueError(
            f"LSTM needs {LSTM_INPUT_HOURS} hourly rows, found {len(window)}"
        )

    # Short holes (up to 3 hours, between two real values) are bridged;
    # anything longer means the data is not trustworthy for the LSTM
    window = window.interpolate(
        method="linear", limit=LSTM_MAX_GAP_HOURS, limit_area="inside"
    )

    if window.isna().any().any():
        raise ValueError(
            f"LSTM needs {LSTM_INPUT_HOURS} hourly rows without gaps "
            f"longer than {LSTM_MAX_GAP_HOURS} hours"
        )

    scaler = joblib.load(scaler_file)

    model = keras.models.load_model(model_file)

    scaled = scaler.transform(window)[np.newaxis, :, :]

    predicted = model.predict(scaled, verbose=0)[0]

    # The metrics are the first columns of the scaler
    count = len(predicted)

    values = predicted * scaler.scale_[:count] + scaler.mean_[:count]

    return dict(zip(hourly.columns[:count], values))


def predict_sarimax(model_file, hourly, metric):

    # The saved model is a small file: settings + fitted parameters. They
    # are applied to the newest two weeks of hourly data (missing hours are
    # allowed, the Kalman filter skips them).
    spec = joblib.load(model_file)

    if not isinstance(spec, dict) or spec.get("kind") != "sarimax_spec":
        raise ValueError("old SARIMAX file format, the next training replaces it")

    return serve_forecast(spec, hourly[metric], steps=FORECAST_HOURS)


def predict_naive(latest, history, metric):

    # Fallback: tomorrow will be the same as the latest value
    column = NAIVE_SOURCE.get(metric, metric)

    value = latest.get(column)

    if pd.isna(value):
        recent = history[
            history[TIME_COLUMN] >= latest[TIME_COLUMN]
            - pd.Timedelta(hours=MAX_FEATURE_AGE_HOURS)
        ][column].dropna()

        value = recent.iloc[-1] if len(recent) else None

    return None if value is None else float(value)


def limit_value(metric, value):

    # Physical limits of each metric
    if metric == "wind_direction":
        return float(value % 360)

    upper = 100 if metric in ("humidity", "rain_probability") else None

    return float(np.clip(value, 0, upper))


def forecast_metric(registry, metric, latest, history, hourly):

    try:
        files = load_champion(registry, metric)

        kind = model_type(files)

        if kind == "random_forest":
            value = predict_random_forest(files["random_forest"], latest)

        elif kind == "lstm":
            value = predict_lstm(
                files["lstm"],
                files["scaler"],
                hourly
            )[metric]

        else:
            value = predict_sarimax(files["sarimax"], hourly, metric)

        return {
            "value": limit_value(metric, value),
            "model_name": files["name"],
            "model_version": int(files["version"]),
            "model_type": kind,
            "note": None,
        }

    except Exception as error:

        # One failed model must not stop the other metrics
        logger.error(f"{metric}: model forecast failed - {error}")

        value = predict_naive(latest, history, metric)

        return {
            "value": None if value is None else limit_value(metric, value),
            "model_name": "naive_baseline",
            "model_version": 0,
            "model_type": "naive_baseline",
            "note": f"fallback: {error}",
        }


# ---------------------------------------
# Step 4: Forecast Ledger
# ---------------------------------------

def save_to_ledger(forecasts, forecast_time):

    # Forecast Ledger: time, metric and forecast of every model forecast.
    # Written to the local mirror now and to the Hopsworks feature group
    # `forecast_ledger` by store.flush() (rows wait in the pending file when
    # Hopsworks is down).
    for metric, result in forecasts.items():

        if result["value"] is None:
            continue

        store.append("forecast_ledger", {
            "forecast_time": forecast_time.tz_convert("UTC"),
            "target_time": (
                forecast_time + pd.Timedelta(hours=FORECAST_HOURS)
            ).tz_convert("UTC"),
            "metric": metric,
            "forecast": result["value"],
            "unit": UNITS[metric],
            "model_name": result["model_name"],
            "model_version": result["model_version"],
        })


# ---------------------------------------
# Main Forecast Agent
# ---------------------------------------

def open_registry():

    # The Model Registry, or None when Hopsworks cannot be reached
    # (the models then come from the model cache)
    if not store.fs_enabled():
        return None, "disabled"

    try:
        return store.get_project().get_model_registry(), "ok"

    except Exception as error:

        logger.warning(f"Hopsworks not available - {error}")

        store.log_fallback(
            "forecast", "Hopsworks Model Registry", "local model cache", error
        )

        return None, f"down: {type(error).__name__}"


def run_forecast_agent(state=None):

    print("\nStarting Forecast Agent...")

    state = load_state() if state is None else state

    try:
        registry, hopsworks = open_registry()

        history, latest, age, data_source = load_latest_features()

        hourly = build_hourly(history)

        forecasts = {
            metric: forecast_metric(registry, metric, latest, history, hourly)
            for metric in ALL_METRICS
        }

        forecast_time = latest[TIME_COLUMN]

        try:
            save_to_ledger(forecasts, forecast_time)
            ledger_saved = True

        except Exception as error:
            logger.error(f"Forecast ledger save failed - {error}")
            ledger_saved = False

    except Exception as error:

        # The agents must never crash the whole system
        logger.error(f"Forecast agent failed - {error}")

        return update_state(
            state,
            forecast_status="failed",
            forecast_error=str(error)
        )

    available = {
        STATE_KEYS[metric]: round(result["value"], 2)
        for metric, result in forecasts.items()
        if result["value"] is not None
    }

    fallbacks = [
        metric for metric, result in forecasts.items()
        if result["model_type"] == "naive_baseline"
    ]

    status = "ok" if len(available) == len(ALL_METRICS) else "partial"

    print("\nForecast (24 hours ahead):")

    for metric, result in forecasts.items():

        print(
            f"{metric:<14}{result['value']}  "
            f"({result['model_name']} v{result['model_version']})"
        )

    return update_state(
        state,
        forecast=available,
        forecast_time=forecast_time.tz_convert("UTC").isoformat(),
        target_time=(
            forecast_time + pd.Timedelta(hours=FORECAST_HOURS)
        ).tz_convert("UTC").isoformat(),
        forecast_models={
            metric: {
                "model_name": result["model_name"],
                "model_version": result["model_version"],
                "model_type": result["model_type"],
                "note": result["note"],
            }
            for metric, result in forecasts.items()
        },
        fallback_metrics=fallbacks,
        features_age_hours=round(float(age), 1),
        data_source=data_source,
        hopsworks_status=hopsworks,
        ledger_saved=ledger_saved,
        forecast_status=status,
        forecast_error=None
    )


if __name__ == "__main__":

    run_forecast_agent()
    store.flush()