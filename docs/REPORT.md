# AgentWeather - Project Report

> Numbers about agent performance are produced from the logs by `python -m reports.build_report` (`docs/agent_performance.md`). Run it after the system has been live for some days and paste/attach the result in section 6. Model metrics are in `artifacts/model_comparison.csv` and on the dashboard.

## 1. Data sources

| Source | Used for | How |
|---|---|---|
| OpenWeather (current weather + 5-day forecast endpoint) | temperature, humidity, precipitation, UV index, wind speed and direction, probability of rain (`pop`) | hourly |
| AQICN | AQI and pollutants (PM2.5, PM10, O3, NO2, SO2, CO) | hourly |
| Open-Meteo archive | 90 days of history for the backfill (the archive is about 5 days behind, the live records fill that gap over time) | once |

**Fusion.** The sources are complementary (weather from OpenWeather, air quality from AQICN), so each field has one source (source priority). The two records are time-aligned with `merge_asof` and saved as one record per timestamp; the live record is then put on the full hour. If one API is down, the hour is still saved with the data of the other source.

## 2. Missing values (imputation strategy)

Applied by `clean_dataframe()` in training **and** in forecasting, so the models always see data prepared in the same way.

1. Values outside physical limits become missing (for example humidity above 100).
2. Temperature, humidity and wind speed: time interpolation, only when the real values before and after the gap are **at most 3 hours apart**.
3. Wind direction: circular interpolation (through sine and cosine, so 359° and 1° are not averaged to 180°), same 3-hour limit.
4. AQI and pollutants: forward fill for **at most 1 hour** (AQICN updates slowly), no interpolation.
5. Rain, rain probability and UV are **not invented** when the source does not provide them.
6. Hours that are still empty after this (long outages) are dropped; targets near such a gap are missing and are not used for training.

## 3. Features and targets

Hour, day, month, day of week, cyclic hour and month (sine/cosine), 3-hour rolling means, rate of change to the previous record (only when the records are at most 3 hours apart), wind direction as sine and cosine, rain flag (>= 0.1 mm). Targets are the observed value exactly 24 hours later (`shift`). The newest 24 hours have no target and are used for forecasting only. Rows are split by time (70 % train / 15 % validation / 15 % test), never shuffled.

## 4. Model choices

| Family | Model | Why |
|---|---|---|
| Naive baseline | value 24 h before the forecast time | every model must beat it |
| Statistical | SARIMAX (24 h seasonality) | daily cycle of temperature, humidity, UV |
| Classical ML | Random Forest | non-linear links between pollution, wind and weather; gives SHAP |
| Deep learning | LSTM (48 h window) | sequence patterns |
| Rain probability | Random Forest classifier, probability in % | a probability, not a mm value; judged by RMSE (Brier) because MAE favours hard 0/100 guesses |
| Wind direction | Random Forest on sine/cosine, converted to degrees | an angle cannot be averaged; error is the shortest angle |

The best model of each metric by validation MAE is registered in the Hopsworks Model Registry. A registered model is replaced only when the new model is better by at least 1 % **and** beats the naive baseline. Explanations: SHAP (Random Forest, all metrics), LIME (newest forecast of each metric).

## 5. Issues and fixes (found while completing the project)

| Issue | Fix |
|---|---|
| `drift_agent.py` imported `src.agents...` / `src.models...` that did not exist, so the whole LangGraph workflow crashed at import | imports corrected, `training/retraining_requests.py` written |
| `.gitignore` ignored the source folder `BACKEND/data_sources/` | line removed |
| Live records come at a random minute, so the exact "+24 h" target lookup was empty for all live data | `to_hourly_grid()` puts every record on the full hour before features and targets are made |
| Agent state was a local file, lost on every GitHub runner | state is saved in the feature group `agent_state` |
| Training read local CSV files, not the Feature Store | `training/train_pipeline.py` reads the Feature Store and uses the same `build_feature_frame()` as the Forecast Agent |
| Rain probability and wind direction were not forecast | `models/extra_models.py` |
| One API down lost the whole hour | partial records are saved and imputed later |
| Alerts had one text for everybody and ignored rain probability | three audiences, all metrics, `agents/alert_agent.py` |
| No agent call log, failure log or per-metric drift log | `monitoring/` package, every LLM call and failure is logged with the fallback used |
| Drift reference came from a local training CSV (missing on a runner) | training writes `artifacts/drift_reference.json` |
| The training workflow, drift-triggered training and dashboard were missing | `train.yml` (daily + `workflow_dispatch` from the Drift Agent), `FRONTEND/app.py` |
| `.env` with real keys was inside the zip that was shared | keys must be rotated, `.env` stays out of git |

**Known limitations.** (a) The champion rule compares the validation score stored with the registered model, which was measured on an older validation window. (b) SHAP is computed for the Random Forest of each metric, also when SARIMAX or LSTM is the registered model. (c) The forecast is one value at +24 h per metric, not an hourly path. (d) AQICN data can be a few hours old; it is used as the current value.

## 6. Agent performance

Paste `docs/agent_performance.md` here after some days of operation: LLM call failure rate and latency per agent, failures by type and fallback, alert precision and recall (alert rules applied to forecasts and to what really happened 24 h later), drift checks and events, retraining requests.
