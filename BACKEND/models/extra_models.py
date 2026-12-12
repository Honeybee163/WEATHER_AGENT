"""
The two extra metrics of the project description:

  rain_probability - probability (%) that it rains 24 hours from now
  wind_direction   - wind direction (degrees) 24 hours from now

They do not fit the other models: rain probability is a classification
(rain / no rain) and a direction is an angle. Both use a Random Forest and
are compared with the naive baseline (the value of now), like the metrics
in models/baseline_model.py.
"""

import os
import joblib
import numpy as np
import pandas as pd

from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score

from models.baseline_model import (
    TRAIN_PATH,
    VALIDATION_PATH,
    get_feature_and_target_columns
)
from models.random_forest import load_split


# ---------------------------------------
# Configuration
# ---------------------------------------

RAIN_PROBABILITY = "rain_probability"
WIND_DIRECTION = "wind_direction"

EXTRA_METRICS = [RAIN_PROBABILITY, WIND_DIRECTION]

MODEL_DIR = "models/saved_models"

RESULTS_PATH = "data/processed/extra_results.csv"
COMPARISON_PATH = "data/processed/extra_comparison.csv"

# The Random Forest predictions are added to the file of models/random_forest.py
RF_PREDICTIONS_PATH = "data/processed/rf_validation_predictions.csv"

MIN_TRAIN_ROWS = 50


# ---------------------------------------
# Models (they return the metric itself, in its own unit)
# ---------------------------------------

class RainProbabilityModel:

    # predict() returns the probability of rain in percent (0-100)

    def __init__(self):

        self.pipeline = make_pipeline(
            SimpleImputer(strategy="median"),
            RandomForestClassifier(
                n_estimators=200,
                min_samples_leaf=5,
                random_state=42,
                n_jobs=-1
            )
        )

        self.base_rate = 0.0
        self.single_class = False
        self.feature_names_in_ = None

    def fit(self, X, target_percent):

        y = (np.asarray(target_percent) >= 50).astype(int)

        self.feature_names_in_ = np.array(X.columns)

        self.base_rate = float(y.mean())

        # No rain at all (or only rain) in the training data: a classifier
        # cannot learn, the rate of the training data is used
        self.single_class = len(np.unique(y)) < 2

        if not self.single_class:
            self.pipeline.fit(X, y)

        return self

    def predict(self, X):

        if self.single_class:
            return np.full(len(X), self.base_rate * 100)

        return self.pipeline.predict_proba(X)[:, 1] * 100


class WindDirectionModel:

    # predict() returns the direction in degrees (0-360)

    def __init__(self):

        self.pipeline = make_pipeline(
            SimpleImputer(strategy="median"),
            RandomForestRegressor(
                n_estimators=200,
                min_samples_leaf=3,
                random_state=42,
                n_jobs=-1
            )
        )

        self.feature_names_in_ = None

    def fit(self, X, sin_cos):

        self.feature_names_in_ = np.array(X.columns)

        self.pipeline.fit(X, sin_cos)

        return self

    def predict(self, X):

        sin_cos = self.pipeline.predict(X)

        return np.rad2deg(np.arctan2(sin_cos[:, 0], sin_cos[:, 1])) % 360


# ---------------------------------------
# Errors
# ---------------------------------------

def angle_difference(predicted, actual):

    # Shortest way between two directions, -180 to 180 degrees
    return (np.asarray(predicted) - np.asarray(actual) + 180) % 360 - 180


def circular_mean(angles):

    radians = np.deg2rad(np.asarray(angles))

    return np.rad2deg(
        np.arctan2(np.sin(radians).mean(), np.cos(radians).mean())
    ) % 360


def error_scores(actual, predicted, circular=False):

    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)

    if circular:
        error = angle_difference(predicted, actual)
        spread = angle_difference(actual, circular_mean(actual))
    else:
        error = predicted - actual
        spread = actual - actual.mean()

    total = float(np.sum(spread ** 2))

    return {
        "MAE": float(np.mean(np.abs(error))),
        "RMSE": float(np.sqrt(np.mean(error ** 2))),
        "R2": float(1 - np.sum(error ** 2) / total) if total > 0 else np.nan,
    }


# ---------------------------------------
# Training and evaluation
# ---------------------------------------

def train_rain_probability(train_df, validation_df, feature_columns):

    target = "target_rain_probability"

    rows = train_df.dropna(subset=[target])

    if len(rows) < MIN_TRAIN_ROWS:
        print(f"{RAIN_PROBABILITY}: not enough training data")
        return None

    model = RainProbabilityModel().fit(rows[feature_columns], rows[target])

    valid = validation_df.dropna(subset=[target, "rain_flag"])

    if len(valid) < 2:
        print(f"{RAIN_PROBABILITY}: not enough validation data")
        return None

    predicted = model.predict(valid[feature_columns])

    actual = valid[target].to_numpy()

    naive = valid["rain_flag"].to_numpy()

    result = {
        "metric": RAIN_PROBABILITY,
        "model": "random_forest",
        "rows": len(valid),
        **error_scores(actual, predicted),
        "naive_MAE": error_scores(actual, naive)["MAE"],
    }

    # Area under the ROC curve: how well the probabilities separate
    # rain from no rain (0.5 = no skill, 1 = perfect)
    if len(np.unique(actual >= 50)) == 2:
        result["ROC_AUC"] = float(roc_auc_score(actual >= 50, predicted))

    naive_scores = {
        "metric": RAIN_PROBABILITY,
        "model": "naive_baseline",
        "rows": len(valid),
        **error_scores(actual, naive),
    }

    predictions = pd.DataFrame({
        "timestamp": valid["timestamp"].to_numpy(),
        f"target_{RAIN_PROBABILITY}": actual,
        f"pred_{RAIN_PROBABILITY}": predicted,
    })

    return model, result, naive_scores, predictions


