# """
# Artifacts of a training run for the dashboard: EDA summaries, SHAP and
# LIME explanations and the reference data of the Drift Agent.

# They are small files in the artifacts/ folder of the repository. The
# training workflow commits them, so the deployed dashboard can show them
# without access to the training machine.
# """

# import os
# import json
# import shutil
# import numpy as np
# import pandas as pd

# from models.baseline_model import METRICS, TIMEZONE, TRAIN_PATH, VALIDATION_PATH
# from models.extra_models import EXTRA_METRICS
# from models.random_forest import load_split
# from models.baseline_model import get_feature_and_target_columns

# ARTIFACT_DIR = os.getenv("ARTIFACT_DIR", "../artifacts")

# PROCESSED = "data/processed"

# # Columns of the EDA (observed values) and of the drift reference
# EDA_COLUMNS = [
#     "temperature", "humidity", "precipitation", "uv_index",
#     "AQI", "wind_speed", "wind_direction", "PM2.5", "PM10",
# ]

# DRIFT_COLUMNS = ["temperature", "humidity", "precipitation", "uv_index",
#                  "AQI", "wind_speed", "PM2.5", "PM10"]

# # At most this many training values per column are kept as reference
# REFERENCE_SAMPLE = 1500

# LIME_ROWS = 8


# def artifact_path(*parts):

#     path = os.path.join(ARTIFACT_DIR, *parts)

#     os.makedirs(os.path.dirname(path), exist_ok=True)

#     return path


# # ---------------------------------------
# # EDA
# # ---------------------------------------

# def write_eda(training_frame):

#     # Summary of every metric: statistics, distribution (histogram),
#     # daily pattern, daily means and correlation. All of it is small.
#     df = training_frame.copy()

#     df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True).dt.tz_convert(
#         TIMEZONE
#     )

#     columns = [col for col in EDA_COLUMNS if col in df.columns]

#     stats, histograms, hourly, daily = {}, {}, {}, {}

#     for col in columns:

#         values = df[col].dropna()

#         if values.empty:
#             continue

#         counts, edges = np.histogram(values, bins=30)

#         stats[col] = {
#             "count": int(values.count()),
#             "missing_percent": round(float(df[col].isna().mean() * 100), 2),
#             "mean": float(values.mean()),
#             "std": float(values.std()),
#             "min": float(values.min()),
#             "p25": float(values.quantile(0.25)),
#             "median": float(values.median()),
#             "p75": float(values.quantile(0.75)),
#             "max": float(values.max()),
#             "skew": float(values.skew()),
#         }

#         histograms[col] = {
#             "edges": [round(float(x), 4) for x in edges],
#             "counts": [int(x) for x in counts],
#         }

#         hourly[col] = [
#             None if pd.isna(x) else round(float(x), 3)
#             for x in df.groupby(df["timestamp"].dt.hour)[col].mean().reindex(
#                 range(24)
#             )
#         ]

#         series = df.set_index("timestamp")[col].resample("1D").mean().dropna()

#         daily[col] = {
#             "dates": [d.strftime("%Y-%m-%d") for d in series.index],
#             "values": [round(float(x), 3) for x in series.to_numpy()],
#         }

#     correlation = df[columns].corr().round(3)

#     eda = {
#         "created_at": pd.Timestamp.now(tz="UTC").isoformat(),
#         "rows": int(len(df)),
#         "period": [
#             df["timestamp"].min().isoformat(),
#             df["timestamp"].max().isoformat(),
#         ],
#         "stats": stats,
#         "histograms": histograms,
#         "hourly_profile": hourly,
#         "daily_mean": daily,
#         "correlation": {
#             "columns": list(correlation.columns),
#             "values": correlation.where(correlation.notna(), None).values.tolist(),
#         },
#     }

#     with open(artifact_path("eda.json"), "w", encoding="utf-8") as file:
#         json.dump(eda, file)

#     print(f"EDA summary saved: {artifact_path('eda.json')}")


