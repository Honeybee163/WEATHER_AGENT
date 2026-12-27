"""Fallback behaviour: LLM chain, Hopsworks down, model cache, SARIMAX."""

import json
import os

import numpy as np
import pandas as pd
import pytest

from synthetic import make_observations
from agents import alert_agent, drift_agent, forecast_agent
from feature_engineering.f_engineering import build_feature_frame
from feature_store import fallback, model_cache, model_registry
from feature_store.hopsworks_feature_store import (
    ENGINEERED_COLUMNS,
    prepare_engineered,
    prepare_features,
)
from models import sarimax_model
from monitoring import llm_client, store

from test_agents import FORECAST, FakeClient, use_client


# ------------------------------------------------------------------ LLM
class SequenceClient:
    # Model 1 fails, model 2 answers
    def __init__(self, texts):
        self.texts, self.calls = list(texts), []
        self.chat = self
        self.completions = self

    def create(self, **kwargs):
        self.calls.append(kwargs["model"])
        item = self.texts.pop(0)
        if isinstance(item, Exception):
            raise item
        message = type("M", (), {"content": item})
        return type("R", (), {"choices": [type("C", (), {"message": message})]})


def test_backup_model_answers_when_main_model_fails(monkeypatch):
    names = alert_agent.check_alerts(FORECAST)
    good = {n: {a: "Stay safe." for a in alert_agent.AUDIENCES} for n in names}

    client = SequenceClient([RuntimeError("503 overloaded"), json.dumps(good)])
    use_client(monkeypatch, client)

    state = alert_agent.run_alert_agent({"forecast": FORECAST})

    assert state["warning_source"] == "llm + template" or state["warning_source"] == "llm"
    assert client.calls == llm_client.MODEL_CHAIN[:2]

    failures = store.read("llm_failure_log")
    assert len(failures) == 1
    assert failures.iloc[0]["fallback"].startswith("retry with")


def test_llm_disabled_uses_templates_without_a_call(monkeypatch):
    monkeypatch.setenv("LLM_DISABLED", "1")
    state = alert_agent.run_alert_agent({"forecast": FORECAST})
    assert state["warning_source"] == "template"


# ------------------------------------------------------- Hopsworks: logs
class FakeGroup:
    def __init__(self, fail):
        self.fail, self.inserted = fail, []

    def insert(self, data, write_options=None):
        if self.fail:
            raise ConnectionError("Hopsworks down")
        self.inserted.append(data)


def enable_fake_hopsworks(monkeypatch, group):
    monkeypatch.setattr(store, "fs_enabled", lambda: True)
    monkeypatch.setattr(store, "get_feature_group", lambda t, create=False: group)


def test_failed_flush_keeps_rows_and_next_flush_sends_them(monkeypatch):
    group = FakeGroup(fail=True)
    enable_fake_hopsworks(monkeypatch, group)

    store.append("alert_log", {
        "alert_id": "a1", "alert_time": store.now_utc(), "alert": "Heat",
        "metric": "temperature", "forecast_value": 41.0, "severity": "warning",
        "source": "template",
    })
    assert store.flush()["alert_log"] is False
    assert not store.read_pending("alert_log").empty

    # Hopsworks is back: the pending row is sent together with the new one
    group.fail = False
    store.append("alert_log", {
        "alert_id": "a2", "alert_time": store.now_utc(), "alert": "Heat",
        "metric": "temperature", "forecast_value": 42.0, "severity": "warning",
        "source": "template",
    })
    assert store.flush()["alert_log"] is True
    assert set(group.inserted[-1]["alert_id"]) == {"a1", "a2"}
    assert store.read_pending("alert_log").empty


def test_read_falls_back_to_local_mirror(monkeypatch):
    store.append("drift_log", {
        "drift_id": "d1", "event_time": store.now_utc(), "metric": "AQI",
        "drift_type": "data", "score": 0.4, "threshold": 0.25,
        "action_taken": "x", "detail": "",
    })
    monkeypatch.setattr(store, "fs_enabled", lambda: True)

    def broken(table, create=False):
        raise ConnectionError("down")

    monkeypatch.setattr(store, "get_feature_group", broken)
    assert list(store.read("drift_log")["drift_id"]) == ["d1"]


# ------------------------------------------------ Hopsworks: observations
def test_observations_fall_back_to_mirror_when_hopsworks_is_down(monkeypatch):
    obs = make_observations(days=10)
    features = prepare_features(
        build_feature_frame(obs, with_targets=False)
        .assign(weather_type="x")
        .pipe(lambda d: d.assign(hour=d["hour"], month=d["month"]))
    )
    fallback.save_to_mirror(features)

    monkeypatch.setattr(store, "fs_enabled", lambda: True)

    def down():
        raise ConnectionError("login failed")

    monkeypatch.setattr(store, "get_project", down)

    data, source = fallback.load_observations()

    assert source == "mirror"
    assert len(data) == len(features)
    assert {"temperature", "AQI", "PM2.5"} <= set(data.columns)
    assert (store.read("fallback_log")["component"] == "observations").any()


