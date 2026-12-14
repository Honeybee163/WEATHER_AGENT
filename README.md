# 🌤️ AgentWeather

**24-hour forecasts of weather and air quality for one city (default: Lahore), made by an automated pipeline and four LangGraph agents.**

| | |
|---|---|
| **Predicts** | AQI · temperature · precipitation (mm) and rain probability · humidity · UV index · wind speed and direction |
| **Collects data** | every hour (GitHub Actions) from OpenWeather and AQICN |
| **Stores** | features, models and logs in Hopsworks, with a local fallback copy |
| **Shows** | forecasts, alerts, a news-style report, EDA, SHAP/LIME, drift and failed calls in a Streamlit dashboard |

Every external service has a fallback, so a failing API does not stop the system:

> **Hopsworks → local mirror** · **LLM → backup models → templates** · **Model Registry → model cache → naive forecast**

---

## 📌 Submission

| Item | Where |
|---|---|
| GitHub repository | this repository |
| Forecasting system | `BACKEND/` and `.github/workflows/` |
| Dashboard (public URL) | **`https://<your-app>.streamlit.app`** ← replace with your deployed URL |
| Report | [Report](#-report) at the end of this README |

## 📑 Contents

1. [How it works](#-how-it-works)
2. [Quick start](#-quick-start)
3. [Fallbacks](#-fallbacks)
4. [Requirements coverage](#-requirements-coverage)
5. [Project layout and tests](#-project-layout-and-tests)
6. [Troubleshooting](#-troubleshooting)
7. [Report](#-report)

---

## 🧭 How it works

```
 GitHub Actions
 ├─ hourly_pipeline.yml   every hour
 │    OpenWeather + AQICN → fuse and clean → local mirror + Hopsworks
 │    LangGraph: Forecast → Alert → Weather Report → Drift
 ├─ train.yml             daily, and when the Drift Agent asks
 │    SARIMAX / Random Forest / LSTM → champion rule → Model Registry
 └─ backfill.yml          once, same feature code for past dates

 Storage:   Hopsworks Feature Store · Model Registry · branch `data-mirror` (fallback copy)
 Dashboard: Streamlit  (Hopsworks → data-mirror → demo data, always marked)
```

### The four agents

All four are nodes of one LangGraph graph (`BACKEND/agents/workflow.py`) and share a state that survives between runs.

| Agent | What it does | When | If something fails |
|---|---|---|---|
| **Forecast** | Latest features + best model → 24-hour-ahead forecast for every metric, saved in the Forecast Ledger | hourly | cached model, then naive forecast (value of 24 h ago) |
| **Alert** | Fixed rules on all six metrics; texts for the general public, sensitive groups and outdoor workers | hourly | LLM chain, then templates |
| **Weather Report** | One news-style report from forecasts and alerts | daily (first run after 07:00 PKT) and after a new alert | LLM chain, then template |
| **Drift** | Data drift and model drift; alerts the team and starts an extra training run | daily | reference file, then oldest 70 % of the data |

---

## 🚀 Quick start

### 1. Secrets

GitHub → Settings → Secrets and variables → Actions:

`CITY_NAME` · `LATITUDE` · `LONGITUDE` · `OPENWEATHER_API_KEY` · `AQICN_API_TOKEN` · `HOPSWORKS_API_KEY` · `HOPSWORKS_PROJECT` · `GROQ_API_KEY`
Optional: `GROQ_MODEL` · `TEAM_WEBHOOK_URL`

Also set Settings → Actions → General → Workflow permissions to **Read and write**.
Never commit a `.env` file. `.env.example` lists every variable.

### 2. First run, in this order

1. Actions → **Historical backfill** → `days = 90`
2. Actions → **Training** → `reason = manual`
3. **Hourly ingestion and agents** now runs by itself every hour
4. Deploy the dashboard (step 3)

### 3. Deploy the dashboard

Streamlit Community Cloud → New app → this repository, branch `main`, main file `FRONTEND/app.py`. Add these secrets:

```toml
HOPSWORKS_API_KEY = "..."
HOPSWORKS_PROJECT = "..."
CITY_NAME = "Lahore"
GITHUB_REPOSITORY = "owner/repo"   # for the data-mirror fallback
# GITHUB_TOKEN = "..."             # only for a private repository
```

Then put the public URL in the Submission table above.

### Run locally

```bash
pip install -r requirements-train.txt
cp .env.example .env              # fill in the keys
cd BACKEND
python -m src.ingestion.backfill --days 90
python -m training.train_pipeline --reason manual
python -m src.ingestion.main
python -m agents.workflow --trigger daily
streamlit run ../FRONTEND/app.py
```

With `DISABLE_HOPSWORKS=1` everything runs on the local mirror and the model cache.

---

## 🛟 Fallbacks

| Component | Primary | Fallback | Last resort |
|---|---|---|---|
| Observations (write) | Hopsworks | local mirror, written **first**; missing hours are sent again by the next run | – |
| Observations (read) | Hopsworks + mirror | mirror alone | – |
| Log tables, Forecast Ledger | Hopsworks | local CSV copy | rows wait in `_pending/` and are sent by the next run |
| Agent state | Hopsworks | `mirror/agent_state.json` | – |
| Models | Model Registry | model cache (`actions/cache`) | naive forecast |
| Champion rule in training | registry scores | scores in the model cache | – |
| LLM text | main model | backup models | rule templates |
| Drift reference | `drift_reference.json` | oldest 70 % of the observations | – |
| Dashboard data | Hopsworks | branch `data-mirror` (real data) | demo data (marked) |
| Team alert | webhook (optional) | log file | GitHub issue |

The branch `data-mirror` is separate on purpose: an hourly commit on `main` would redeploy the dashboard every hour. If two workflows push at the same time, CSV files are merged line by line.

---

## ✅ Requirements coverage

| Requirement | Where | Status |
|---|---|---|
| Fetch OpenWeather + AQICN, fuse, time-align | `data_sources/`, `data_processing/merge_data.py` | ✅ |
| Documented imputation | `data_cleaning/cleaning.py` ([details](#imputation)) | ✅ |
| Time and derived features | `feature_engineering/f_engineering.py` | ✅ |
| Features and raw data in Hopsworks | `weather_features` and `weather_engineered_features` | ✅ |
| Pipeline every hour | `hourly_pipeline.yml` | ✅ restored |
| Backfill, 24 h targets, newest 24 h forecast-only | `src/ingestion/backfill.py` | ✅ |
| 3 model families, time split, naive baseline, RMSE/MAE/R² | SARIMAX, Random Forest, LSTM | ✅ |
| Replace model only when better | champion rule in `feature_store/model_registry.py` | ✅ |
| Training daily and on drift | `train.yml` | ✅ restored |
| Four agents, one graph, shared state | `agents/workflow.py` | ✅ |
| Fixed-rule alerts, three audiences | `agents/alert_agent.py` | ✅ |
| LLM with fallbacks | `monitoring/llm_client.py` | ✅ improved |
| Data and model drift, alert team, trigger training | `agents/drift_agent.py` | ✅ |
| Ledger, call log, failure log, drift log in the Feature Store | `monitoring/store.py` | ✅ |
| Dashboard with all components | `FRONTEND/app.py` | ✅ |
| EDA, SHAP, LIME | `notebooks/eda.ipynb`, `training/artifacts.py` | ✅ |

---

## 🗂️ Project layout and tests

```
.github/workflows/   hourly_pipeline · train · backfill · ci
scripts/             mirror_sync.sh (pull/push of the data-mirror branch)
BACKEND/
  data_sources/  data_processing/  data_cleaning/  feature_engineering/
  feature_store/     Hopsworks, model registry, mirror fallback, model cache
  models/            baseline, SARIMAX, Random Forest, LSTM
  training/          train pipeline, EDA/SHAP/LIME artifacts, retraining requests
  agents/            LangGraph workflow and the four agents
  monitoring/        log tables with fallback, LLM client
  reports/           agent performance report, LLM fault injection
  src/ingestion/     hourly ingestion, backfill
FRONTEND/            Streamlit dashboard
artifacts/           EDA, SHAP, LIME, model comparison (committed by training)
tests/
```

```bash
python -m pytest -q                  # 39 tests, no network and no keys needed
python -m reports.fault_injection    # LLM failure scenarios (run inside BACKEND/)
```

The tests cover a fake Hopsworks for the primary path, outage and recovery, the model cache, SARIMAX serving, and the dashboard in demo and mirror mode.

---

## 🔧 Troubleshooting

| Problem | What to do |
|---|---|
| No forecast on the dashboard | Run backfill and training once. Without a model the naive forecast is used and shown as such. |
| Hopsworks login fails | The run continues in fallback mode. See the `fallback_log` table and the *Failed Agent Calls* tab. Check the project name. |
| LLM calls always fail | Open the `llm_failure_log` table and read the `error` column (wrong key, wrong `GROQ_MODEL`, rate limit). The templates keep the system working. |
| Scheduled workflows stop | GitHub disables them after 60 days without repository activity. Re-enable under Actions. |
| Private repository | The dashboard needs `GITHUB_TOKEN` in its secrets to read the `data-mirror` branch. |

---

# 📝 Report

## 1. Data sources

| Source | Used for | Access |
|---|---|---|
| OpenWeather (current) | temperature, humidity, precipitation, wind speed and direction | hourly, API key |
| AQICN (current) | AQI, PM2.5, PM10, O3, NO2, SO2, CO | hourly, token |
| Open-Meteo archive + air quality | history for the backfill, UV index | no key |
| Open-Meteo forecast API (`past_days`) | the last ~8 days up to now (the archive is 5 days late) | no key |

The two live sources hold different variables, so they are fused into **one record per timestamp** and kept side by side as separate features. If one source is down, the hour is still stored with the other source's values. Live records arrive at a random minute and are aligned to a full-hour grid (the last record of the hour wins).

## 2. Imputation

<a id="imputation"></a>

| Variable | Strategy | Why |
|---|---|---|
| Temperature, humidity, wind speed | time interpolation, only for gaps of 3 h or less | smooth variables; longer gaps are not invented |
| Wind direction | circular interpolation (sin/cos) | 359° and 1° are neighbours |
| AQI and pollutants | forward fill only if the last real value is 1 h old or less | pollution changes fast |
| Precipitation, rain probability, UV | never invented | zero rain and zero UV are real values |
| Impossible values | marked missing (e.g. humidity outside 0–100 %) | sensor or API errors |
| Statistical outliers | reported (IQR rule), not removed | extremes are real |
| Long outages | rows stay empty and are left out of training | no fabricated history |

**Features:** hour, day, month, weekday, sin/cos of hour and month, 3 h rolling means, rates of change, rain flag, wind-direction sin/cos.
**Targets:** the exact value 24 hours later, matched by timestamp (so a gap cannot shift a target). The newest 24 hours have no target and are used for forecasting only.
The Forecast Agent uses the same function as training, so there is no training/serving skew.

## 3. Model choices and evaluation

| Family | Model | Notes |
|---|---|---|
| Statistical | SARIMAX (1,0,1)(1,1,0,24) | daily seasonality; tolerates missing hours |
| Classical ML | Random Forest (200 trees), rain-probability classifier, wind-direction sin/cos regressor | explained with SHAP and LIME |
| Deep learning | LSTM (64 units, dropout 0.2, 48 h input, early stopping) | multi-output |

* **Split:** time-based 70 % train / 15 % validation / 15 % test, no shuffling.
* **Baseline:** the naive forecast, the value of 24 hours ago.
* **Metrics:** RMSE, MAE and R² per metric and model.
* **Champion rule:** the best validation MAE per metric replaces the registered model only if it is at least 1 % better.

<details>
<summary><b>Offline verification on synthetic data</b> (not real Lahore results)</summary>

The pipeline was run end to end on 90 days of synthetic data (seasonal cycles, noise, API outages, sensor gaps):

| Metric | Selected model | MAE | R² | MAE gain vs naive |
|---|---|---|---|---|
| Temperature | SARIMAX | 1.04 | 0.91 | 9.1 % |
| Humidity | Random Forest | 5.99 | 0.52 | 21.1 % |
| Precipitation | SARIMAX | 0.57 | −0.67 | −7.3 % (no model beats the baseline) |
| UV index | SARIMAX | 0.0005 | 1.00 | 95 % (synthetic UV is a perfect curve) |
| AQI | Random Forest | 19.2 | 0.48 | 18.9 % |
| Wind speed | Random Forest | 0.78 | −0.01 | 30.1 % |
| Rain probability | Random Forest | 25.6 | −0.06 | 29.1 % |
| Wind direction (°) | Random Forest | 31.4 | −0.01 | 18.6 % |

Precipitation is the weakest metric by nature (rare and bursty). The dashboard shows `beats_naive = False` instead of hiding it.

</details>

## 4. Issues found and fixes

<details open>
<summary><b>16 issues</b> found by auditing, running and testing the project</summary>

| # | Issue | Fix |
|---|---|---|
| 1 | `.github/workflows/` was deleted, so no hourly ingestion or training | all workflows restored and extended |
| 2 | SARIMAX model files were about **509 MB each**; registry upload failed and training was marked `failed` | only settings and parameters are saved (**about 8 KB**) |
| 3 | SARIMAX was validated on 1–24 h horizons but served at exactly +24 h | validation is now exactly 24 h ahead |
| 4 | SARIMAX serving needed 24 real hours and fell back to naive | parameters are applied to a recent window; missing hours are allowed |
| 5 | The weather archive is 5 days late | the last days come from the forecast API (`past_days`) |
| 6 | Hopsworks down made ingestion, forecast, drift, training and dashboard fail | mirror, pending files and model cache |
| 7 | A registry error looked like "no champion" | only "not found" means no champion |
| 8 | Drift reference path in the workflow was wrong | path candidates and a fallback reference |
| 9 | Engineered features and targets were not in the Feature Store | new group `weather_engineered_features` |
| 10 | One LLM model, one retry | main model, backup models, templates |
| 11 | Report history, drift events and ledger had no fallback | unified in `store.py` |
| 12 | Pending rows of a table were only retried when that table got new rows | `flush()` retries all pending tables |
| 13 | `.env` with real keys was inside the zip | removed; **rotate the keys** |
| 14 | Tests wrote into the real log file | tests use a temporary log |
| 15 | Team alert only went to a file or webhook | also opens a GitHub issue |
| 16 | EDA notebook read a file that no longer exists | reads the mirror file |

</details>

> 🔐 **Security:** the original zip contained a `.env` file with real keys (Groq, OpenWeather, AQICN, Hopsworks). Treat them as exposed: create new keys and update the GitHub and Streamlit secrets.

**Not verifiable offline:** the real OpenWeather, AQICN, Open-Meteo, Groq and Hopsworks calls. The Hopsworks path is tested with a fake that has the same method names.

## 5. Agent performance

### Alert quality

Fixed rules check all six metrics:

| Metric | Alert | Rule |
|---|---|---|
| AQI | Poor for sensitive groups / Unhealthy / Hazardous | > 100 / > 150 / > 300 |
| Temperature | Extreme heat / Cold wave | > 40 °C / < 5 °C |
| UV index | High / Extreme | ≥ 8 / ≥ 11 |
| Precipitation | Rain expected / Heavy rain | ≥ 0.5 / ≥ 7.6 mm per hour |
| Rain probability | Rain likely | ≥ 70 % |
| Humidity | High / Very dry | > 85 % / < 20 % |
| Wind | Strong winds / Gale | ≥ 10.8 / ≥ 17.2 m/s |

Only the highest level of a metric fires. Every alert has three texts (public, sensitive groups, outdoor workers).
**Quality is measured against reality:** the rules are applied to the forecasts in the ledger and to what was observed 24 hours later. *Precision* is the share of alerts that really happened, *recall* is the share of real hazards that were announced. Live numbers are in [section 6](#6-live-results-generated).

### Drift detection

| Check | Method | Threshold |
|---|---|---|
| Data drift | PSI (10 bins) and KS test, last 7 days vs training data, 8 features | feature drifted if PSI ≥ 0.25 **and** KS p < 0.05; data drift if at least 2 features drifted |
| Model drift | MAE of the last 7 days of ledger forecasts vs validation MAE | recent MAE > 2 × validation MAE |
| Action | log in `drift_log`, alert the team (log, webhook, GitHub issue), create a retraining request, start `train.yml` | – |

One open request at a time: a drifting system does not start a training run every day.

### LLM call failures (fault injection)

`python -m reports.fault_injection` replaces the LLM with a fake client that fails in real-life ways (both agents, one run each):

| Scenario | Alert texts by | Report by | Calls | Failed | Valid output |
|---|---|---|---|---|---|
| LLM healthy | llm | llm | 2 | 0 | ✅ |
| Main model overloaded (503), backup answers | llm | llm | 4 | 2 | ✅ |
| Rate limit (429) on every model | template | template | 6 | 6 | ✅ |
| Timeout on every model | template | template | 6 | 6 | ✅ |
| Answer is not JSON | template | template | 6 | 6 | ✅ |
| LLM invents a number | llm + template | template | 4 | 3 | ✅ |
| API key missing | template | template | 2 | 2 | ✅ |

Every scenario ends with valid alerts and a complete report. Prompt, response, latency and status of every call are in `agent_call_log`; failed calls are also in `llm_failure_log` with the fallback that was used. Numbers in LLM texts that are not in the forecast are rejected and replaced by the template.

<details>
<summary><b>Fallback verification</b> (tests)</summary>

| Scenario | Test | Result |
|---|---|---|
| Hopsworks login fails during ingestion | `test_ingestion_survives_hopsworks_outage` | run succeeds, row in mirror |
| Outage, then recovery | `test_outage_then_recovery_sends_the_missing_hours` | Hopsworks gets all missing hours |
| Insert fails, then works | `test_failed_flush_keeps_rows_and_next_flush_sends_them` | no rows lost, no duplicates |
| No Hopsworks, no models | `test_forecast_agent_runs_without_hopsworks_and_models` | naive forecasts, ledger written |
| Registry down, model cached | `test_forecast_uses_cached_model_when_registry_is_down` | cached model used |
| Registry down during training | `test_local_champion_rule_when_registry_is_down` | champion rule runs on the cache |
| Registry up | `test_registry_champion_rule_with_hopsworks_up` | register, keep or replace |
| Concurrent workflow pushes | local git remote | rows of both runs kept |
| Dashboard without Hopsworks | `test_mirror_mode_shows_real_mirror_data` | mirror data shown with a banner |

</details>

## 6. Live results (generated)

Rewritten by the training workflow (`python -m reports.build_report`) from the Feature Store, or from the mirror when Hopsworks is down.

**Reading this snapshot:** about 95 % of LLM calls failed, so almost every alert text and report was written by the templates, which is why the output stayed valid. The drift agent failed in 10 of 11 runs. Both points are listed under [Limitations](#7-limitations-and-next-steps).

<!-- AGENT_PERFORMANCE:START -->
### Agent performance
_Generated 2026-12-14 09:31 UTC from the Hopsworks Feature Store_

#### LLM calls and failures
| agent                |   calls |   failed |   avg_latency_s |   p95_latency_s |   failure_rate_% |
|:---------------------|--------:|---------:|----------------:|----------------:|-----------------:|
| alert_agent          |      40 |       36 |            0.43 |            2.32 |             90   |
| weather_report_agent |      24 |       21 |            0.64 |            3.78 |             87.5 |

Failures by type and what happened next:

| agent                | error_type   | fallback        |   count |
|:---------------------|:-------------|:----------------|--------:|
| alert_agent          | error        | retry           |      15 |
| alert_agent          | error        | rule templates  |      15 |
| weather_report_agent | error        | python template |       8 |
| weather_report_agent | error        | retry           |       8 |

Calls that ended in the template fallback: 23 (every one produced a valid alert or report).

#### Agent runs
| agent    | status   |   runs |
|:---------|:---------|-------:|
| alert    | ok       |     25 |
| drift    | failed   |     10 |
| drift    | ok       |      3 |
| forecast | ok       |     25 |
| report   | ok       |     15 |

#### Alert quality
| alert                         |   alerts_issued |   correct |   missed |   precision_% |   recall_% |
|:------------------------------|----------------:|----------:|---------:|--------------:|-----------:|
| High Humidity                 |               3 |         2 |        0 |          66.7 |        100 |
| Poor Air For Sensitive Groups |               0 |         0 |        1 |         nan   |          0 |
| Unhealthy AQI                 |              13 |        13 |        0 |         100   |        100 |

_Precision = share of issued alerts that really happened 24 hours later, recall = share of real hazards that were announced._

#### Drift detection
| event_time                | metric      | drift_type   |    score |   threshold | action_taken                                                                                                            | detail                                       |
|:--------------------------|:------------|:-------------|---------:|------------:|:------------------------------------------------------------------------------------------------------------------------|:---------------------------------------------|
| 2026-12-13 13:33:11+00:00 | temperature | data         | 8.28352  |        0.25 | team alert sent; retraining: request retrain-20261213133313-caab02 created, training workflow started on GitHub Actions | PSI; mean 27.97 (training) -> 14.22 (live)   |
| 2026-12-13 13:33:11+00:00 | humidity    | data         | 0.365938 |        0.25 | team alert sent; retraining: request retrain-20261213133313-caab02 created, training workflow started on GitHub Actions | PSI; mean 70.60 (training) -> 79.19 (live)   |
| 2026-12-13 13:33:11+00:00 | uv_index    | data         | 0.920467 |        0.25 | team alert sent; retraining: request retrain-20261213133313-caab02 created, training workflow started on GitHub Actions | PSI; mean 1.36 (training) -> 0.47 (live)     |
| 2026-12-13 13:33:11+00:00 | AQI         | data         | 1.08809  |        0.25 | team alert sent; retraining: request retrain-20261213133313-caab02 created, training workflow started on GitHub Actions | PSI; mean 158.79 (training) -> 157.02 (live) |
| 2026-12-13 13:33:11+00:00 | wind_speed  | data         | 0.344404 |        0.25 | team alert sent; retraining: request retrain-20261213133313-caab02 created, training workflow started on GitHub Actions | PSI; mean 1.36 (training) -> 1.43 (live)     |
| 2026-12-13 13:33:11+00:00 | PM2.5       | data         | 0.515255 |        0.25 | team alert sent; retraining: request retrain-20261213133313-caab02 created, training workflow started on GitHub Actions | PSI; mean 153.08 (training) -> 157.38 (live) |
| 2026-12-13 13:33:11+00:00 | PM10        | data         | 0.964614 |        0.25 | team alert sent; retraining: request retrain-20261213133313-caab02 created, training workflow started on GitHub Actions | PSI; mean 64.72 (training) -> 61.19 (live)   |
| 2026-12-14 05:09:09+00:00 | temperature | data         | 8.28352  |        0.25 | team alert sent; retraining: request retrain-20261214050911-abca80 created, training workflow started on GitHub Actions | PSI; mean 27.97 (training) -> 14.37 (live)   |
| 2026-12-14 05:09:09+00:00 | humidity    | data         | 0.333089 |        0.25 | team alert sent; retraining: request retrain-20261214050911-abca80 created, training workflow started on GitHub Actions | PSI; mean 70.60 (training) -> 78.84 (live)   |
| 2026-12-14 05:09:09+00:00 | uv_index    | data         | 0.911805 |        0.25 | team alert sent; retraining: request retrain-20261214050911-abca80 created, training workflow started on GitHub Actions | PSI; mean 1.36 (training) -> 0.50 (live)     |
| 2026-12-14 05:09:09+00:00 | AQI         | data         | 0.50266  |        0.25 | team alert sent; retraining: request retrain-20261214050911-abca80 created, training workflow started on GitHub Actions | PSI; mean 158.79 (training) -> 156.66 (live) |
| 2026-12-14 05:09:09+00:00 | wind_speed  | data         | 0.300068 |        0.25 | team alert sent; retraining: request retrain-20261214050911-abca80 created, training workflow started on GitHub Actions | PSI; mean 1.36 (training) -> 1.40 (live)     |
| 2026-12-14 05:09:09+00:00 | PM2.5       | data         | 0.395114 |        0.25 | team alert sent; retraining: request retrain-20261214050911-abca80 created, training workflow started on GitHub Actions | PSI; mean 153.08 (training) -> 157.06 (live) |
| 2026-12-14 05:09:09+00:00 | PM10        | data         | 0.877643 |        0.25 | team alert sent; retraining: request retrain-20261214050911-abca80 created, training workflow started on GitHub Actions | PSI; mean 64.72 (training) -> 61.73 (live)   |

Checks made: 32, drifted: 14

Retraining requests by status:

| status   |   count |
|:---------|--------:|
| done     |       1 |

#### Fallbacks used (Hopsworks / models / LLM)
_no fallback was needed so far_

#### Models (latest training)
| metric           | model         |    MAE |   RMSE |     R2 |   MAE_vs_naive_% | beats_naive   |
|:-----------------|:--------------|-------:|-------:|-------:|-----------------:|:--------------|
| temperature      | sarimax       |  0.661 |  0.86  |  0.957 |           -5.318 | False         |
| humidity         | random_forest |  4.002 |  5.024 |  0.883 |            7.013 | True          |
| precipitation    | sarimax       |  0.002 |  0.019 | -0.509 |            0     | True          |
| uv_index         | sarimax       |  0.091 |  0.204 |  0.972 |           -9.95  | False         |
| AQI              | lstm          | 24.431 | 30.926 |  0.248 |           18.719 | True          |
| wind_speed       | lstm          |  0.453 |  0.588 |  0.002 |           31.451 | True          |
| rain_probability | random_forest |  5.373 |  8.751 | -0.7   |            8.01  | True          |
| wind_direction   | random_forest | 54.038 | 70.801 |  0.064 |            6.539 | True          |

Last training runs:

| started_at                       | trigger   |   rows |   duration_seconds | status   |
|:---------------------------------|:----------|-------:|-------------------:|:---------|
| 2026-12-12 10:56:20.682774+00:00 | daily     |   2627 |              116   | failed   |
| 2026-12-12 14:58:11.214914+00:00 | manual    |   2966 |              191.7 | failed   |
| 2026-12-12 16:25:46.941361+00:00 | manual    |   2967 |              223   | ok       |
| 2026-12-13 09:03:04.625390+00:00 | daily     |   2970 |              175   | ok       |
| 2026-12-14 05:10:27.538199+00:00 | drift     |   2974 |              175.5 | ok       |

<!-- AGENT_PERFORMANCE:END -->

## 7. Limitations and next steps

* **LLM failure rate is high (about 95 %) in the live snapshot.** The error type is only logged as `error`, so the cause is not yet classified. Read the `error` column of `llm_failure_log` (likely a wrong key or model name) and fix it; the templates keep the system working meanwhile.
* **The drift agent failed in 10 of 11 runs.** The `drift_status` and `drift_error` fields in the agent state show why.
* Temperature and UV index currently do not beat the naive baseline (negative gain). More history should help.
* Rain and wind need more than 90 days of history to beat the baseline clearly.
* Alert precision and recall need a few more days of live forecasts to be meaningful.
* Seasonal change triggers data drift in the first months; more history reduces this.
* The hourly cron can start a few minutes late; the pipeline takes the last record of each hour.