# # ---------------------------------------
# # Reference data of the Drift Agent
# # ---------------------------------------

# def write_drift_reference():

#     # The values of the training period. The Drift Agent compares the live
#     # features with them (PSI and KS test).
#     train = load_split(TRAIN_PATH)

#     columns = [col for col in DRIFT_COLUMNS if col in train.columns]

#     reference = {}

#     for col in columns:

#         values = train[col].dropna().to_numpy()

#         if len(values) > REFERENCE_SAMPLE:

#             # Evenly spread over the period, not random
#             values = values[
#                 np.linspace(0, len(values) - 1, REFERENCE_SAMPLE).astype(int)
#             ]

#         reference[col] = [round(float(x), 4) for x in values]

#     with open(artifact_path("drift_reference.json"), "w", encoding="utf-8") as file:
#         json.dump({
#             "created_at": pd.Timestamp.now(tz="UTC").isoformat(),
#             "train_start": train["timestamp"].min().isoformat(),
#             "train_end": train["timestamp"].max().isoformat(),
#             "values": reference,
#         }, file)

#     print(f"Drift reference saved: {artifact_path('drift_reference.json')}")


# # ---------------------------------------
# # LIME (explains the newest validation forecast of each metric)
# # ---------------------------------------

# def write_lime():

#     import joblib
#     from lime.lime_tabular import LimeTabularExplainer

#     train = load_split(TRAIN_PATH)
#     validation = load_split(VALIDATION_PATH)

#     feature_columns, _ = get_feature_and_target_columns(train)

#     rows = []

#     for metric in METRICS + EXTRA_METRICS:

#         path = f"models/saved_models/rf_{metric}.joblib"

#         if not os.path.exists(path):
#             continue

#         model = joblib.load(path)

#         try:
#             # LIME needs numbers without gaps
#             fill = train[feature_columns].median()

#             background = train[feature_columns].fillna(fill)

#             instance = validation[feature_columns].fillna(fill).iloc[-1]

#             explainer = LimeTabularExplainer(
#                 background.to_numpy(),
#                 feature_names=feature_columns,
#                 mode="regression",
#                 random_state=42
#             )

#             def predict(values, model=model):

#                 return np.asarray(model.predict(
#                     pd.DataFrame(values, columns=feature_columns)
#                 ), dtype=float).reshape(-1)

#             explanation = explainer.explain_instance(
#                 instance.to_numpy(),
#                 predict,
#                 num_features=LIME_ROWS
#             )

#             for rule, weight in explanation.as_list():
#                 rows.append({
#                     "metric": metric,
#                     "rule": rule,
#                     "weight": float(weight),
#                     "forecast_for_row": float(predict(
#                         instance.to_numpy().reshape(1, -1)
#                     )[0]),
#                 })

#         except Exception as error:
#             print(f"{metric}: LIME failed - {error}")

#     if rows:
#         pd.DataFrame(rows).to_csv(artifact_path("lime_explanations.csv"), index=False)
#         print(f"LIME saved: {artifact_path('lime_explanations.csv')}")


# # ---------------------------------------
# # Copy results to artifacts/
# # ---------------------------------------

# def copy_results(with_plots=False):

#     for name in [
#         "model_comparison.csv",
#         "best_models.csv",
#         "shap_feature_importance.csv",
#         "model_comparison_report.md",
#         "baseline_results.csv",
#     ]:

#         source = os.path.join(PROCESSED, name)

#         if os.path.exists(source):
#             shutil.copy2(source, artifact_path(name))

#     if with_plots:

#         folder = os.path.join(PROCESSED, "shap_plots")

#         if os.path.isdir(folder):

#             for name in os.listdir(folder):
#                 shutil.copy2(
#                     os.path.join(folder, name),
#                     artifact_path("shap_plots", name)
#                 )