def test_mirror_upsert_replaces_same_hour():
    obs = build_feature_frame(make_observations(days=5), with_targets=False)
    features = prepare_features(obs)
    fallback.save_to_mirror(features)
    changed = features.tail(1).copy()
    changed["temperature"] = 99.0
    fallback.save_to_mirror(changed)
    mirror = fallback.read_mirror()
    assert len(mirror) == len(features)
    assert mirror["temperature"].iloc[-1] == 99.0


def test_ingestion_survives_hopsworks_outage(monkeypatch):
    from src.ingestion import main as ingestion

    obs = make_observations(days=3, irregular_tail_days=3)
    row = obs.tail(1).copy()
    row["weather_type"], row["aqi_type"] = "current", "current"
    monkeypatch.setattr(ingestion, "merge_datasets", lambda: row)

    monkeypatch.setattr(store, "fs_enabled", lambda: True)
    monkeypatch.setattr(store, "get_project",
                        lambda: (_ for _ in ()).throw(ConnectionError("down")))
    monkeypatch.setattr(store, "get_feature_group",
                        lambda t, create=False: FakeGroup(fail=True))

    features = ingestion.run_ingestion()

    assert len(fallback.read_mirror()) == 1
    assert fallback.unsynced_since() is not None
    assert not features.empty
    assert (store.read_local("fallback_log")["component"] == "ingestion").any()


# --------------------------------------------- forecast without any service
def test_forecast_agent_runs_without_hopsworks_and_models():
    obs = make_observations(days=30, end=pd.Timestamp.now("UTC").tz_localize(None))
    features = prepare_features(build_feature_frame(obs, with_targets=False))
    fallback.save_to_mirror(features)

    state = forecast_agent.run_forecast_agent({})

    assert state["forecast_status"] == "ok"
    assert state["data_source"] == "mirror"
    assert state["hopsworks_status"] == "disabled"
    # no registry and no cached model: every metric uses the naive forecast
    assert set(state["fallback_metrics"]) == set(forecast_agent.ALL_METRICS)
    assert all(v is not None for v in state["forecast"].values())
    assert not store.read("forecast_ledger").empty


# ---------------------------------------------------------- model cache
def best_row(tmp_path, mae, name="temperature_model", kind="random_forest"):
    file = tmp_path / f"{kind}_{mae}.joblib"
    file.write_bytes(b"model")
    return {
        "metric": "temperature", "model_name": name, "model": kind,
        "model_file": str(file), "MAE": mae, "RMSE": mae * 1.3, "R2": 0.8,
        "training_date": "2026-12-01", "beats_naive": True,
    }


def test_local_champion_rule_when_registry_is_down(tmp_path, monkeypatch):
    monkeypatch.setattr(model_cache, "CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setattr(model_cache, "MANIFEST_PATH",
                        str(tmp_path / "cache" / "manifest.json"))

    def decide(mae):
        best = pd.DataFrame([best_row(tmp_path, mae)])
        return model_registry.register_best_models(None, best).iloc[0]

    first = decide(2.0)
    assert first["decision"] == "registered" and first["stored_in"] == "local cache"
    assert first["new_version"] == 1

    worse = decide(2.5)                      # worse -> champion is kept
    assert worse["decision"] == "kept champion"

    better = decide(1.0)                     # clearly better -> replaced
    assert better["decision"] == "registered" and better["new_version"] == 2

    files = model_cache.cached_files("temperature")
    assert files["random_forest"] and files["version"] == 2


def test_champion_with_old_format_is_replaced(tmp_path, monkeypatch):
    monkeypatch.setattr(model_cache, "CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setattr(model_cache, "MANIFEST_PATH",
                        str(tmp_path / "cache" / "manifest.json"))
    row = best_row(tmp_path, 1.0)
    model_cache.cache_model("temperature", "temperature_model", "sarimax", 3,
                            {"MAE": 0.5}, row["model_file"], source="old")
    champion = model_cache.cached_champion("temperature")   # no format_version
    replace, reason = model_registry.should_replace(pd.Series(row), champion)
    assert replace and "old model format" in reason


