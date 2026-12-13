# AgentWeather

24-hour forecasts of **six weather and air-quality metrics** for one city
(default: Lahore): **AQI, temperature, precipitation (mm) and rain probability,
humidity, UV index, wind (speed and direction)**. The system is a serverless
pipeline: GitHub Actions collects data every hour, Hopsworks stores features,
models and logs, four LangGraph agents forecast, warn, report and watch for
drift, and a Streamlit dashboard shows everything.

Every external service has a fallback, so a failing API does not stop the
system: **Hopsworks → local mirror**, **LLM → backup models → templates**,
**Model Registry → model cache → naive forecast**.

## Submission

| Item | Where |
|---|---|
| GitHub repository | this repository (submit its URL only) |
| Forecasting system | `BACKEND/` + `.github/workflows/` (hourly ingestion, daily training, drift-triggered training) |
| Dashboard (public URL) | **`https://<your-app>.streamlit.app`** ← put the URL of your deployed app here, see [Deploy the dashboard](#5-deploy-the-dashboard) |
| Report | [Report](#report) at the end of this README (data sources, imputation, model choices, issues and fixes, agent performance, alert quality, drift detection, LLM call failures) |

---

## 1. Architecture

```
                    GitHub Actions
 ┌───────────────────────────────────────────────────────────────────┐
 │ hourly_pipeline.yml (every hour)                                   │
 │   OpenWeather + AQICN ──► fuse / clean ──► ingestion               │
 │                                   │                                │
 │                                   ├──► local mirror  (always)      │
 │                                   └──► Hopsworks Feature Store     │
 │   LangGraph:  Forecast ─► Alert ─► Weather Report ─► Drift         │
 │   (state shared between runs)                                      │
 │ train.yml (daily + when Drift Agent asks)                          │
 │   features+targets ─► SARIMAX / Random Forest / LSTM ─► champion   │
 │   rule ─► Hopsworks Model Registry (+ model cache)                 │
 │ backfill.yml (once) ─► same feature code for past dates            │
 └───────────────────────────────────────────────────────────────────┘
          │                         │                         │
   Hopsworks Feature Store    Hopsworks Model Registry   branch `data-mirror`
   weather_features           one model per metric       (fallback copy of the
   weather_engineered_features                            observations, logs,
   forecast_ledger, logs ...                              agent state)
          └──────────────┬──────────┴─────────────────────────┘
                   Streamlit dashboard
        (Hopsworks → data-mirror → demo data, always marked)
```

### The four agents (one LangGraph graph, `BACKEND/agents/workflow.py`)

| Agent | Job | Runs | Fallback |
|---|---|---|---|
| Forecast | Latest features + best model → 24-hour forecast for 8 outputs (6 metrics; precipitation also as rain probability, wind as speed and direction). Saved in the Forecast Ledger | hourly, after ingestion | model cache → naive forecast (value 24 h ago) per metric |
| Alert | Fixed rules on all six metrics; texts for the general public, sensitive groups and outdoor workers | hourly | LLM chain → rule templates |
| Weather Report | One news-style report from forecasts and alerts | daily (first run after 07:00 PKT) and after a new alert | LLM chain → Python template |
| Drift | Data drift (live vs training features) and model drift (recent error vs validation error); alerts the team and starts an extra training run | daily | reference file → oldest 70 % of the data; registry → model cache |

The agents share one state (`agent_state` feature group, local copy in the
mirror) that survives between runs. Every run is logged in `agent_run_log`.

---

## 2. Requirements coverage

| Requirement | Implementation | Status |
|---|---|---|
| Fetch OpenWeather + AQICN, fuse and time-align | `data_sources/`, `data_processing/merge_data.py` (one record per timestamp, sources kept side by side, hourly grid in `feature_engineering/`) | done |
| Documented imputation | `data_cleaning/cleaning.py`, see [Imputation](#imputation) | done |
| Time + derived features | hour, day, month, weekday, sin/cos, rolling 3 h means, rates of change, rain flag, wind sin/cos | done |
| Features and raw observations in Hopsworks | `weather_features` (raw) + `weather_engineered_features` (features and 24 h targets) | done (engineered group added) |
| Pipeline every hour | `hourly_pipeline.yml` | restored (was missing from the working tree) |
| Historical backfill, 24 h targets, newest 24 h forecast-only | `src/ingestion/backfill.py` + `build_feature_frame` | done; the 5-day archive gap is closed |
| ≥ 3 model families, time split, naive baseline, RMSE/MAE/R² | SARIMAX, Random Forest (+ extra models), LSTM; 70/15/15 time split | done |
| Model Registry, replace only when better | champion rule (≥ 1 % lower MAE) in `feature_store/model_registry.py` | done |
| Training daily and on drift | `train.yml` (cron + `workflow_dispatch` from the Drift Agent) | restored |
| Four agents in one LangGraph graph, shared state | `agents/workflow.py`, `agents/shared_state.py` | done |
| Fixed-rule alerts for all six metrics, three audiences | `agents/alert_agent.py` | done |
| LLM with proper fallbacks | `monitoring/llm_client.py` (model chain → templates) | improved |
| Data and model drift, alert team, trigger training | `agents/drift_agent.py` (+ GitHub issue as team alert) | done |
| Forecast Ledger, agent call log, failure log, drift log in the Feature Store | `monitoring/store.py` | done, with Hopsworks fallback |
| Dashboard: forecasts, report, agent panel, EDA, SHAP/LIME, drift, failed calls | `FRONTEND/app.py` | done |
| EDA before modelling | `BACKEND/notebooks/eda.ipynb`, `eda.json` in the dashboard | done |
| Explainability | SHAP (Random Forest) and LIME | done |

---

## 3. Fallbacks (what happens when something fails)

| Component | Primary | Fallback 1 | Fallback 2 | Logged in |
|---|---|---|---|---|
| Observations (write) | Hopsworks feature group | local mirror (written **first**); the missing hours are sent again by the next run (`unsynced_since.txt`) | – | `fallback_log` |
| Observations (read) | Hopsworks + mirror combined | mirror alone | – | `fallback_log` |
| Log tables, forecast ledger | Hopsworks | local CSV copy | rows wait in `_pending/` and are sent by the next `flush()` (also when that run adds no rows) | `fallback_log` |
| Agent state | Hopsworks `agent_state` | `mirror/agent_state.json` | – | – |
| Models | Model Registry champion | model cache (`models/cache`, kept by `actions/cache`) | naive forecast (value 24 h ago) | `fallback_log`, state `fallback_metrics` |
| Champion rule in training | registry champion scores | scores in the model cache | – | `training_runs.decisions_json` (`stored_in`) |
| LLM text | main model (`GROQ_MODEL`) | backup models (`GROQ_FALLBACK_MODELS`) | rule templates | `agent_call_log`, `llm_failure_log` |
| Drift reference | `artifacts/drift_reference.json` | oldest 70 % of the observations | – | `fallback_log` |
| Dashboard data | Hopsworks | GitHub branch `data-mirror` (real data) | demo data (marked) | banner on the page |
| Team alert | webhook (optional) | `team_alerts.log` | GitHub issue | `drift_log` |

The branch `data-mirror` is a separate branch on purpose: an hourly commit on
`main` would redeploy the dashboard every hour. Two workflows can push at the
same time: CSV files are merged line by line (`merge=union`).

---

## 4. Setup

### Secrets (GitHub → Settings → Secrets and variables → Actions)

`CITY_NAME`, `LATITUDE`, `LONGITUDE`, `OPENWEATHER_API_KEY`, `AQICN_API_TOKEN`,
`HOPSWORKS_API_KEY`, `HOPSWORKS_PROJECT`, `GROQ_API_KEY`; optional
`GROQ_MODEL`, `TEAM_WEBHOOK_URL`. (`GITHUB_TOKEN` is provided by GitHub.)
Never commit a `.env` file; `.env.example` lists every variable.

### First run (in this order)

1. Actions → **Historical backfill** → run with `days = 90` (more history, better models).
2. Actions → **Training** → run once (`reason = manual`). It needs several minutes (longer with the LSTM).
3. The **Hourly ingestion and agents** workflow now runs by itself every hour.
4. Deploy the dashboard (next section).

### Local run

```bash
pip install -r requirements-train.txt
cp .env.example .env          # fill in the keys
cd BACKEND
python -m src.ingestion.backfill --days 90
python -m training.train_pipeline --reason manual
python -m src.ingestion.main
python -m agents.workflow --trigger daily
streamlit run ../FRONTEND/app.py
```

Without Hopsworks keys (or with `DISABLE_HOPSWORKS=1`) everything runs on the
local mirror (`BACKEND/data/mirror`) and the model cache.

## 5. Deploy the dashboard

Streamlit Community Cloud → New app → this repository, branch `main`, main file
`FRONTEND/app.py`, requirements `FRONTEND/requirements.txt`. Secrets
(App → Settings → Secrets):

```toml
HOPSWORKS_API_KEY = "..."
HOPSWORKS_PROJECT = "..."
CITY_NAME = "Lahore"
GITHUB_REPOSITORY = "owner/repo"   # for the data-mirror fallback
# GITHUB_TOKEN = "..."             # only when the repository is private
```

Put the public URL in the table at the top of this README.
EDA and SHAP/LIME come from `artifacts/`, which the training workflow commits.

## 6. Tests

```bash
pip install -r requirements-train.txt
python -m pytest -q          # 39 tests, no network, no keys needed
python -m reports.fault_injection     # LLM failure scenarios (run in BACKEND/)
```

The tests include a fake Hopsworks (Feature Store and Model Registry) for the
primary path, outage and recovery scenarios, the model cache, SARIMAX serving,
and the dashboard in demo and mirror mode.

## 7. Repository layout

```
.github/workflows/   hourly_pipeline, train, backfill, ci
scripts/mirror_sync.sh  pull/push of the data-mirror branch
BACKEND/
  data_sources/ data_processing/ data_cleaning/ feature_engineering/
  feature_store/     hopsworks_feature_store, model_registry, fallback (mirror), model_cache
  models/            baseline, sarimax, random_forest, lstm, extra_models, model_comparison
  training/          train_pipeline, artifacts (EDA, drift reference, LIME), retraining_requests
  agents/            workflow (LangGraph), forecast / alert / weather_report / drift agents
  monitoring/        store (log tables + fallback), llm_client (model chain)
  reports/           build_report (agent performance), fault_injection
  src/ingestion/     main (hourly), backfill
FRONTEND/            Streamlit app + data access (Hopsworks → mirror → demo)
artifacts/           EDA, SHAP, LIME, model comparison, drift reference (committed by training)
tests/
```

## 8. Troubleshooting

* **No forecast on the dashboard** – run backfill and training once; the hourly workflow needs a registered model or a cached model, otherwise it uses the naive forecast and says so.
* **Hopsworks login fails** – the run continues in fallback mode; see the `fallback_log` table and the *Failed Agent Calls* tab. Check `HOPSWORKS_API_KEY` for spaces or quotes (they are stripped, but a wrong project name is not fixed).
* **Scheduled workflows stop after 60 days without repository activity** – GitHub disables them; re-enable under Actions.
* **Private repository** – the dashboard needs `GITHUB_TOKEN` in its secrets to read the `data-mirror` branch.

---

# Report

## 9. Data sources

| Source | Used for | Access |
|---|---|---|
| OpenWeather (current weather) | temperature, humidity, precipitation, wind speed/direction | hourly, API key |
| AQICN (current air quality) | AQI, PM2.5, PM10, O3, NO2, SO2, CO | hourly, token |
| Open-Meteo archive + air-quality API | history for the backfill (same variables; UV index) | no key |
| Open-Meteo forecast API with `past_days` | the last ~8 days up to now (the archive is 5 days late) | no key |

Both live sources are fused into **one record per timestamp**: the sources hold
different variables, so they are kept side by side as separate features (no
averaging needed). If one source is down, the hour is still stored with the
other source's values and the gap is handled by the imputation below.
Live records come at a random minute; they are aligned to a full-hour grid
(`feature_engineering/f_engineering.py`, last record of the hour wins).

## 10. Imputation (documented strategy)

| Variable | Strategy | Why |
|---|---|---|
| temperature, humidity, wind speed | time interpolation, **only** when the gap between two real values is ≤ 3 h | smooth variables; longer gaps are not invented |
| wind direction | circular interpolation (sin/cos), 359° and 1° are neighbours | an angle cannot be averaged |
| AQI and pollutants | forward fill only if the last real value is ≤ 1 h old | pollution changes fast; a stale value would mislead |
| precipitation, rain probability, UV | never invented | zero rain and zero UV are real values, a guess would bias the models |
| impossible values | marked missing (temperature outside −80…60 °C, humidity outside 0…100 %, UV > 20, negative rain/AQI …) | sensor/API errors |
| statistical outliers | reported (IQR rule), not removed | extreme weather and pollution peaks are real |
| long outages | rows stay empty and are dropped from training; the rate of change is only calculated across ≤ 3 h | no fabricated history |

A missing-values report is written by the cleaning step. The Forecast Agent
uses the same function as training (`build_feature_frame`), so there is no
training/serving skew.

Features: hour, day, month, weekday, sin/cos of hour and month, 3 h rolling
means (temperature, humidity, AQI, wind), rate of change (same four), rain
flag (≥ 0.1 mm), wind-direction sin/cos. **Targets** are the exact value 24
hours later (matched by timestamp, not `shift(-24)`, so gaps cannot shift a
target). The newest 24 hours have no target and are used for forecasting only.
Rain probability is learned from the 0/100 rain flag, wind direction as sin and
cos that are turned back into degrees.

## 11. Model choices and evaluation

| Family | Model | Notes |
|---|---|---|
| Statistical | SARIMAX (1,0,1)(1,1,0,24) per metric | daily seasonality; missing hours are allowed |
| Classical ML | Random Forest (200 trees) per metric; classifier for rain probability; sin/cos regressor for wind direction | SHAP and LIME explain this model |
| Deep learning | LSTM (64 units, dropout 0.2, 48 h input, 50 epochs with early stopping) | multi-output |

* **Split:** time-based 70 % train / 15 % validation / 15 % test. No shuffling.
* **Baseline:** the naive forecast, the value of 24 hours ago, for every metric.
* **Metrics:** RMSE, MAE, R² per metric and model; `MAE vs naive %` shows the gain over the baseline.
* **Champion rule:** per metric the best validation MAE is chosen; it replaces the registered model only if it is at least 1 % better (or if the champion has an old file format). The first model is registered without a champion.
* **Explainability:** SHAP (mean |SHAP| per feature) and LIME for the newest forecast.

### Offline verification on synthetic data

The live city numbers appear in the generated section below after the first
training run. To prove that the pipeline works end to end, it was run on 90
days of synthetic data (seasonal and daily cycles, noise, API outages, sensor
gaps). **These are not real Lahore results**:

| metric | selected model | MAE | R² | MAE gain vs naive |
|---|---|---|---|---|
| temperature | SARIMAX | 1.04 | 0.91 | 9.1 % |
| humidity | Random Forest | 5.99 | 0.52 | 21.1 % |
| precipitation | SARIMAX | 0.57 | −0.67 | −7.3 % (no model beats the baseline) |
| UV index | SARIMAX | 0.0005 | 1.00 | 95 % (synthetic UV is a perfect curve) |
| AQI | Random Forest | 19.2 | 0.48 | 18.9 % |
| wind speed | Random Forest | 0.78 | −0.01 | 30.1 % |
| rain probability | Random Forest | 25.6 | −0.06 | 29.1 % |
| wind direction (°) | Random Forest | 31.4 | −0.01 | 18.6 % |

Precipitation is the weakest metric by nature (rare, bursty, hard 24 hours
ahead); the dashboard shows `beats_naive = False` instead of hiding it.

## 12. Issues found and fixes

The project was audited, run end to end and tested. Findings and fixes:

| # | Issue | Effect | Fix |
|---|---|---|---|
| 1 | `.github/workflows/` was deleted in the working tree | no hourly ingestion, no daily/drift training | all four workflows restored and extended (mirror, model cache, permissions) |
| 2 | SARIMAX model files were **≈ 509 MB each** (fitted results hold the state of every training hour) | Model Registry upload/download fails or is very slow; the last training run was recorded as `failed` | only settings + fitted parameters are saved (**≈ 8 KB**); the parameters are applied to the newest 14 days when forecasting. Random Forest files are compressed |
| 3 | SARIMAX was validated on 1–24 h horizons but served at exactly +24 h | champion selection was biased towards SARIMAX | validation is now exactly 24 h ahead from every hour |
| 4 | SARIMAX serving needed 24 real hours in the last 48 h and extended from the training end | forecasts fell back to naive; logs showed "needs 24 real hours" | forecasting applies the saved parameters to a recent window and tolerates missing hours |
| 5 | The weather archive is 5 days late | hole between history and live data | the last days come from the forecast API with `past_days` |
| 6 | Hopsworks down = ingestion, forecast, drift, training and dashboard fail | data lost (runners are empty every hour) | mirror + pending files + model cache, see [Fallbacks](#3-fallbacks-what-happens-when-something-fails) |
| 7 | A registry error looked like "no champion" | version 1 could be registered again | only "not found" means no champion; other errors use the cache |
| 8 | `DRIFT_REFERENCE_PATH` in the hourly workflow pointed to `BACKEND/artifacts/...` | drift check always failed | path candidates + fallback reference |
| 9 | Only raw data and 3 derived columns were stored | engineered features and targets were not in the Feature Store | `weather_engineered_features` group (fixed schema), written by backfill, hourly run and training |
| 10 | LLM: one model, one retry | one overloaded model meant templates | chain: main model → backup models → templates; `LLM_DISABLED=1` |
| 11 | Report history, drift events and ledger used separate Hopsworks code without fallback | lost rows during an outage | unified in `store.py` (`weather_report_log`, `drift_log`, `forecast_ledger`) |
| 12 | Pending rows of a table were only retried when that table got new rows (found by the new Hopsworks test) | rows could wait forever | `flush()` also retries tables that have pending files |
| 13 | `.env` with real keys was inside the zip | key leak risk | removed from the delivery; **rotate the keys** (see below) |
| 14 | Tests wrote into the real `logs/agents.log` | misleading logs | tests use a temporary log |
| 15 | Team alert only went to a file/webhook | no alert without a webhook | also opens a GitHub issue |
| 16 | EDA notebook read a file that the pipeline no longer creates | notebook failed | reads the mirror/observations file |

> **Security:** the uploaded zip contained a `.env` file with real keys
> (Groq, OpenWeather, AQICN, Hopsworks). It is not in the returned project.
> Treat those keys as exposed: create new keys, update the GitHub secrets and
> the Streamlit secrets.

**Not verifiable offline** (needs your accounts): the real OpenWeather, AQICN,
Open-Meteo, Groq and Hopsworks calls. The Hopsworks code path is tested with a
fake that has the same method names; the first real run will show if your
Hopsworks version needs a small change (look at the `fallback_log` table).

## 13. Agent performance

### Alert quality

The rules (fixed, `agents/alert_agent.py`) check all six metrics:

| Metric | Alert | Rule |
|---|---|---|
| AQI | Poor air for sensitive groups / Unhealthy / Hazardous | > 100 / > 150 / > 300 |
| Temperature | Extreme heat / Cold wave | > 40 °C / < 5 °C |
| UV index | High / Extreme | ≥ 8 / ≥ 11 |
| Precipitation | Rain expected / Heavy rain | ≥ 0.5 / ≥ 7.6 mm per hour |
| Rain probability | Rain likely | ≥ 70 % |
| Humidity | High humidity / Very dry air | > 85 % / < 20 % |
| Wind | Strong winds / Gale | ≥ 10.8 / ≥ 17.2 m/s |

Ranges of one metric do not overlap (only the highest level fires). Every alert
has three texts (public, sensitive groups, outdoor workers).
**Alert quality is measured against reality:** the rules are applied to the
forecasts in the ledger and to what was observed at the target time;
precision = alerts that really happened, recall = real hazards that were
announced 24 h before. The numbers are in the generated section below (they
need a few days of live forecasts).

### Drift detection

| Check | Method | Threshold |
|---|---|---|
| Data drift | PSI (10 bins) and KS test, last 7 days of live data vs training data, 8 features | feature drifted if PSI ≥ 0.25 **and** KS p < 0.05; data drift if ≥ 2 features drifted |
| Model drift | MAE of the last 7 days of ledger forecasts (matched to observations ±30 min, ≥ 5 pairs) vs validation MAE | recent MAE > 2 × validation MAE and above a minimum error per metric |
| Action | log in `drift_log` (time, metric, type, score, threshold, action), alert the team (log file, webhook, GitHub issue), create a retraining request and start `train.yml` (`reason=drift`) | – |

A request is created once and closed by the training run that answers it, so a
drifting system does not start a training run every day. In the synthetic
end-to-end run the drift agent flagged the seasonal shift of temperature, AQI
and PM (PSI 0.7–4.8) and created one retraining request.

### LLM call failures (measured with fault injection)

`python -m reports.fault_injection` replaces the LLM by a fake client that
fails in the ways seen in real life. Result (both agents, one run each):

| Scenario | Alert texts by | Report by | LLM calls | Failed | Valid alerts | Valid report |
|---|---|---|---|---|---|---|
| LLM healthy | llm | llm | 2 | 0 | yes | yes |
| Main model overloaded (503), backup answers | llm | llm | 4 | 2 | yes | yes |
| Rate limit (429) on every model | template | template | 6 | 6 | yes | yes |
| Timeout on every model | template | template | 6 | 6 | yes | yes |
| Answer is not JSON / has no sections | template | template | 6 | 6 | yes | yes |
| LLM invents a number | llm + template | template | 4 | 3 | yes | yes |
| API key missing | template | template | 2 | 2 | yes | yes |

Every scenario ends with valid alerts and a complete report. The prompt,
response, latency and status of every call are in `agent_call_log`; failed
calls (error type: `timeout`, `rate_limit`, `config`, `validation`, …) are also
in `llm_failure_log` with the fallback that was used. Numbers in LLM texts that
are not in the forecast are rejected (validation) and replaced by the template.
Real failure rates of the deployed system are in the generated section below
and in the dashboard tab *Failed Agent Calls*.

### Fallback verification

| Scenario | Test | Result |
|---|---|---|
| Hopsworks login fails during ingestion | `test_ingestion_survives_hopsworks_outage` | run succeeds, row in mirror, outage marked |
| Outage, then recovery | `test_outage_then_recovery_sends_the_missing_hours` | Hopsworks gets all missing hours, pending logs sent |
| Insert fails, then works | `test_failed_flush_keeps_rows_and_next_flush_sends_them` | no rows lost, no duplicates |
| Forecast without Hopsworks and without models | `test_forecast_agent_runs_without_hopsworks_and_models` | 8 forecasts (naive), ledger rows written |
| Registry down, cached model exists | `test_forecast_uses_cached_model_when_registry_is_down` | cached model used |
| Registry down during training | `test_local_champion_rule_when_registry_is_down` | champion rule runs on the cache |
| Registry up | `test_registry_champion_rule_with_hopsworks_up` | register / keep / replace, cache updated |
| Concurrent workflow pushes | tested with a local git remote | rows of both runs kept |
| Dashboard without Hopsworks | `test_mirror_mode_shows_real_mirror_data` | real mirror data, banner shown |

### Live results (generated)

The section between the markers is rewritten by the training workflow
(`python -m reports.build_report`) from the Feature Store, or from the mirror
when Hopsworks is down.

<!-- AGENT_PERFORMANCE:START -->
### Agent performance
_Generated 2026-12-13 13:36 UTC from the Hopsworks Feature Store_

#### LLM calls and failures
| agent                |   calls |   failed |   avg_latency_s |   p95_latency_s |   failure_rate_% |
|:---------------------|--------:|---------:|----------------:|----------------:|-----------------:|
| alert_agent          |      38 |       36 |            0.35 |            0.93 |             94.7 |
| weather_report_agent |      22 |       21 |            0.45 |            3.23 |             95.5 |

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
| alert    | ok       |     22 |
| drift    | failed   |     10 |
| drift    | ok       |      1 |
| forecast | ok       |     22 |
| report   | ok       |     13 |

#### Alert quality
| alert                         |   alerts_issued |   correct |   missed |   precision_% |   recall_% |
|:------------------------------|----------------:|----------:|---------:|--------------:|-----------:|
| High Humidity                 |               3 |         2 |        0 |          66.7 |        100 |
| Poor Air For Sensitive Groups |               0 |         0 |        1 |         nan   |          0 |
| Unhealthy AQI                 |              13 |        13 |        0 |         100   |        100 |

_Precision = share of issued alerts that really happened 24 hours later, recall = share of real hazards that were announced._

#### Drift detection
_no drift event logged_

Retraining requests by status:

| status   |   count |
|:---------|--------:|
| done     |       1 |

#### Fallbacks used (Hopsworks / models / LLM)
_no fallback was needed so far_

#### Models (latest training)
| metric           | model         |    MAE |   RMSE |     R2 |   MAE_vs_naive_% | beats_naive   |
|:-----------------|:--------------|-------:|-------:|-------:|-----------------:|:--------------|
| temperature      | sarimax       |  0.661 |  0.86  |  0.957 |           -5.399 | False         |
| humidity         | sarimax       |  4.034 |  5.034 |  0.882 |            6.537 | True          |
| precipitation    | sarimax       |  0.002 |  0.019 | -0.509 |            0     | True          |
| uv_index         | sarimax       |  0.089 |  0.203 |  0.972 |          -10.171 | False         |
| AQI              | lstm          | 23.977 | 30.468 |  0.269 |           18.934 | True          |
| wind_speed       | lstm          |  0.461 |  0.596 | -0.023 |           30.195 | True          |
| rain_probability | random_forest |  5.47  |  8.784 | -0.713 |            7.669 | True          |
| wind_direction   | random_forest | 54.54  | 71.384 |  0.047 |            5.689 | True          |

Last training runs:

| started_at                       | trigger   |   rows |   duration_seconds | status   |
|:---------------------------------|:----------|-------:|-------------------:|:---------|
| 2026-12-11 10:51:52.798355+00:00 | daily     |   2627 |              102.2 | failed   |
| 2026-12-12 10:56:20.682774+00:00 | daily     |   2627 |              116   | failed   |
| 2026-12-12 14:58:11.214914+00:00 | manual    |   2966 |              191.7 | failed   |
| 2026-12-12 16:25:46.941361+00:00 | manual    |   2967 |              223   | ok       |
| 2026-12-13 09:03:04.625390+00:00 | daily     |   2970 |              175   | ok       |

<!-- AGENT_PERFORMANCE:END -->

## 14. Limitations and next steps

* Hourly cron on GitHub Actions can start a few minutes late; the pipeline takes the last record of each hour.
* Rain and wind need more than 90 days of history to beat the baseline clearly; backfill more days when the APIs allow.
* Alert quality needs a few days of live forecasts before precision and recall mean something.
* Seasonal change triggers data drift in the first months (the training period is short); more history reduces this.
