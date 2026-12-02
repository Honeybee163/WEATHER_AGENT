import numpy as np
import pandas as pd

from synthetic import make_observations
from feature_engineering.f_engineering import build_feature_frame


def test_hourly_grid_and_no_target_leak():
    obs = make_observations(days=30)
    df = build_feature_frame(obs, with_targets=True)

    # One row per full hour, no duplicates
    assert (df["timestamp"].dt.minute == 0).all()
    assert df["timestamp"].is_unique

    # Target = value exactly 24 hours later
    by_time = df.set_index("timestamp")
    row = by_time.dropna(subset=["target_temperature"]).iloc[50]
    later = by_time.loc[row.name + pd.Timedelta(hours=24), "temperature"]
    assert np.isclose(row["target_temperature"], later)

    # The newest 24 hours have no target (they are for forecasting only)
    assert df["target_temperature"].tail(24).isna().all()


def test_feature_frame_without_targets_has_no_target_columns():
    df = build_feature_frame(make_observations(days=10), with_targets=False)
    assert not [c for c in df.columns if c.startswith("target_")]
    assert {"hour", "month", "temperature_rolling_3h",
            "rain_flag", "wind_dir_sin"} <= set(df.columns)


def test_short_gaps_are_imputed_long_gaps_are_not_invented():
    obs = make_observations(days=60)
    df = build_feature_frame(obs, with_targets=False)
    # 9 hour outage: those hours must not be invented
    gaps = df["timestamp"].diff().dropna()
    assert gaps.max() >= pd.Timedelta(hours=9)
    assert df["temperature"].notna().all()


def test_rain_probability_target_is_zero_or_hundred():
    df = build_feature_frame(make_observations(days=40), with_targets=True)
    assert set(df["target_rain_probability"].dropna().unique()) <= {0.0, 100.0}