def test_forecast_uses_cached_model_when_registry_is_down(tmp_path, monkeypatch):
    import joblib
    monkeypatch.setattr(model_cache, "CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setattr(model_cache, "MANIFEST_PATH",
                        str(tmp_path / "cache" / "manifest.json"))
    file = tmp_path / "m.joblib"
    joblib.dump({"x": 1}, file)
    model_cache.cache_model("temperature", "temperature_model",
                            "random_forest", 4, {"MAE": 1.0}, str(file))
    files = forecast_agent.load_champion(None, "temperature")
    assert files["source"] == "model cache" and files["version"] == 4
    with pytest.raises(LookupError):
        forecast_agent.load_champion(None, "humidity")


# -------------------------------------------------------------- SARIMAX
def test_sarimax_spec_is_small_and_serves_a_forecast(tmp_path):
    import joblib
    obs = build_feature_frame(make_observations(days=25), with_targets=False)
    series = obs.set_index("timestamp")["temperature"].asfreq("1h")

    train = series.iloc[: -24 * 4]
    fitted = sarimax_model.train_sarimax(train)

    path = tmp_path / "sarimax_temperature.pkl"
    joblib.dump(sarimax_model.model_spec(fitted), path, compress=3)
    assert os.path.getsize(path) < 50_000        # was about 500 MB

    spec = joblib.load(path)
    origin = series.index[-24 * 2]
    window = series.loc[:origin]
    predicted = sarimax_model.serve_forecast(spec, window)
    actual = series.loc[origin + pd.Timedelta(hours=24)]
    assert abs(predicted - actual) < 4.0

    with pytest.raises(ValueError):
        sarimax_model.serve_forecast(spec, window.iloc[-10:])


# ----------------------------------------------------- drift fallbacks
def test_drift_reference_falls_back_to_weeks_before_the_live_window():
    obs = make_observations(days=40)
    reference, source = drift_agent.load_reference(obs)
    assert source == "4 weeks before the live window"
    # same season as the live window: it ends where the live window starts
    live_start = obs["timestamp"].max() - pd.Timedelta(days=drift_agent.LIVE_WINDOW_DAYS)
    assert reference["timestamp"].max() < live_start
    assert reference["timestamp"].min() >= live_start - pd.Timedelta(days=28)

    short, source = drift_agent.load_reference(make_observations(days=20))
    assert "oldest 70" in source or "4 weeks" in source
    with pytest.raises(FileNotFoundError):
        drift_agent.load_reference(obs.head(10))


def test_data_drift_cooldown_after_a_recent_training(monkeypatch):
    from training import retraining_requests as rr

    store.append("training_runs", {
        "run_id": "r1", "started_at": store.now_utc(), "trigger": "daily",
        "request_id": "", "rows": 100, "duration_seconds": 10.0,
        "status": "ok", "decisions_json": "[]",
    })
    monkeypatch.setattr(rr, "dispatch_training", lambda *a, **k: {"ok": True, "note": "started"})

    data = rr.create_request(None, {"event_time": str(store.now_utc()),
                                    "drift_type": "data", "summary": "psi"})
    assert data["cooldown"] and not data["created"]
    assert "cooldown" in drift_agent.describe_retraining(data)

    # the forecasts really got worse: no cooldown
    model = rr.create_request(None, {"event_time": str(store.now_utc()),
                                     "drift_type": "data + model", "summary": "mae"})
    assert model["created"] and not model.get("cooldown")


# -------------------------------------------------- engineered features
def test_engineered_schema_covers_the_feature_frame():
    frame = build_feature_frame(make_observations(days=20), with_targets=True)
    assert set(frame.columns) <= set(ENGINEERED_COLUMNS)
    data = prepare_engineered(frame)
    assert len(data) == len(frame)
    assert data["target_temperature"].tail(24).isna().all()   # forecasting only
    assert "pm25" in data.columns and "aqi" in data.columns


