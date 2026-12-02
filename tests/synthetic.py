"""Synthetic Lahore-like observations for the offline tests and the demo."""

import numpy as np
import pandas as pd


def make_observations(days=100, seed=7, irregular_tail_days=10, end=None):

    rng = np.random.default_rng(seed)

    end = pd.Timestamp(end or "2026-11-25 12:00", tz="UTC").floor("h")

    hours = pd.date_range(end=end, periods=days * 24, freq="1h")

    t = np.arange(len(hours))
    hour = hours.hour.to_numpy()
    day_of_year = hours.dayofyear.to_numpy()

    # Daily and seasonal pattern (cooling from September to December)
    season = 28 - 0.12 * (t / 24)
    daily = 6 * np.sin(2 * np.pi * (hour - 9) / 24)

    temperature = season + daily + rng.normal(0, 1.0, len(t))

    humidity = np.clip(
        65 - 1.8 * daily + 0.15 * (t / 24) + rng.normal(0, 5, len(t)), 8, 100
    )

    # Rain: a few wet spells
    wet = (rng.random(len(t)) < 0.02).astype(float)
    spells = np.convolve(wet, np.ones(6), mode="same") > 0
    precipitation = np.where(spells, rng.gamma(1.5, 1.2, len(t)), 0.0)
    humidity = np.where(spells, np.clip(humidity + 15, 0, 100), humidity)

    uv = np.clip(9 * np.sin(np.pi * (hour - 6) / 12), 0, None) * (
        1 - 0.004 * (t / 24)
    )
    uv = np.where((hour < 6) | (hour > 18), 0, uv)

    wind_speed = np.clip(2.5 + rng.gamma(2, 0.7, len(t)), 0, 25)

    wind_direction = (
        270 + 40 * np.sin(2 * np.pi * t / (24 * 5)) + rng.normal(0, 25, len(t))
    ) % 360

    # Pollution rises in winter and at night
    aqi = np.clip(
        110 + 1.4 * (t / 24) + 35 * np.cos(2 * np.pi * (hour - 4) / 24)
        + rng.normal(0, 18, len(t)) - 40 * spells,
        15, 480
    )

    df = pd.DataFrame({
        "timestamp": hours,
        "temperature": temperature,
        "humidity": humidity,
        "precipitation": precipitation,
        "rain_probability": np.nan,
        "uv_index": uv,
        "wind_speed": wind_speed,
        "wind_direction": wind_direction,
        "AQI": aqi,
        "PM2.5": aqi * 0.9 + rng.normal(0, 8, len(t)),
        "PM10": aqi * 0.6 + rng.normal(0, 6, len(t)),
        "O3": np.clip(25 + 20 * np.sin(np.pi * (hour - 6) / 12), 0, None),
        "NO2": np.clip(18 + rng.normal(0, 4, len(t)), 0, None),
        "SO2": np.clip(4 + rng.normal(0, 1, len(t)), 0, None),
        "CO": np.clip(5 + rng.normal(0, 1, len(t)), 0, None),
    })

    # API downtime: random missing hours and one long outage
    keep = rng.random(len(df)) > 0.015
    df = df[keep].reset_index(drop=True)

    outage = (df["timestamp"] > end - pd.Timedelta(days=40)) & (
        df["timestamp"] < end - pd.Timedelta(days=40) + pd.Timedelta(hours=9)
    )
    df = df[~outage].reset_index(drop=True)

    # Sensor gaps in the air quality data
    gap = rng.random(len(df)) < 0.03
    df.loc[gap, ["AQI", "PM2.5", "PM10"]] = np.nan

    # The newest days are live records at a random minute
    live = df["timestamp"] > end - pd.Timedelta(days=irregular_tail_days)

    minutes = pd.to_timedelta(rng.integers(0, 40, live.sum()), unit="m")

    df.loc[live, "timestamp"] = df.loc[live, "timestamp"] + minutes

    df.loc[live, "rain_probability"] = rng.uniform(0, 100, live.sum())

    return df.sort_values("timestamp").reset_index(drop=True)