"""
Artifacts of a training run for the dashboard: EDA summaries, SHAP and
LIME explanations and the reference data of the Drift Agent.

They are small files in the artifacts/ folder of the repository. The
training workflow commits them, so the deployed dashboard can show them
without access to the training machine.
"""

import os
import json
import shutil
import numpy as np
import pandas as pd

from models.baseline_model import METRICS, TIMEZONE, TRAIN_PATH, VALIDATION_PATH
from models.extra_models import EXTRA_METRICS
from models.random_forest import load_split
from models.baseline_model import get_feature_and_target_columns

ARTIFACT_DIR = os.getenv("ARTIFACT_DIR", "../artifacts")

PROCESSED = "data/processed"

# Columns of the EDA (observed values) and of the drift reference
EDA_COLUMNS = [
    "temperature", "humidity", "precipitation", "uv_index",
    "AQI", "wind_speed", "wind_direction", "PM2.5", "PM10",
]

DRIFT_COLUMNS = ["temperature", "humidity", "precipitation", "uv_index",
                 "AQI", "wind_speed", "PM2.5", "PM10"]

# At most this many training values per column are kept as reference
REFERENCE_SAMPLE = 1500

# The drift reference is the NEWEST weeks of the data (train + validation),
# not the whole oldest 70 %. With the oldest part the live data of a new
# season always looks drifted (summer vs winter) and the Drift Agent would
# start a training run every day.
REFERENCE_DAYS = 28
MIN_REFERENCE_ROWS = 24 * 7

LIME_ROWS = 8


def artifact_path(*parts):

    path = os.path.join(ARTIFACT_DIR, *parts)

    os.makedirs(os.path.dirname(path), exist_ok=True)

    return path


# ---------------------------------------
# EDA
# ---------------------------------------

def write_eda(training_frame):

    # Summary of every metric: statistics, distribution (histogram),
    # daily pattern, daily means and correlation. All of it is small.
    df = training_frame.copy()

    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True).dt.tz_convert(
        TIMEZONE
    )

    columns = [col for col in EDA_COLUMNS if col in df.columns]

    stats, histograms, hourly, daily = {}, {}, {}, {}

    for col in columns:

        values = df[col].dropna()

        if values.empty:
            continue

        counts, edges = np.histogram(values, bins=30)

        stats[col] = {
            "count": int(values.count()),
            "missing_percent": round(float(df[col].isna().mean() * 100), 2),
            "mean": float(values.mean()),
            "std": float(values.std()),
            "min": float(values.min()),
            "p25": float(values.quantile(0.25)),
            "median": float(values.median()),
            "p75": float(values.quantile(0.75)),
            "max": float(values.max()),
            "skew": float(values.skew()),
        }

        histograms[col] = {
            "edges": [round(float(x), 4) for x in edges],
            "counts": [int(x) for x in counts],
        }

        hourly[col] = [
            None if pd.isna(x) else round(float(x), 3)
            for x in df.groupby(df["timestamp"].dt.hour)[col].mean().reindex(
                range(24)
            )
        ]

        series = df.set_index("timestamp")[col].resample("1D").mean().dropna()

        daily[col] = {
            "dates": [d.strftime("%Y-%m-%d") for d in series.index],
            "values": [round(float(x), 3) for x in series.to_numpy()],
        }

    correlation = df[columns].corr().round(3)

    eda = {
        "created_at": pd.Timestamp.now(tz="UTC").isoformat(),
        "rows": int(len(df)),
        "period": [
            df["timestamp"].min().isoformat(),
            df["timestamp"].max().isoformat(),
        ],
        "stats": stats,
        "histograms": histograms,
        "hourly_profile": hourly,
        "daily_mean": daily,
        "correlation": {
            "columns": list(correlation.columns),
            "values": correlation.where(correlation.notna(), None).values.tolist(),
        },
    }

    with open(artifact_path("eda.json"), "w", encoding="utf-8") as file:
        json.dump(eda, file)

    print(f"EDA summary saved: {artifact_path('eda.json')}")


