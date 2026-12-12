import json

import pandas as pd

from agents import alert_agent, weather_report_agent
from agents.alert_agent import AUDIENCES, alert_details, check_alerts
from monitoring import llm_client, store

FORECAST = {
    "temperature": 42.0, "humidity": 15.0, "precipitation": 0.0,
    "rain_probability": 80.0, "aqi": 320.0, "uv_index": 11.5,
    "wind_speed": 11.0, "wind_direction": 300.0,
}


class FakeClient:
    def __init__(self, text=None, error=None):
        self.text, self.error = text, error
        self.chat = self
        self.completions = self

    def create(self, **kwargs):
        if self.error:
            raise self.error
        message = type("M", (), {"content": self.text})
        return type("R", (), {"choices": [type("C", (), {"message": message})]})


def use_client(monkeypatch, client):
    monkeypatch.setattr(llm_client, "make_client", lambda: client)
    monkeypatch.setattr(llm_client, "RETRY_WAIT_SECONDS", 0)


def test_rules_cover_all_metrics():
    names = check_alerts(FORECAST)
    assert {"Hazardous AQI", "Extreme Heat", "Extreme UV Risk",
            "Rain Likely", "Strong Winds", "Very Dry Air"} <= set(names)
    # ranges of one metric never overlap
    assert "Unhealthy AQI" not in names


def test_no_alert_for_calm_weather():
    calm = {"temperature": 22, "humidity": 50, "precipitation": 0,
            "rain_probability": 10, "aqi": 60, "uv_index": 3,
            "wind_speed": 2, "wind_direction": 90}
    assert alert_details(calm) == []


def test_llm_failure_uses_templates_and_is_logged(monkeypatch):
    use_client(monkeypatch, FakeClient(error=TimeoutError("timed out")))
    state = alert_agent.run_alert_agent({"forecast": FORECAST})

    assert state["warning_source"] == "template"
    for texts in state["warnings"].values():
        assert set(texts) == set(AUDIENCES)

    failures = store.read("llm_failure_log")
    calls = store.read("agent_call_log")

    # main model + every backup model were tried, then the templates
    assert len(failures) == len(llm_client.MODEL_CHAIN)
    assert (calls["status"] == "failed").all()
    assert list(calls["model"]) == llm_client.MODEL_CHAIN
    assert failures.iloc[0]["fallback"].startswith("retry with")
    assert failures.iloc[-1]["fallback"] == "rule templates"
    assert failures.iloc[-1]["error_type"] == "timeout"


def test_llm_success_and_invented_number_rejected(monkeypatch):
    names = check_alerts(FORECAST)
    good = {n: {a: f"Stay safe, forecast AQI {FORECAST['aqi']:.0f}." for a in AUDIENCES}
            for n in names}
    bad = dict(good)
    bad["Extreme Heat"] = {a: "It will be 99 degrees." for a in AUDIENCES}

    use_client(monkeypatch, FakeClient(text=json.dumps(bad)))
    state = alert_agent.run_alert_agent({"forecast": FORECAST})

    assert state["warning_source"] == "llm + template"
    assert "99" not in state["warnings"]["Extreme Heat"]["general_public"]
    assert store.read("agent_call_log").iloc[-1]["status"] == "success"


def test_missing_key_is_not_retried():
    state = alert_agent.run_alert_agent({"forecast": FORECAST})
    assert state["warning_source"] == "template"
    assert len(store.read("agent_call_log")) == 1


def test_report_falls_back_to_template():
    state = {"forecast": FORECAST, "alerts": check_alerts(FORECAST)}
    state = alert_agent.run_alert_agent(state)
    state = weather_report_agent.run_weather_report_agent(state)
    assert state["report_source"] == "template"
    assert "Lahore" in state["weather_report"] or len(state["weather_report"]) > 100
    assert "north-west" in state["weather_report"]


def test_report_with_invented_number_is_rejected(monkeypatch):
    use_client(monkeypatch, FakeClient(text="Lahore will see 77 degrees today."))
    state = alert_agent.run_alert_agent({"forecast": FORECAST})
    state = weather_report_agent.run_weather_report_agent(state)
    assert state["report_source"] == "template"
    assert (store.read("llm_failure_log")["error_type"] == "validation").any()