def train_wind_direction(train_df, validation_df, feature_columns):

    targets = ["target_wind_dir_sin", "target_wind_dir_cos"]

    rows = train_df.dropna(subset=targets)

    if len(rows) < MIN_TRAIN_ROWS:
        print(f"{WIND_DIRECTION}: not enough training data")
        return None

    model = WindDirectionModel().fit(rows[feature_columns], rows[targets])

    valid = validation_df.dropna(subset=targets + ["wind_direction"])

    if len(valid) < 2:
        print(f"{WIND_DIRECTION}: not enough validation data")
        return None

    predicted = model.predict(valid[feature_columns])

    actual = np.rad2deg(
        np.arctan2(valid[targets[0]], valid[targets[1]])
    ).to_numpy() % 360

    naive = valid["wind_direction"].to_numpy()

    result = {
        "metric": WIND_DIRECTION,
        "model": "random_forest",
        "rows": len(valid),
        **error_scores(actual, predicted, circular=True),
        "naive_MAE": error_scores(actual, naive, circular=True)["MAE"],
    }

    naive_scores = {
        "metric": WIND_DIRECTION,
        "model": "naive_baseline",
        "rows": len(valid),
        **error_scores(actual, naive, circular=True),
    }

    predictions = pd.DataFrame({
        "timestamp": valid["timestamp"].to_numpy(),
        f"target_{WIND_DIRECTION}": actual,
        f"pred_{WIND_DIRECTION}": predicted,
    })

    return model, result, naive_scores, predictions


# ---------------------------------------
# Main
# ---------------------------------------

def run_extra_models():

    print("\nStarting Extra Models (rain probability, wind direction)...")

    train_df = load_split(TRAIN_PATH)
    validation_df = load_split(VALIDATION_PATH)

    feature_columns, _ = get_feature_and_target_columns(train_df)

    os.makedirs(MODEL_DIR, exist_ok=True)
    os.makedirs("data/processed", exist_ok=True)

    results, comparison, predictions = [], [], []

    for metric, trainer in [
        (RAIN_PROBABILITY, train_rain_probability),
        (WIND_DIRECTION, train_wind_direction),
    ]:

        output = trainer(train_df, validation_df, feature_columns)

        if output is None:
            continue

        model, result, naive_scores, metric_predictions = output

        joblib.dump(model, f"{MODEL_DIR}/rf_{metric}.joblib", compress=3)

        results.append(result)

        # A probability is judged with RMSE (the Brier score): MAE would
        # favour a hard 0 or 100 guess, because rain is rare. The column
        # keeps the name MAE_vs_naive_% for the comparison table.
        judge = "RMSE" if metric == RAIN_PROBABILITY else "MAE"

        naive_error = naive_scores[judge]

        for scores in (result, naive_scores):

            comparison.append({
                "metric": metric,
                "model": scores["model"],
                "rows": scores["rows"],
                "MAE": scores["MAE"],
                "RMSE": scores["RMSE"],
                "R2": scores["R2"],
                "MAE_vs_naive_%": (
                    (naive_error - scores[judge]) / naive_error * 100
                    if naive_error > 0 else np.nan
                ),
            })

        predictions.append(metric_predictions.set_index("timestamp"))

        print(
            f"{metric}: MAE {result['MAE']:.2f} "
            f"(naive {result['naive_MAE']:.2f})"
        )

    if not results:
        print("\nNo extra model could be trained.")
        return None

    pd.DataFrame(results).to_csv(RESULTS_PATH, index=False)
    pd.DataFrame(comparison).to_csv(COMPARISON_PATH, index=False)

    add_to_rf_predictions(pd.concat(predictions, axis=1).reset_index())

    print("\nExtra Models Completed!")

    return results


def add_to_rf_predictions(extra):

    # Same file and time column as the Random Forest predictions
    # (timestamp = hour when the forecast is made)
    if not os.path.exists(RF_PREDICTIONS_PATH):
        return

    rf = pd.read_csv(RF_PREDICTIONS_PATH)

    rf = rf.drop(
        columns=[col for col in extra.columns if col != "timestamp"],
        errors="ignore"
    )

    key = "timestamp"

    rf[key] = pd.to_datetime(rf[key], utc=True)
    extra[key] = pd.to_datetime(extra[key], utc=True)

    rf.merge(extra, on=key, how="left").to_csv(
        RF_PREDICTIONS_PATH,
        index=False
    )


def load_comparison():

    # Rows for models/model_comparison.py (empty when not trained)
    if not os.path.exists(COMPARISON_PATH):
        return pd.DataFrame()

    return pd.read_csv(COMPARISON_PATH)


if __name__ == "__main__":

    # Imported by name: a model pickled from __main__ could not be loaded
    # by the Forecast Agent later
    from models.extra_models import run_extra_models as run

    run()