# ---------------------------------------
# Reference data of the Drift Agent
# ---------------------------------------

def write_drift_reference():

    # The values of the newest weeks that the models were trained and
    # validated on. The Drift Agent compares the live features with them
    # (PSI and KS test).
    train = pd.concat(
        [load_split(TRAIN_PATH), load_split(VALIDATION_PATH)],
        ignore_index=True
    ).sort_values("timestamp")

    newest = train[
        train["timestamp"] >= train["timestamp"].max() - pd.Timedelta(days=REFERENCE_DAYS)
    ]

    if len(newest) >= MIN_REFERENCE_ROWS:
        train = newest

    columns = [col for col in DRIFT_COLUMNS if col in train.columns]

    reference = {}

    for col in columns:

        values = train[col].dropna().to_numpy()

        if len(values) > REFERENCE_SAMPLE:

            # Evenly spread over the period, not random
            values = values[
                np.linspace(0, len(values) - 1, REFERENCE_SAMPLE).astype(int)
            ]

        reference[col] = [round(float(x), 4) for x in values]

    with open(artifact_path("drift_reference.json"), "w", encoding="utf-8") as file:
        json.dump({
            "created_at": pd.Timestamp.now(tz="UTC").isoformat(),
            "train_start": train["timestamp"].min().isoformat(),
            "train_end": train["timestamp"].max().isoformat(),
            "values": reference,
        }, file)

    print(f"Drift reference saved: {artifact_path('drift_reference.json')}")


# ---------------------------------------
# LIME (explains the newest validation forecast of each metric)
# ---------------------------------------

def write_lime():

    import joblib
    from lime.lime_tabular import LimeTabularExplainer

    train = load_split(TRAIN_PATH)
    validation = load_split(VALIDATION_PATH)

    feature_columns, _ = get_feature_and_target_columns(train)

    rows = []

    for metric in METRICS + EXTRA_METRICS:

        path = f"models/saved_models/rf_{metric}.joblib"

        if not os.path.exists(path):
            continue

        model = joblib.load(path)

        try:
            # LIME needs numbers without gaps
            fill = train[feature_columns].median()

            background = train[feature_columns].fillna(fill)

            instance = validation[feature_columns].fillna(fill).iloc[-1]

            explainer = LimeTabularExplainer(
                background.to_numpy(),
                feature_names=feature_columns,
                mode="regression",
                random_state=42
            )

            def predict(values, model=model):

                return np.asarray(model.predict(
                    pd.DataFrame(values, columns=feature_columns)
                ), dtype=float).reshape(-1)

            explanation = explainer.explain_instance(
                instance.to_numpy(),
                predict,
                num_features=LIME_ROWS
            )

            for rule, weight in explanation.as_list():
                rows.append({
                    "metric": metric,
                    "rule": rule,
                    "weight": float(weight),
                    "forecast_for_row": float(predict(
                        instance.to_numpy().reshape(1, -1)
                    )[0]),
                })

        except Exception as error:
            print(f"{metric}: LIME failed - {error}")

    if rows:
        pd.DataFrame(rows).to_csv(artifact_path("lime_explanations.csv"), index=False)
        print(f"LIME saved: {artifact_path('lime_explanations.csv')}")


# ---------------------------------------
# Copy results to artifacts/
# ---------------------------------------

def copy_results(with_plots=False):

    for name in [
        "model_comparison.csv",
        "best_models.csv",
        "shap_feature_importance.csv",
        "model_comparison_report.md",
        "baseline_results.csv",
    ]:

        source = os.path.join(PROCESSED, name)

        if os.path.exists(source):
            shutil.copy2(source, artifact_path(name))

    if with_plots:

        folder = os.path.join(PROCESSED, "shap_plots")

        if os.path.isdir(folder):

            for name in os.listdir(folder):
                shutil.copy2(
                    os.path.join(folder, name),
                    artifact_path("shap_plots", name)
                )