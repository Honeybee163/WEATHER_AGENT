### Agent performance
_Generated 2026-12-25 01:10 UTC from the Hopsworks Feature Store_

_Logs are counted since 2026-12-12 07:55 UTC (log_reset.txt); older entries are kept in Hopsworks but not counted._

#### LLM calls and failures
**Last 24 hours**

| agent                |   calls |   failed |   avg_latency_s |   p95_latency_s |   failure_rate_% |
|:---------------------|--------:|---------:|----------------:|----------------:|-----------------:|
| alert_agent          |       4 |        3 |            0.57 |            1.3  |               75 |
| weather_report_agent |       2 |        0 |            0.96 |            1.01 |                0 |

**Last 7 days**

| agent                |   calls |   failed |   avg_latency_s |   p95_latency_s |   failure_rate_% |
|:---------------------|--------:|---------:|----------------:|----------------:|-----------------:|
| alert_agent          |       5 |        3 |            0.66 |            1.31 |               60 |
| weather_report_agent |       3 |        0 |            1.74 |            3.06 |                0 |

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

| agent    | status   |   runs |
|:---------|:---------|-------:|
| alert    | ok       |      3 |
| drift    | ok       |      1 |
| forecast | ok       |      3 |
| report   | ok       |      2 |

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
| High Humidity                 |               3 |         2 |        1 |          66.7 |       66.7 |
| Poor Air For Sensitive Groups |               1 |         1 |        1 |         100   |       50   |
| Unhealthy AQI                 |              17 |        17 |        0 |         100   |      100   |

_Precision = share of issued alerts that really happened 24 hours later, recall = share of real hazards that were announced._

#### Drift detection
| event_time                | metric      | drift_type   |   score |   threshold | action_taken                                                           |
|:--------------------------|:------------|:-------------|--------:|------------:|:-----------------------------------------------------------------------|
| 2026-12-17 07:22:34+00:00 | humidity    | data         |    3.51 |        0.25 | logged only; retraining: cooldown: the last training was 6 h ago (limi |
| 2026-12-17 07:22:34+00:00 | AQI         | data         |    2.62 |        0.25 | logged only; retraining: cooldown: the last training was 6 h ago (limi |
| 2026-12-18 05:27:44+00:00 | PM2.5       | data         |    2.7  |        0.25 | logged only; retraining: cooldown: the last training was 5 h ago (limi |
| 2026-12-18 05:27:44+00:00 | temperature | data         |    6.49 |        0.25 | logged only; retraining: cooldown: the last training was 5 h ago (limi |
| 2026-12-18 05:27:44+00:00 | humidity    | data         |    2.42 |        0.25 | logged only; retraining: cooldown: the last training was 5 h ago (limi |
| 2026-12-18 05:27:44+00:00 | AQI         | data         |    2.6  |        0.25 | logged only; retraining: cooldown: the last training was 5 h ago (limi |
| 2026-12-18 05:27:44+00:00 | wind_speed  | data         |    0.96 |        0.25 | logged only; retraining: cooldown: the last training was 5 h ago (limi |
| 2026-12-18 05:27:44+00:00 | PM10        | data         |    2.44 |        0.25 | logged only; retraining: cooldown: the last training was 5 h ago (limi |

_39 drift rows in total, the newest 8 are shown._

Checks made: 112, drifted: 39

Retraining requests by status:

| status   |   count |
|:---------|--------:|
| done     |       1 |

#### Fallbacks used (Hopsworks / models / LLM)
| component             | primary                 | fallback                               |   times |
|:----------------------|:------------------------|:---------------------------------------|--------:|
| ingestion             | Hopsworks Feature Store | local mirror                           |       1 |
| store.forecast_ledger | Hopsworks insert        | pending file (retried at the next run) |       1 |

#### Models (latest training)
| metric           | model         |    MAE |   RMSE |      R2 |   MAE_vs_naive_% | beats_naive   |
|:-----------------|:--------------|-------:|-------:|--------:|-----------------:|:--------------|
| temperature      | sarimax       |  0.671 |  0.848 |   0.956 |          -15.68  | False         |
| humidity         | sarimax       |  3.922 |  4.951 |   0.899 |            5.145 | True          |
| precipitation    | sarimax       |  0     |  0.007 |   0     |          nan     | False         |
| uv_index         | sarimax       |  0.067 |  0.154 |   0.98  |          -16.397 | False         |
| AQI              | lstm          | 32.153 | 40.771 |   0.469 |            6.181 | True          |
| wind_speed       | lstm          |  0.486 |  0.625 |  -0.388 |           17.192 | True          |
| rain_probability | random_forest |  4.316 |  5.111 | nan     |          nan     | False         |
| wind_direction   | random_forest | 66.035 | 82.317 |  -0.055 |          -10.222 | False         |

Last training runs:

| started_at                       | trigger   |   rows |   duration_seconds | status   |
|:---------------------------------|:----------|-------:|-------------------:|:---------|
| 2026-12-14 09:27:47.862871+00:00 | daily     |   2974 |              158.1 | ok       |
| 2026-12-15 15:22:12.838144+00:00 | daily     |   2975 |              144.4 | ok       |
| 2026-12-16 09:29:27.533597+00:00 | daily     |   2977 |              129.5 | ok       |
| 2026-12-17 01:45:28.860773+00:00 | daily     |   2979 |              108.1 | ok       |
| 2026-12-18 00:22:05.343050+00:00 | daily     |   2983 |              132.7 | ok       |
