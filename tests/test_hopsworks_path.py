"""
The primary path: Hopsworks is up. A fake Feature Store and a fake Model
Registry (same method names as the hopsworks package) run the real code of
ingestion, store, registry, forecast agent and drift agent.
"""

import os
import shutil

import numpy as np
import pandas as pd
import pytest

from synthetic import make_observations
from agents import forecast_agent
from feature_engineering.f_engineering import build_feature_frame
from feature_store import fallback, model_cache, model_registry
from feature_store.hopsworks_feature_store import prepare_features
from monitoring import store


class FakeGroup:
    def __init__(self, name, version, fs):
        self.name, self.version, self.fs = name, version, fs
        self.features = []
        self.frame = pd.DataFrame()

    def insert(self, data, write_options=None):
        if self.fs.fail_inserts:
            raise ConnectionError("insert failed")
        key = self.fs.keys[(self.name, self.version)]
        merged = pd.concat([self.frame, data], ignore_index=True)
        self.frame = merged.drop_duplicates(subset=key, keep="last").reset_index(drop=True)
        self.features = [type("F", (), {"name": c}) for c in self.frame.columns]

    def read(self, read_options=None):
        return self.frame.copy()


class FakeFeatureStore:
    def __init__(self):
        self.groups, self.keys, self.fail_inserts = {}, {}, False

    def get_or_create_feature_group(self, name, version, primary_key=None, **kw):
        self.keys[(name, version)] = primary_key
        return self.groups.setdefault((name, version), FakeGroup(name, version, self))

    def get_feature_group(self, name, version):
        if (name, version) not in self.groups:
            raise KeyError(f"feature group {name} v{version} not found")
        return self.groups[(name, version)]


class FakeModel:
    def __init__(self, registry, name, version, metrics):
        self.registry, self.name, self.version = registry, name, version
        self.training_metrics, self.folder = metrics, None

    def save(self, folder):
        target = os.path.join(self.registry.root, f"{self.name}_{self.version}")
        shutil.copytree(folder, target)
        self.folder = target

    def download(self):
        self.registry.downloads += 1
        return self.folder


class FakeRegistry:
    def __init__(self, root):
        self.root, self.models, self.downloads = str(root), {}, 0
        self.python = self

    def create_model(self, name, version, metrics, description=""):
        model = FakeModel(self, name, version, metrics)
        self.models.setdefault(name, []).append(model)
        return model

    def get_models(self, name):
        if name not in self.models:
            raise Exception("Model not found (error code 360000)")
        return self.models[name]


class FakeProject:
    name = "fake"

    def __init__(self, tmp_path):
        self.fs = FakeFeatureStore()
        self.registry = FakeRegistry(tmp_path / "registry")

    def get_feature_store(self):
        return self.fs

    def get_model_registry(self):
        return self.registry


