"""
Local model cache = the fallback for the Hopsworks Model Registry.

The registry stays the primary place of the models. Every model that is
registered or downloaded is also copied to the cache folder, together with
its validation scores (manifest.json):

  * the Forecast Agent loads the champion from the registry; when the
    registry cannot be reached (or the download fails) it loads the cached
    copy, and only when that is missing too it uses the naive forecast;
  * the training run applies the champion rule against the manifest when
    the registry is down, so a model is still replaced only when it is
    better.

On GitHub Actions the folder is persisted with actions/cache.
"""

import os
import json
import shutil
import pandas as pd

CACHE_DIR = os.getenv("MODEL_CACHE_DIR", "models/cache")

MANIFEST_PATH = os.path.join(CACHE_DIR, "manifest.json")

SCALER_NAME = "lstm_scaler.joblib"


def read_manifest():

    if not os.path.exists(MANIFEST_PATH):
        return {}

    try:
        with open(MANIFEST_PATH, encoding="utf-8") as file:
            return json.load(file)

    except Exception as error:
        print(f"WARNING: model cache manifest not readable - {error}")
        return {}


def write_manifest(manifest):

    os.makedirs(CACHE_DIR, exist_ok=True)

    with open(MANIFEST_PATH, "w", encoding="utf-8") as file:
        json.dump(manifest, file, indent=2)


def cache_model(metric, model_name, model_type, version, scores,
                model_file, scaler_file=None, source="registry"):

    # Copy a model file (and the LSTM scaler) into the cache
    folder = os.path.join(CACHE_DIR, metric)

    shutil.rmtree(folder, ignore_errors=True)

    os.makedirs(folder, exist_ok=True)

    target = os.path.join(folder, os.path.basename(model_file))

    shutil.copy2(model_file, target)

    scaler_target = None

    if scaler_file and os.path.exists(scaler_file):

        scaler_target = os.path.join(folder, SCALER_NAME)

        shutil.copy2(scaler_file, scaler_target)

    manifest = read_manifest()

    manifest[metric] = {
        "model_name": model_name,
        "model_type": model_type,
        "version": int(version) if version is not None else 0,
        "MAE": float(scores.get("MAE")) if scores.get("MAE") is not None else None,
        "RMSE": scores.get("RMSE"),
        "R2": scores.get("R2"),
        "format_version": scores.get("format_version", 1),
        "file": target,
        "scaler": scaler_target,
        "source": source,
        "saved_at": pd.Timestamp.now(tz="UTC").isoformat(),
    }

    write_manifest(manifest)

    return manifest[metric]


def cached_entry(metric):

    entry = read_manifest().get(metric)

    if not entry or not os.path.exists(entry.get("file") or ""):
        return None

    return entry


def cached_files(metric):

    # Same shape as the files that the Forecast Agent finds in a download
    entry = cached_entry(metric)

    if entry is None:
        return None

    kind = entry["model_type"]

    return {
        "name": entry["model_name"],
        "version": entry["version"],
        "random_forest": entry["file"] if kind == "random_forest" else None,
        "sarimax": entry["file"] if kind == "sarimax" else None,
        "lstm": entry["file"] if kind == "lstm" else None,
        "scaler": entry.get("scaler"),
        "source": "model cache",
    }


class CachedChampion:

    # Looks like a registry model for should_replace(): it has the
    # validation scores and a version
    def __init__(self, entry):

        self.version = entry["version"]
        self.training_metrics = {
            "MAE": entry.get("MAE"),
            "RMSE": entry.get("RMSE"),
            "R2": entry.get("R2"),
            "format_version": entry.get("format_version", 1),
        }


def cached_champion(metric):

    entry = cached_entry(metric)

    return None if entry is None else CachedChampion(entry)


def find_files(folder):

    # The files of a model downloaded from the registry
    files = [
        os.path.join(root, name)
        for root, _, names in os.walk(folder)
        for name in names
    ]

    def find(condition):
        return next((path for path in files if condition(path)), None)

    return {
        "random_forest": find(
            lambda p: p.endswith(".joblib") and "scaler" not in p
        ),
        "sarimax": find(lambda p: p.endswith(".pkl")),
        "lstm": find(lambda p: p.endswith(".keras")),
        "scaler": find(lambda p: p.endswith(SCALER_NAME)),
    }
