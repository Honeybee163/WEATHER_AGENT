"""The dashboard must render in demo mode and in mirror (fallback) mode."""

import os
import shutil

import pytest

st_testing = pytest.importorskip("streamlit.testing.v1")

APP = os.path.join(os.path.dirname(__file__), "..", "FRONTEND", "app.py")


def run_app(monkeypatch, **env):
    import streamlit as st
    st.cache_data.clear()   # load() is cached for 10 minutes
    for key in ("HOPSWORKS_API_KEY", "HOPSWORKS_PROJECT"):
        monkeypatch.setenv(key, "")
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    app = st_testing.AppTest.from_file(APP, default_timeout=60)
    app.run()
    return app


def test_demo_mode_renders(monkeypatch):
    app = run_app(monkeypatch, DISABLE_MIRROR="1")
    assert not app.exception
    assert any("DEMO DATA" in w.value for w in app.warning)
    assert len(app.tabs) == 6


def test_mirror_mode_shows_real_mirror_data(monkeypatch, tmp_path):
    from synthetic import make_observations
    from agents import forecast_agent
    from feature_engineering.f_engineering import build_feature_frame
    from feature_store import fallback
    from feature_store.hopsworks_feature_store import prepare_features
    from monitoring import store
    import pandas as pd

    obs = make_observations(days=20, end=pd.Timestamp.now("UTC").tz_localize(None))
    fallback.save_to_mirror(prepare_features(build_feature_frame(obs, with_targets=False)))
    forecast_agent.run_forecast_agent({})
    store.flush()

    # what the hourly workflow pushes to the data-mirror branch
    mirror = tmp_path / "mirror"
    shutil.copytree(store.MIRROR_DIR, mirror)

    app = run_app(monkeypatch, MIRROR_LOCAL_DIR=str(mirror))
    assert not app.exception
    assert any("GitHub mirror" in i.value for i in app.info)
    assert not any("DEMO DATA" in w.value for w in app.warning)


def test_newer_mirror_wins_over_stale_hopsworks(monkeypatch, tmp_path):
    # Hopsworks answers but its agent state is 10 days old; the mirror has
    # today's run. The dashboard must show the mirror.
    import json
    import sys
    import pandas as pd
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "FRONTEND"))
    import data_access as da

    mirror = tmp_path / "mirror"
    (mirror / "tables").mkdir(parents=True)
    pd.DataFrame({"timestamp": ["2026-12-26T03:00:00+00:00"], "temperature": [10.0]}).to_csv(
        mirror / "observations.csv", index=False)
    (mirror / "agent_state.json").write_text(json.dumps(
        {"updated_at": "2026-12-26 03:03:06", "forecast": {"temperature": 9.9},
         "target_time": "2026-12-27T03:00:00+00:00"}))

    def stale_live():
        return {"mode": "live", "state": {"updated_at": "2026-12-16 19:00:42"},
                "observations": pd.DataFrame(), "ledger": pd.DataFrame(),
                **{t: pd.DataFrame() for t in da.TABLES}}

    monkeypatch.setattr(da, "live_enabled", lambda: True)
    monkeypatch.setattr(da, "load_live", stale_live)

    app = run_app(monkeypatch, MIRROR_LOCAL_DIR=str(mirror))
    assert not app.exception
    assert any("older than the mirror" in i.value for i in app.info)
    assert any("2026-12-26 03:03:06" in m.value for m in app.markdown)