"""The generated report shows recent windows, so old failures do not hide a fix."""

import pandas as pd

from monitoring import store
from reports import build_report


def call(agent, status, hours_ago):
    store.append("agent_call_log", {
        "call_id": store.new_id("c-"),
        "call_time": pd.Timestamp.now(tz="UTC") - pd.Timedelta(hours=hours_ago),
        "agent": agent, "provider": "groq", "model": "m", "attempt": 1,
        "prompt": "p", "response": "r", "latency_seconds": 0.5,
        "status": status, "error": "",
    })


def test_report_separates_last_24_hours_from_all_time():
    for _ in range(9):
        call("alert_agent", "failed", hours_ago=100)      # old, fixed failures
    for _ in range(3):
        call("alert_agent", "success", hours_ago=2)       # after the fix

    text = build_report.build_text()

    assert "**All time**" in text and "**Last 7 days**" in text

    day = build_report.llm_summary(build_report.recent(store.read("agent_call_log"), "call_time", 24))
    assert int(day["failed"].iloc[0]) == 0 and int(day["calls"].iloc[0]) == 3
    total = build_report.llm_summary(store.read("agent_call_log"))
    assert int(total["failed"].iloc[0]) == 9