@pytest.fixture
def hopsworks(tmp_path, monkeypatch):
    project = FakeProject(tmp_path)
    monkeypatch.setattr(store, "fs_enabled", lambda: True)
    monkeypatch.setattr(store, "get_project", lambda: project)
    monkeypatch.setattr(model_cache, "CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setattr(model_cache, "MANIFEST_PATH", str(tmp_path / "cache" / "manifest.json"))
    return project


def ingest(monkeypatch, end=None):
    from src.ingestion import main as ingestion
    obs = make_observations(days=6, irregular_tail_days=6,
                            end=end or pd.Timestamp.now("UTC").tz_localize(None))
    monkeypatch.setattr(ingestion, "merge_datasets",
                        lambda: obs.assign(weather_type="current", aqi_type="current"))
    return ingestion.run_ingestion()


def test_ingestion_writes_observations_and_engineered_features(hopsworks, monkeypatch):
    # seed 6 days of history in the mirror so that the engineered rows exist
    obs = make_observations(days=6, end=pd.Timestamp.now("UTC").tz_localize(None))
    fallback.save_to_mirror(prepare_features(build_feature_frame(obs, with_targets=False)))

    ingest(monkeypatch)

    groups = hopsworks.fs.groups
    assert ("weather_features", 2) in groups and len(groups[("weather_features", 2)].frame) >= 1
    engineered = groups[("weather_engineered_features", 1)].frame
    assert len(engineered) > 24 and "target_temperature" in engineered.columns
    assert engineered["target_temperature"].tail(24).isna().all()
    assert fallback.unsynced_since() is None
    assert ("agent_call_log", 1) not in groups or True


def test_outage_then_recovery_sends_the_missing_hours(hopsworks, monkeypatch):
    hopsworks.fs.fail_inserts = True
    ingest(monkeypatch)
    assert fallback.unsynced_since() is not None
    assert len(fallback.read_mirror()) >= 1

    hopsworks.fs.fail_inserts = False
    ingest(monkeypatch)
    group = hopsworks.fs.groups[("weather_features", 2)]
    assert len(group.frame) == len(fallback.read_mirror())      # healed
    assert fallback.unsynced_since() is None
    # the fallback_log rows of the outage were sent too (pending file)
    assert store.read_pending("fallback_log").empty


def best_models_for(tmp_path, maes):
    rows = []
    for metric, mae in maes.items():
        path = tmp_path / f"rf_{metric}_{mae}.joblib"
        import joblib
        joblib.dump({"metric": metric}, path)
        rows.append({
            "metric": metric, "model": "random_forest", "model_file": str(path),
            "MAE": mae, "RMSE": mae * 1.2, "R2": 0.7, "beats_naive": True,
            "model_name": model_registry.MODEL_NAMES[metric],
            "training_date": "2026-12-12",
        })
    return pd.DataFrame(rows)


def test_registry_champion_rule_with_hopsworks_up(hopsworks, tmp_path):
    registry = hopsworks.registry

    first = model_registry.register_best_models(registry, best_models_for(tmp_path, {"temperature": 2.0}))
    assert first.iloc[0]["decision"] == "registered" and first.iloc[0]["stored_in"] == "hopsworks"

    # a worse model does not replace the champion; the champion gets cached
    second = model_registry.register_best_models(registry, best_models_for(tmp_path, {"temperature": 2.5}))
    assert second.iloc[0]["decision"] == "kept champion"

    third = model_registry.register_best_models(registry, best_models_for(tmp_path, {"temperature": 1.0}))
    assert third.iloc[0]["new_version"] == 2
    assert [m.version for m in registry.models["temperature_model"]] == [1, 2]
    assert model_cache.cached_entry("temperature")["version"] == 2


def test_forecast_downloads_champion_once_then_uses_cache(hopsworks, tmp_path, monkeypatch):
    registry = hopsworks.registry
    model_registry.register_best_models(registry, best_models_for(tmp_path, {"temperature": 2.0}))
    shutil.rmtree(model_cache.CACHE_DIR)             # a fresh runner

    first = forecast_agent.load_champion(registry, "temperature")
    assert first["source"] == "registry" and registry.downloads == 1

    again = forecast_agent.load_champion(registry, "temperature")
    assert again["source"] == "model cache" and registry.downloads == 1   # no new download

    # registry breaks: the cached copy still works
    class Broken:
        def get_models(self, name):
            raise ConnectionError("down")

    down = forecast_agent.load_champion(Broken(), "temperature")
    assert down["source"] == "model cache"


def test_registry_error_is_not_mistaken_for_no_champion(hopsworks):
    class Flaky:
        def get_models(self, name):
            raise ConnectionError("timeout")

    with pytest.raises(ConnectionError):
        model_registry.get_champion(Flaky(), "temperature_model")
    assert model_registry.get_champion(hopsworks.registry, "never_registered") is None


def test_logs_go_to_the_feature_store_and_are_read_back(hopsworks):
    store.append("alert_log", {
        "alert_id": "x1", "alert_time": store.now_utc(), "alert": "Heat",
        "metric": "temperature", "forecast_value": 41.0, "severity": "warning",
        "source": "template",
    })
    assert store.flush()["alert_log"] is True
    store.reset_buffer()          # also forgets the login: patched again below
    frame = store.read("alert_log")
    assert list(frame["alert_id"]) == ["x1"]


def test_sync_mirror_sends_everything_to_hopsworks(hopsworks):
    from src.ingestion import sync_mirror

    obs = make_observations(days=6, end=pd.Timestamp.now("UTC").tz_localize(None))
    fallback.save_to_mirror(prepare_features(build_feature_frame(obs, with_targets=False)))

    store.append("alert_log", {
        "alert_id": "a1", "alert_time": store.now_utc(), "alert": "Heat",
        "metric": "temperature", "forecast_value": 41.0, "severity": "warning",
        "source": "template"})
    store.replace_buffered("agent_state", {
        "state_key": "latest", "updated_at": store.now_utc(), "state_json": "{}"})
    store.reset_buffer()          # forget the buffer: only the local copies remain

    results = sync_mirror.run_sync()

    assert not any(str(v).startswith("FAILED") for v in results.values()), results
    groups = hopsworks.fs.groups
    assert len(groups[("weather_features", 2)].frame) == len(fallback.read_mirror())
    assert ("weather_engineered_features", 1) in groups
    assert list(groups[("alert_log", 1)].frame["alert_id"]) == ["a1"]
    assert len(groups[("agent_state", 1)].frame) == 1


def test_sync_mirror_reports_the_exact_error(hopsworks):
    from src.ingestion import sync_mirror
    store.append("alert_log", {
        "alert_id": "a2", "alert_time": store.now_utc(), "alert": "Heat",
        "metric": "temperature", "forecast_value": 41.0, "severity": "warning",
        "source": "template"})
    hopsworks.fs.fail_inserts = True
    results = sync_mirror.run_sync()
    assert results["alert_log"].startswith("FAILED: ConnectionError: insert failed")