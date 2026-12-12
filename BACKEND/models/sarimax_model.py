import os
import joblib
import warnings
import numpy as np
import pandas as pd

from statsmodels.tsa.statespace.sarimax import SARIMAX
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)

from models.baseline_model import (
    METRICS,
    TIMEZONE,
    TRAIN_PATH,
    VALIDATION_PATH
)
from models.random_forest import load_split


# ---------------------------------------
# Configuration
# ---------------------------------------

MODEL_DIR = "models/saved_models"

PREDICTIONS_PATH = "data/processed/sarimax_validation_predictions.csv"
RESULTS_PATH = "data/processed/sarimax_results.csv"

# Forecast horizon: next 24 hours
FORECAST_HOURS = 24

# order = (p, d, q), seasonal_order = (P, D, Q, 24)
# Seasonal period 24 = daily cycle of hourly data.
# Kept small so that training stays fast on ~2 months of data.
ORDER = (1, 0, 1)
SEASONAL_ORDER = (1, 1, 0, 24)

# At least one week of hourly data is needed to learn a daily cycle
MIN_TRAIN_HOURS = 24 * 7

# When the model is used for a live forecast, its fitted parameters are
# applied to the newest hours (see serve_forecast). The window is long
# enough for the daily cycle (24 h) and its seasonal difference.
SERVE_WINDOW_HOURS = 24 * 14
SERVE_MIN_REAL_HOURS = 24 * 3


# ---------------------------------------
# Step 1: Prepare hourly time series
# ---------------------------------------

def prepare_series(train_df, validation_df, metric):

    # Train and validation rows are already in time order.
    # The test set is not used here.
    data = pd.concat([train_df, validation_df])

    data = data.drop_duplicates(
        subset=["timestamp"],
        keep="last"
    ).set_index("timestamp")

    # Same local time without timezone (statsmodels needs a
    # simple hourly index)
    data.index = data.index.tz_localize(None)

    # Regular hourly series. Missing hours stay NaN, they are
    # not filled here.
    series = data[metric].resample("1h").mean().asfreq("1h")

    train_end = train_df["timestamp"].max().tz_localize(None).floor("1h")

    train_series = series[:train_end]
    validation_series = series[train_end + pd.Timedelta(hours=1):]

    return train_series, validation_series, series


# ---------------------------------------
# Step 2: Train SARIMAX
# ---------------------------------------

def train_sarimax(train_series):

    model = SARIMAX(
        train_series,
        order=ORDER,
        seasonal_order=SEASONAL_ORDER,
        # Avoids failures when the series is short or noisy
        enforce_stationarity=False,
        enforce_invertibility=False
    )

    with warnings.catch_warnings():

        warnings.simplefilter("ignore")

        return model.fit(disp=False, maxiter=50)


# ---------------------------------------
# Step 3: 24-hour-ahead forecasts
# ---------------------------------------

def forecast_validation(fitted, validation_series, metric):

    # Exactly 24 hours ahead, like the other models and like the live
    # forecast: for every hour t of the validation period the model sees the
    # data up to t (parameters are not refitted) and forecasts t + 24 h.
    # The result is indexed by the hour that is forecasted.
    results = fitted

    forecasts = {}

    values = validation_series

    for position in range(len(values) - FORECAST_HOURS):

        results = results.extend(values.iloc[position:position + 1])

        target_time = values.index[position + FORECAST_HOURS]

        forecasts[target_time] = float(
            results.get_forecast(steps=FORECAST_HOURS).predicted_mean.iloc[-1]
        )

    forecast = pd.Series(forecasts, dtype="float64")

    # Physical limits of each metric
    upper = 100 if metric == "humidity" else None

    return forecast.clip(lower=0, upper=upper)


# ---------------------------------------
# Step 4: Evaluate against the naive baseline
# ---------------------------------------

def evaluate_forecast(metric, actual, predicted, naive):

    data = pd.DataFrame({
        "actual": actual,
        "predicted": predicted,
        "naive": naive
    }).dropna()

    if len(data) < 2:
        print(f"{metric}: not enough validation data")
        return None

    mae = mean_absolute_error(data["actual"], data["predicted"])

    naive_mae = mean_absolute_error(data["actual"], data["naive"])

    return {
        "dataset": "validation",
        "metric": metric,
        "rows": len(data),
        "MAE": mae,
        "RMSE": np.sqrt(
            mean_squared_error(data["actual"], data["predicted"])
        ),
        "R2": r2_score(data["actual"], data["predicted"]),
        "naive_MAE": naive_mae,
        # Positive value means SARIMAX beats the baseline
        "MAE_improvement_%": (
            (naive_mae - mae) / naive_mae * 100
            if naive_mae > 0 else np.nan
        ),
    }


# ---------------------------------------
# Step 5: Train and forecast every metric
# ---------------------------------------

