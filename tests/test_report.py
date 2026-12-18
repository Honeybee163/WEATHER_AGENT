# """The generated report shows recent windows, so old failures do not hide a fix."""

# import pandas as pd

# from monitoring import store
# from reports import build_report


# def call(agent, status, hours_ago):
#     store.append("agent_call_log", {
#         "call_id": store.new_id("c-"),
#         "call_time": pd.Timestamp.now(tz="UTC") - pd.Timedelta(hours=hours_ago),
#         "agent": agent, "provider": "groq", "model": "m", "attempt": 1,
#         "prompt": "p", "response": "r", "latency_seconds": 0.5,
#         "status": status, "error": "",
#     })


# def test_report_separates_last_24_hours_from_all_time():
#     for _ in range(9):
#         call("alert_agent", "failed", hours_ago=100)      # old, fixed failures
#     for _ in range(3):
#         call("alert_agent", "success", hours_ago=2)       # after the fix

#     text = build_report.build_text()

#     assert "**All time**" in text and "**Last 7 days**" in text

#     day = build_report.llm_summary(build_report.recent(store.read("agent_call_log"), "call_time", 24))
#     assert int(day["failed"].iloc[0]) == 0 and int(day["calls"].iloc[0]) == 3
#     total = build_report.llm_summary(store.read("agent_call_log"))

#     assert int(total["failed"].iloc[0]) == 9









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


def test_log_reset_hides_old_entries(tmp_path, monkeypatch):
    import sys
    sys.path.insert(0, str(tmp_path.parent))
    import os
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "FRONTEND"))
    import data_access as da

    old = pd.Timestamp.now(tz="UTC") - pd.Timedelta(days=5)
    new = pd.Timestamp.now(tz="UTC") - pd.Timedelta(hours=1)
    data = {"llm_failure_log": pd.DataFrame({"failure_time": [old, new], "error": ["old", "new"]}),
            "agent_call_log": pd.DataFrame(), "forecast": "kept"}

    filtered = da.apply_reset(data, pd.Timestamp.now(tz="UTC") - pd.Timedelta(days=1))
    assert list(filtered["llm_failure_log"]["error"]) == ["new"]
    assert filtered["forecast"] == "kept"
    assert len(data["llm_failure_log"]) == 2            # the cached data is not changed

    file = tmp_path / "log_reset.txt"
    monkeypatch.setattr(da, "LOG_RESET_FILE", file)
    assert da.log_reset_time() is None                   # no file
    file.write_text("2026-12-18T08:00:00Z\n")
    assert da.log_reset_time() == pd.Timestamp("2026-12-18T08:00:00Z")
    file.write_text("")
    assert da.log_reset_time() is None


def test_report_counts_only_entries_after_the_reset(tmp_path, monkeypatch):
    for _ in range(5):
        call("alert_agent", "failed", hours_ago=100)
    call("alert_agent", "success", hours_ago=1)

    file = tmp_path / "log_reset.txt"
    file.write_text((pd.Timestamp.now(tz="UTC") - pd.Timedelta(hours=10)).isoformat())
    monkeypatch.setattr(build_report, "RESET_FILE", str(file))

    text = build_report.build_text()
    assert "Logs are counted since" in text
    counted = build_report.read_log("agent_call_log", build_report.log_reset_time())
    assert len(counted) == 1 and (counted["status"] == "success").all()
    assert len(store.read("agent_call_log")) == 6        # nothing is deleted