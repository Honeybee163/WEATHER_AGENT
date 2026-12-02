# AgentWeather

24-hour forecasts of **AQI, temperature, precipitation (mm and rain probability), humidity, UV index and wind (speed and direction)** for one city, with a fully automated pipeline and a LangGraph agent layer.

```
OpenWeather + AQICN ──hourly (GitHub Actions)──► Hopsworks Feature Store ◄── backfill (Open-Meteo, 90 days)
                                                        │
        daily + on drift  ◄── Drift Agent               ▼
   training (SARIMAX, Random Forest, LSTM)      LangGraph workflow (hourly)
   ► Model Registry (champion rule)             Forecast ► Alert ► Weather Report ► Drift (daily)
        │                                               │
        └──────────────► artifacts/ + log tables ◄──────┘
                                  │
                         Streamlit dashboard
```

## Folders

| Path | What is in it |
|---|---|
| `BACKEND/data_sources`, `data_processing`, `data_cleaning` | API clients, source fusion, imputation |
| `BACKEND/feature_engineering` | time, rolling and change features, 24 h targets, `build_feature_frame()` (shared by training and forecasting) |
| `BACKEND/feature_store` | Hopsworks feature groups and Model Registry (champion rule) |
| `BACKEND/models` | naive baseline, SARIMAX, Random Forest, LSTM, rain probability and wind direction models, comparison + SHAP |
| `BACKEND/training` | `train_pipeline.py`, retraining requests, EDA / LIME / drift-reference artifacts |
| `BACKEND/agents` | Forecast, Alert, Weather Report, Drift agents and the LangGraph `workflow.py` |
| `BACKEND/monitoring` | log tables (Feature Store + local CSV) and the logged LLM client |
| `BACKEND/src/ingestion` | hourly ingestion and historical backfill |
| `FRONTEND` | Streamlit dashboard |
| `.github/workflows` | `hourly_pipeline.yml`, `train.yml`, `backfill.yml`, `ci.yml` |
| `artifacts/` | small files from the last training run (EDA, SHAP, LIME, drift reference), committed by the training workflow |
| `docs/REPORT.md` | project report |
| `tests/` | offline tests (`pytest`) |

## Setup (once)

1. **Accounts / keys:** OpenWeather, AQICN, Hopsworks (free), Groq (free). Copy `.env.example` to `.env` and fill it. Never commit `.env`.
2. **GitHub secrets** (Settings ▸ Secrets ▸ Actions): `CITY_NAME`, `LATITUDE`, `LONGITUDE`, `OPENWEATHER_API_KEY`, `AQICN_API_TOKEN`, `HOPSWORKS_API_KEY`, `HOPSWORKS_PROJECT`, `GROQ_API_KEY`, optional `GROQ_MODEL`, `TEAM_WEBHOOK_URL`.
   Settings ▸ Actions ▸ General ▸ *Workflow permissions* = **Read and write** (the training run commits `artifacts/`, and the Drift Agent starts the training workflow).
3. **Backfill** (once): Actions ▸ *Historical backfill* ▸ Run (90 days). Local alternative: `cd BACKEND && python -m src.ingestion.backfill --days 90`.
4. **First training:** Actions ▸ *Training* ▸ Run workflow (`reason=manual`, `plots=true`). It trains all models, fills the Model Registry and commits `artifacts/`.
5. The hourly workflow starts by itself (cron `17 * * * *`). It can also be started by hand.
6. **Dashboard:** Streamlit Community Cloud ▸ New app ▸ this repository ▸ main file `FRONTEND/app.py`. In *Secrets* add `HOPSWORKS_API_KEY`, `HOPSWORKS_PROJECT`, `CITY_NAME`. Without secrets the dashboard shows clearly marked demo data.

## Run locally

```bash
pip install -r requirements-dev.txt
cd BACKEND
python -m src.ingestion.main                 # one hourly ingestion
python -m agents.workflow --trigger auto     # one agent run (daily / alert_check)
python -m training.train_pipeline --reason manual --plots
python -m reports.build_report               # numbers for the report
cd .. && streamlit run FRONTEND/app.py
python -m pytest -q                          # offline tests
```

## How the requirements are covered

| Requirement | Where |
|---|---|
| Fetch, fuse, align sources | `data_processing/merge_data.py` (weather from OpenWeather, air quality from AQICN, source priority per field; one source down = the hour is still saved) |
| Imputation, documented | `data_cleaning/cleaning.py` and `docs/REPORT.md` |
| Time + derived features | `feature_engineering/f_engineering.py` |
| Features and raw observations in Hopsworks, hourly | `feature_store/hopsworks_feature_store.py`, `hourly_pipeline.yml` |
| Backfill, 24 h targets, newest 24 h forecasting only | `src/ingestion/backfill.py`, `create_targets()` |
| 3 model families, time split, naive baseline, RMSE/MAE/R² | `models/*`, `training/train_pipeline.py` |
| Replace a model only when better | `feature_store/model_registry.py` |
| Four agents in one LangGraph graph with saved state | `agents/workflow.py`, state in feature group `agent_state` |
| Alerts for public / sensitive groups / outdoor workers | `agents/alert_agent.py` |
| LLM fallbacks | templates in Alert and Weather Report agents, `monitoring/llm_client.py` |
| Data drift and model drift, extra training run | `agents/drift_agent.py`, `training/retraining_requests.py` |
| Forecast Ledger, agent call log, failure log, drift log in the Feature Store | `monitoring/store.py` (feature groups `forecast_ledger`, `agent_call_log`, `llm_failure_log`, `drift_log`, ...) |
| EDA, SHAP / LIME | `notebooks/eda.ipynb`, `training/artifacts.py`, dashboard tabs |
| Dashboard | `FRONTEND/app.py` |
