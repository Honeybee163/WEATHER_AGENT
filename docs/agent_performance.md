### Agent performance
_Generated 2026-12-18 00:24 UTC from the Hopsworks Feature Store_

#### LLM calls and failures
**Last 24 hours**

| agent                |   calls |   failed |   avg_latency_s |   p95_latency_s |   failure_rate_% |
|:---------------------|--------:|---------:|----------------:|----------------:|-----------------:|
| alert_agent          |       5 |        0 |             1.7 |            1.96 |                0 |
| weather_report_agent |       3 |        0 |             2.8 |            4.06 |                0 |

**Last 7 days**

| agent                |   calls |   failed |   avg_latency_s |   p95_latency_s |   failure_rate_% |
|:---------------------|--------:|---------:|----------------:|----------------:|-----------------:|
| alert_agent          |      14 |        4 |            1.51 |            3.14 |             28.6 |
| weather_report_agent |      14 |        7 |            1.96 |            4.4  |             50   |

**All time**

| agent                |   calls |   failed |   avg_latency_s |   p95_latency_s |   failure_rate_% |
|:---------------------|--------:|---------:|----------------:|----------------:|-----------------:|
| alert_agent          |      47 |       36 |            0.62 |            2.18 |             76.6 |
| weather_report_agent |      29 |       21 |            1.1  |            4.21 |             72.4 |

Failures by type and what happened next:

| agent                | error_type   | fallback        |   count |
|:---------------------|:-------------|:----------------|--------:|
| alert_agent          | error        | retry           |      15 |
| alert_agent          | error        | rule templates  |      15 |
| weather_report_agent | error        | python template |       8 |
| weather_report_agent | error        | retry           |       8 |

Calls that ended in the template fallback: 23 (every one produced a valid alert or report).

#### Agent runs
**Last 24 hours**

| agent    | status   |   runs |
|:---------|:---------|-------:|
| alert    | ok       |      4 |
| drift    | ok       |      1 |
| forecast | ok       |      4 |
| report   | ok       |      2 |

**All time**

| agent    | status   |   runs |
|:---------|:---------|-------:|
| alert    | ok       |     34 |
| drift    | failed   |     10 |
| drift    | ok       |      6 |
| forecast | ok       |     34 |
| report   | ok       |     20 |


#### Alert quality
| alert                         |   alerts_issued |   correct |   missed |   precision_% |   recall_% |
|:------------------------------|----------------:|----------:|---------:|--------------:|-----------:|
| High Humidity                 |               3 |         2 |        0 |          66.7 |        100 |
| Poor Air For Sensitive Groups |               0 |         0 |        1 |         nan   |          0 |
| Unhealthy AQI                 |              13 |        13 |        0 |         100   |        100 |

_Precision = share of issued alerts that really happened 24 hours later, recall = share of real hazards that were announced._

#### Drift detection
| event_time                | metric      | drift_type   |   score |   threshold | action_taken                                                           |
|:--------------------------|:------------|:-------------|--------:|------------:|:-----------------------------------------------------------------------|
| 2026-12-16 08:08:38+00:00 | PM2.5       | data         |    2.46 |        0.25 | logged only; retraining: cooldown: the last training was 17 h ago (lim |
| 2026-12-16 08:08:38+00:00 | PM10        | data         |    2.02 |        0.25 | logged only; retraining: cooldown: the last training was 17 h ago (lim |
| 2026-12-17 07:22:34+00:00 | temperature | data         |    6.64 |        0.25 | logged only; retraining: cooldown: the last training was 6 h ago (limi |
| 2026-12-17 07:22:34+00:00 | humidity    | data         |    3.51 |        0.25 | logged only; retraining: cooldown: the last training was 6 h ago (limi |
| 2026-12-17 07:22:34+00:00 | AQI         | data         |    2.62 |        0.25 | logged only; retraining: cooldown: the last training was 6 h ago (limi |
| 2026-12-17 07:22:34+00:00 | wind_speed  | data         |    1.31 |        0.25 | logged only; retraining: cooldown: the last training was 6 h ago (limi |
| 2026-12-17 07:22:34+00:00 | PM2.5       | data         |    2.64 |        0.25 | logged only; retraining: cooldown: the last training was 6 h ago (limi |
| 2026-12-17 07:22:34+00:00 | PM10        | data         |    1.94 |        0.25 | logged only; retraining: cooldown: the last training was 6 h ago (limi |

_33 drift rows in total, the newest 8 are shown._

Checks made: 80, drifted: 33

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
| 2026-12-14 05:10:27.538199+00:00 | drift     |   2974 |              175.5 | ok       |
| 2026-12-14 09:27:47.862871+00:00 | daily     |   2974 |              158.1 | ok       |
| 2026-12-15 15:22:12.838144+00:00 | daily     |   2975 |              144.4 | ok       |
| 2026-12-16 09:29:27.533597+00:00 | daily     |   2977 |              129.5 | ok       |
| 2026-12-17 01:45:28.860773+00:00 | daily     |   2979 |              108.1 | ok       |