# ---------------------------------------------------------- gap filling
def test_gap_filling_adds_only_missing_hours(monkeypatch):
    from src.ingestion import main as ingestion

    now = pd.Timestamp.now("UTC").floor("h")

    # live runs only at 3 of the last 12 hours (GitHub runs are late or skipped)
    full = prepare_features(build_feature_frame(
        make_observations(days=2, end=now.tz_localize(None)), with_targets=False))
    full["timestamp"] = pd.to_datetime(full["timestamp"], utc=True)
    live = full.iloc[[-2, -7, -12]]
    live_hours = list(live["timestamp"])
    fallback.save_to_mirror(live)

    def fake_recent():
        frame = make_observations(days=3, end=now.tz_localize(None), irregular_tail_days=0)
        frame["timestamp"] = pd.to_datetime(frame["timestamp"], utc=True)
        return frame[["timestamp", "temperature", "humidity", "precipitation",
                      "rain_probability", "uv_index", "wind_speed",
                      "wind_direction", "AQI", "PM2.5", "PM10", "O3", "NO2",
                      "SO2", "CO"]]

    monkeypatch.delenv("GAP_FILL_DISABLED", raising=False)
    monkeypatch.setattr(ingestion, "fetch_recent_gap", fake_recent)

    before = fallback.read_mirror()
    added = ingestion.fill_gaps()
    after = fallback.read_mirror()

    assert added > 0 and len(after) == len(before) + added
    hours = after["timestamp"].dt.floor("h")
    window = hours[hours >= now - pd.Timedelta(hours=ingestion.GAP_FILL_HOURS)]
    assert window.is_unique                          # no hour twice
    assert fallback.unsynced_since() is not None     # Hopsworks gets them too
    # live records are untouched
    for h in live_hours:
        assert (after["timestamp"] == h).sum() == 1

    # a second call finds nothing missing
    assert ingestion.fill_gaps() == 0


def test_gap_filling_failure_never_stops_the_run(monkeypatch):
    from src.ingestion import main as ingestion
    monkeypatch.delenv("GAP_FILL_DISABLED", raising=False)
    monkeypatch.setattr(ingestion, "fetch_recent_gap", lambda: None)
    assert ingestion.fill_gaps() == 0
    monkeypatch.setattr(ingestion, "fetch_recent_gap",
                        lambda: (_ for _ in ()).throw(ConnectionError("down")))
    assert ingestion.fill_gaps() == 0


def test_lstm_window_bridges_short_gaps_only():
    import numpy as np
    from agents import forecast_agent as fa

    index = pd.date_range("2026-12-20", periods=60, freq="1h")
    hourly = pd.DataFrame({"temperature": np.arange(60, dtype=float),
                           "hour_sin": 0.0, "hour_cos": 1.0}, index=index)
    hourly.iloc[-20:-18, 0] = np.nan                  # 2 hour hole: bridged
    window = hourly.iloc[-fa.LSTM_INPUT_HOURS:].interpolate(
        limit=fa.LSTM_MAX_GAP_HOURS, limit_area="inside")
    assert not window.isna().any().any()

    hourly.iloc[-30:-20, 0] = np.nan                  # 10 hour hole: not bridged
    window = hourly.iloc[-fa.LSTM_INPUT_HOURS:].interpolate(
        limit=fa.LSTM_MAX_GAP_HOURS, limit_area="inside")
    assert window.isna().any().any()


# ------------------------------------------------- LLM model handling
class ListingClient:
    # Groq-like client: lists its models and records every request
    def __init__(self, available, answers):
        self.available, self.answers, self.requests = available, list(answers), []
        self.chat = self
        self.completions = self
        self.models = self

    def list(self):
        data = [type("M", (), {"id": name}) for name in self.available]
        return type("L", (), {"data": data})

    def create(self, **kwargs):
        self.requests.append(kwargs)
        item = self.answers.pop(0)
        if isinstance(item, Exception):
            raise item
        message = type("M", (), {"content": item})
        choice = type("C", (), {"message": message, "finish_reason": "length"})
        return type("R", (), {"choices": [choice]})


def test_unavailable_models_are_skipped_and_reasoning_models_get_a_budget(monkeypatch):
    monkeypatch.setattr(llm_client, "_AVAILABLE", None)
    monkeypatch.setattr(llm_client, "_SKIP_LOGGED", False)
    chain = ["openai/gpt-oss-120b", "retired/model", "llama-x"]
    monkeypatch.setattr(llm_client, "MODEL_CHAIN", chain)

    client = ListingClient({"openai/gpt-oss-120b", "llama-x"}, ["", "second model answers"])
    monkeypatch.setattr(llm_client, "make_client", lambda: client)
    monkeypatch.setattr(llm_client.time, "sleep", lambda s: None)

    result = llm_client.call_llm("test_agent", [{"role": "user", "content": "hi"}],
                                 max_tokens=500)

    assert result.ok and result.text == "second model answers"
    assert [r["model"] for r in client.requests] == ["openai/gpt-oss-120b", "llama-x"]

    first = client.requests[0]
    assert first["max_completion_tokens"] >= 4000                  # room for thinking
    assert first["extra_body"] == {"reasoning_effort": "low"}
    assert "extra_body" not in client.requests[1]                  # normal model
    assert client.requests[1]["max_completion_tokens"] == 500

    failure = store.read("llm_failure_log").iloc[0]
    assert "empty answer" in failure["error"] and "finish_reason=length" in failure["error"]
    assert (store.read("fallback_log")["component"] == "llm.models").sum() == 1