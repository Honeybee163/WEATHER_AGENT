### Agent performance
_Generated 2026-12-30 01:51 UTC from the Hopsworks Feature Store_

_Logs are counted since 2026-12-12 07:55 UTC (log_reset.txt); older entries are kept in Hopsworks but not counted._

#### LLM calls and failures
**Last 24 hours**

_no LLM call in this window_

**Last 7 days**

| agent                |   calls |   failed |   avg_latency_s |   p95_latency_s |   failure_rate_% |
|:---------------------|--------:|---------:|----------------:|----------------:|-----------------:|
| alert_agent          |       4 |        3 |            0.57 |            1.3  |               75 |
| weather_report_agent |       2 |        0 |            0.96 |            1.01 |                0 |

**All time**

| agent                |   calls |   failed |   avg_latency_s |   p95_latency_s |   failure_rate_% |
|:---------------------|--------:|---------:|----------------:|----------------:|-----------------:|
| alert_agent          |      15 |        3 |            1.6  |            3.01 |             20   |
| weather_report_agent |      13 |        3 |            2.49 |            4.43 |             23.1 |

Failures by type and what happened next:

| agent       | error_type   | fallback                           |   count |
|:------------|:-------------|:-----------------------------------|--------:|
| alert_agent | error        | retry with llama-3.1-8b-instant    |       1 |
| alert_agent | error        | rule templates                     |       1 |
| alert_agent | validation   | retry with llama-3.3-70b-versatile |       1 |

Calls that ended in the template fallback: 1 (every one produced a valid alert or report).

#### Agent runs
**Last 24 hours**

_no run in this window_

**All time**

| agent    | status   |   runs |
|:---------|:---------|-------:|
| alert    | ok       |     19 |
| drift    | ok       |      8 |
| forecast | ok       |     19 |
| report   | ok       |     13 |


#### Alert quality
| alert                         |   alerts_issued |   correct |   missed |   precision_% |   recall_% |
|:------------------------------|----------------:|----------:|---------:|--------------:|-----------:|
| Hazardous AQI                 |               2 |         0 |        0 |             0 |        nan |
| High Humidity                 |               4 |         3 |        2 |            75 |         60 |
| Poor Air For Sensitive Groups |               1 |         1 |        1 |           100 |         50 |
| Rain Expected                 |               0 |         0 |        2 |           nan |          0 |
| Rain Likely                   |               0 |         0 |        3 |           nan |          0 |
| Unhealthy AQI                 |              18 |        18 |        2 |           100 |         90 |

_Precision = share of issued alerts that really happened 24 hours later, recall = share of real hazards that were announced._

#### Drift detection
| event_time                | metric      | drift_type   |   score |   threshold | action_taken                                                           |
|:--------------------------|:------------|:-------------|--------:|------------:|:-----------------------------------------------------------------------|
| 2026-12-28 06:32:52+00:00 | PM2.5       | data         |    1    |        0.25 | team alert sent; retraining: request retrain-20261228063257-cd7f10 cre |
| 2026-12-28 06:32:52+00:00 | PM10        | data         |    1.3  |        0.25 | team alert sent; retraining: request retrain-20261228063257-cd7f10 cre |
| 2026-12-29 09:37:23+00:00 | AQI         | data         |    0.44 |        0.25 | team alert sent; retraining: request retrain-20261229093729-7707bf cre |
| 2026-12-29 09:37:23+00:00 | uv_index    | data         |    0.72 |        0.25 | team alert sent; retraining: request retrain-20261229093729-7707bf cre |
| 2026-12-29 09:37:23+00:00 | PM2.5       | data         |    0.44 |        0.25 | team alert sent; retraining: request retrain-20261229093729-7707bf cre |
| 2026-12-29 09:37:23+00:00 | temperature | data         |    2.91 |        0.25 | team alert sent; retraining: request retrain-20261229093729-7707bf cre |
| 2026-12-29 09:37:23+00:00 | humidity    | data         |    1.26 |        0.25 | team alert sent; retraining: request retrain-20261229093729-7707bf cre |
| 2026-12-29 09:37:23+00:00 | PM10        | data         |    1.04 |        0.25 | team alert sent; retraining: request retrain-20261229093729-7707bf cre |

_69 drift rows in total, the newest 8 are shown._

Checks made: 192, drifted: 69

Retraining requests by status:

| status   |   count |
|:---------|--------:|
| done     |       1 |

#### Fallbacks used (Hopsworks / models / LLM)
| component             | primary                 | fallback                                                           |   times |
|:----------------------|:------------------------|:-------------------------------------------------------------------|--------:|
| ingestion             | Hopsworks Feature Store | local mirror                                                       |       4 |
| llm.models            | configured model chain  | skipped: meta-llama/llama-4-scout-17b-16e-instruct, qwen/qwen3-32b |       9 |
| store.forecast_ledger | Hopsworks insert        | pending file (retried at the next run)                             |       1 |

#### Models (latest training)
| metric           | model         |    MAE |   RMSE |     R2 |   MAE_vs_naive_% | beats_naive   |
|:-----------------|:--------------|-------:|-------:|-------:|-----------------:|:--------------|
| temperature      | sarimax       |  0.699 |  0.918 |  0.943 |           -6.762 | False         |
| humidity         | sarimax       |  4.784 |  6.63  |  0.819 |           -7.515 | False         |
| precipitation    | sarimax       |  0.018 |  0.094 | -0.434 |           -8.229 | False         |
| uv_index         | sarimax       |  0.09  |  0.232 |  0.945 |          -21.53  | False         |
| AQI              | lstm          | 35.985 | 45.322 |  0.313 |            5.628 | True          |
| wind_speed       | sarimax       |  0.496 |  0.622 | -0.283 |           10.493 | True          |
| rain_probability | random_forest |  5.871 | 13.886 |  0.008 |           22.064 | True          |
| wind_direction   | random_forest | 62.242 | 77.712 |  0.008 |           -0.729 | False         |

Last training runs:

| started_at                       | trigger   |   rows |   duration_seconds | status   |
|:---------------------------------|:----------|-------:|-------------------:|:---------|
| 2026-12-14 09:27:47.862871+00:00 | daily     |   2974 |              158.1 | ok       |
| 2026-12-15 15:22:12.838144+00:00 | daily     |   2975 |              144.4 | ok       |
| 2026-12-16 09:29:27.533597+00:00 | daily     |   2977 |              129.5 | ok       |
| 2026-12-17 01:45:28.860773+00:00 | daily     |   2979 |              108.1 | ok       |
| 2026-12-18 00:22:05.343050+00:00 | daily     |   2983 |              132.7 | ok       |