def run_metric(metric, train_df, validation_df):

    train_series, validation_series, series = prepare_series(
        train_df,
        validation_df,
        metric
    )

    available = train_series.notna().sum()

    if available < MIN_TRAIN_HOURS:
        print(f"{metric}: not enough training data ({available} hours)")
        return None

    if train_series.dropna().nunique() < 2:
        print(f"{metric}: no variation in training data, skipped")
        return None

    fitted = train_sarimax(train_series)

    forecast = forecast_validation(fitted, validation_series, metric)

    if forecast.empty:
        print(f"{metric}: validation period shorter than 24 hours, skipped")
        return None

    # Baseline: the value of the same hour on the previous day
    naive = series.shift(FORECAST_HOURS).reindex(validation_series.index)

    result = evaluate_forecast(
        metric,
        validation_series,
        forecast,
        naive
    )

    predictions = pd.DataFrame({
        f"actual_{metric}": validation_series,
        f"pred_{metric}": forecast
    })

    print(f"Trained model: {metric} ({available} hours)")

    return fitted, predictions, result


# ---------------------------------------
# Step 6: Save models, predictions and results
# ---------------------------------------

def model_spec(fitted):

    # The fitted results object holds the filtered state of every training
    # hour (about 500 MB). Only the settings and the fitted parameters are
    # needed to forecast: they are applied to the newest data.
    return {
        "kind": "sarimax_spec",
        "order": ORDER,
        "seasonal_order": SEASONAL_ORDER,
        "params": np.asarray(fitted.params, dtype=float),
        "train_end": str(fitted.model.data.row_labels[-1]),
    }


def serve_forecast(spec, series, steps=FORECAST_HOURS):

    # Forecast "steps" hours after the last hour of series, using the saved
    # parameters. series: hourly Series (NaN = missing hour).
    series = series.iloc[-SERVE_WINDOW_HOURS:].asfreq("1h")

    if series.notna().sum() < SERVE_MIN_REAL_HOURS:
        raise ValueError(
            f"SARIMAX needs {SERVE_MIN_REAL_HOURS} real hours in the last "
            f"{SERVE_WINDOW_HOURS} hours, found {int(series.notna().sum())}"
        )

    if series.iloc[-24:].isna().all():
        raise ValueError("SARIMAX needs data from the last 24 hours")

    model = SARIMAX(
        series,
        order=spec["order"],
        seasonal_order=spec["seasonal_order"],
        enforce_stationarity=False,
        enforce_invertibility=False
    )

    with warnings.catch_warnings():

        warnings.simplefilter("ignore")

        results = model.smooth(spec["params"])

        return float(results.get_forecast(steps=steps).predicted_mean.iloc[-1])


def save_outputs(models, predictions, results):

    os.makedirs(MODEL_DIR, exist_ok=True)

    os.makedirs("data/processed", exist_ok=True)

    for metric, fitted in models.items():

        joblib.dump(
            model_spec(fitted),
            f"{MODEL_DIR}/sarimax_{metric}.pkl",
            compress=3
        )

    # timestamp = the hour that is being forecasted
    predictions.index = predictions.index.tz_localize(TIMEZONE)

    predictions.to_csv(
        PREDICTIONS_PATH,
        index_label="timestamp"
    )

    results.to_csv(RESULTS_PATH, index=False)

    print(f"\nModels saved: {MODEL_DIR}")
    print(f"Saved: {PREDICTIONS_PATH}")
    print(f"Saved: {RESULTS_PATH}")


# ---------------------------------------
# Main SARIMAX pipeline
# ---------------------------------------

def run_sarimax():

    print("\nStarting SARIMAX Models...")

    train_df = load_split(TRAIN_PATH)
    validation_df = load_split(VALIDATION_PATH)

    models = {}
    predictions = []
    results = []

    # Temperature and AQI first, then the other metrics
    ordered_metrics = ["temperature", "AQI"] + [
        metric for metric in METRICS
        if metric not in ("temperature", "AQI")
    ]

    print("\nTraining Models:")

    for metric in ordered_metrics:

        try:
            output = run_metric(metric, train_df, validation_df)

        except Exception as e:
            print(f"{metric}: SARIMAX failed - {e}")
            continue

        if output is None:
            continue

        fitted, metric_predictions, result = output

        models[metric] = fitted
        predictions.append(metric_predictions)

        if result is not None:
            results.append(result)

    if not models:
        print("\nNo SARIMAX model could be trained.")
        return None

    predictions = pd.concat(predictions, axis=1)

    results = pd.DataFrame(results)

    print("\nSARIMAX Validation Results:")
    print(results.round(3).to_string(index=False))

    save_outputs(models, predictions, results)

    print("\nSARIMAX Models Completed!")

    return models


if __name__ == "__main__":

    run_sarimax()