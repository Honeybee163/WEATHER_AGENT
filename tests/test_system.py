import numpy as np
import pandas as pd

from synthetic import make_observations
from agents import shared_state, workflow
from agents.drift_agent import detect_data_drift
from monitoring import store
from training import retraining_requests as rr


def test_state_roundtrip_and_buffer():
    state = shared_state.update_state({"alerts": ["Heavy Rain"]}, forecast={"aqi": 1})
    assert shared_state.load_state()["alerts"] == ["Heavy Rain"]
    assert not store.read("agent_state").empty


def test_data_drift_detects_shift_not_noise():
    rng = np.random.default_rng(1)
    cols = ["temperature", "humidity", "precipitation", "uv_index",
            "AQI", "wind_speed", "PM2.5", "PM10"]
    train = pd.DataFrame({c: rng.normal(50, 5, 1000) for c in cols})
    live = pd.DataFrame({c: rng.normal(50, 5, 200) for c in cols})
    live["timestamp"] = pd.date_range(end=pd.Timestamp.now(tz="UTC"), periods=200, freq="h")

    same = detect_data_drift(train, live)
    assert not same["detected"]

    shifted = live.copy()
    shifted["AQI"] += 40
    shifted["PM2.5"] += 40
    assert detect_data_drift(train, shifted)["detected"]


def test_retraining_request_created_once_and_completed():
    event = {"event_time": store.now_utc(), "drift_type": "data", "summary": "x"}
    first = rr.create_request(None, event)
    assert first["created"] and not first["dispatch"]["ok"]  # no GitHub token

    second = rr.create_request(None, event)
    assert not second["created"] and second["request_id"] == first["request_id"]

    rr.complete_request(first["request_id"], "done")
    assert rr.pending_requests().empty
    assert rr.create_request(None, event)["created"]


def test_graph_routing(monkeypatch):
    calls = []

    def stub(name, **extra):
        def agent(state):
            calls.append(name)
            return {f"{name}_status": "ok", **extra}
        return agent

    monkeypatch.setattr(workflow, "run_forecast_agent", stub("forecast", forecast={"aqi": 1}))
    monkeypatch.setattr(workflow, "run_alert_agent", stub("alert", alerts=[]))
    monkeypatch.setattr(workflow, "run_weather_report_agent", stub("report"))
    monkeypatch.setattr(workflow, "run_drift_agent", stub("drift"))

    workflow.run_workflow("alert_check")
    assert calls == ["forecast", "alert"]          # no new alert -> no report

    calls.clear()
    workflow.run_workflow("daily")
    assert calls == ["forecast", "alert", "report", "drift"]
    assert shared_state.load_state()["last_daily_date"]

    runs = store.read("agent_run_log")
    assert set(runs["agent"]) == {"forecast", "alert", "report", "drift"}


def test_auto_trigger_runs_daily_only_once_per_day():
    now = pd.Timestamp.now(tz=workflow.TIMEZONE)
    today = now.strftime("%Y-%m-%d")
    assert workflow.choose_trigger({"last_daily_date": today}) == "alert_check"
    expected = "daily" if now.hour >= workflow.SCHEDULE["daily"]["hour"] else "alert_check"
    assert workflow.choose_trigger({}) == expected
