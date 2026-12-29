### Agent performance
_Generated 2026-12-29 09:43 UTC from the Hopsworks Feature Store_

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
| 2026-12-27 07:17:03+00:00 | PM10        | data         |    1.13 |        0.25 | team alert sent; retraining: request retrain-20261227071708-b1d049 cre |
| 2026-12-28 06:32:52+00:00 | PM2.5       | data         |    1    |        0.25 | team alert sent; retraining: request retrain-20261228063257-cd7f10 cre |
| 2026-12-28 06:32:52+00:00 | temperature | data         |    3.31 |        0.25 | team alert sent; retraining: request retrain-20261228063257-cd7f10 cre |
| 2026-12-28 06:32:52+00:00 | humidity    | data         |    2.15 |        0.25 | team alert sent; retraining: request retrain-20261228063257-cd7f10 cre |
| 2026-12-28 06:32:52+00:00 | uv_index    | data         |    0.73 |        0.25 | team alert sent; retraining: request retrain-20261228063257-cd7f10 cre |
| 2026-12-28 06:32:52+00:00 | AQI         | data         |    1    |        0.25 | team alert sent; retraining: request retrain-20261228063257-cd7f10 cre |
| 2026-12-28 06:32:52+00:00 | wind_speed  | data         |    0.26 |        0.25 | team alert sent; retraining: request retrain-20261228063257-cd7f10 cre |
| 2026-12-28 06:32:52+00:00 | PM10        | data         |    1.3  |        0.25 | team alert sent; retraining: request retrain-20261228063257-cd7f10 cre |

_63 drift rows in total, the newest 8 are shown._

Checks made: 176, drifted: 63

Retraining requests by status:

| status   |   count |
|:---------|--------:|
| done     |       1 |

#### Fallbacks used (Hopsworks / models / LLM)
| component             | primary                 | fallback                                                           |   times |
|:----------------------|:------------------------|:-------------------------------------------------------------------|--------:|
| ingestion             | Hopsworks Feature Store | local mirror                                                       |       1 |
| llm.models            | configured model chain  | skipped: meta-llama/llama-4-scout-17b-16e-instruct, qwen/qwen3-32b |       6 |
| store.forecast_ledger | Hopsworks insert        | pending file (retried at the next run)                             |       1 |

#### Models (latest training)
| metric           | model         |    MAE |   RMSE |     R2 |   MAE_vs_naive_% | beats_naive   |
|:-----------------|:--------------|-------:|-------:|-------:|-----------------:|:--------------|
| temperature      | sarimax       |  0.699 |  0.919 |  0.944 |           -8.337 | False         |
| humidity         | sarimax       |  4.4   |  6.063 |  0.855 |           -3.637 | False         |
| precipitation    | sarimax       |  0.015 |  0.088 | -0.256 |            9.992 | True          |
| uv_index         | sarimax       |  0.081 |  0.208 |  0.955 |          -14.959 | False         |
| AQI              | lstm          | 32.143 | 41.438 |  0.462 |           17.515 | True          |
| wind_speed       | lstm          |  0.452 |  0.558 | -0.019 |           20.297 | True          |
| rain_probability | random_forest |  5.809 | 13.886 |  0.014 |           22.299 | True          |
| wind_direction   | random_forest | 62.258 | 78.214 |  0.003 |           -0.358 | False         |

Last training runs:

| started_at                       | trigger   |   rows |   duration_seconds | status   |
|:---------------------------------|:----------|-------:|-------------------:|:---------|
| 2026-12-14 09:27:47.862871+00:00 | daily     |   2974 |              158.1 | ok       |
| 2026-12-15 15:22:12.838144+00:00 | daily     |   2975 |              144.4 | ok       |
| 2026-12-16 09:29:27.533597+00:00 | daily     |   2977 |              129.5 | ok       |
| 2026-12-17 01:45:28.860773+00:00 | daily     |   2979 |              108.1 | ok       |
| 2026-12-18 00:22:05.343050+00:00 | daily     |   2983 |              132.7 | ok       |
