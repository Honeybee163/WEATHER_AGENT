### Agent performance
_Generated 2026-12-17 01:47 UTC from the Hopsworks Feature Store_

#### LLM calls and failures
**Last 24 hours**

| agent                |   calls |   failed |   avg_latency_s |   p95_latency_s |   failure_rate_% |
|:---------------------|--------:|---------:|----------------:|----------------:|-----------------:|
| alert_agent          |       2 |        0 |            1.73 |            2.08 |                0 |
| weather_report_agent |       2 |        0 |            4.08 |            4.19 |                0 |

**Last 7 days**

| agent                |   calls |   failed |   avg_latency_s |   p95_latency_s |   failure_rate_% |
|:---------------------|--------:|---------:|----------------:|----------------:|-----------------:|
| alert_agent          |      14 |        8 |            1.03 |            3.14 |             57.1 |
| weather_report_agent |      14 |        9 |            1.68 |            4.4  |             64.3 |

**All time**

| agent                |   calls |   failed |   avg_latency_s |   p95_latency_s |   failure_rate_% |
|:---------------------|--------:|---------:|----------------:|----------------:|-----------------:|
| alert_agent          |      43 |       36 |            0.51 |            2.19 |             83.7 |
| weather_report_agent |      27 |       21 |            1.02 |            4.21 |             77.8 |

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
| alert    | ok       |      3 |
| drift    | ok       |      1 |
| forecast | ok       |      3 |
| report   | ok       |      2 |

**All time**

| agent    | status   |   runs |
|:---------|:---------|-------:|
| alert    | ok       |     30 |
| drift    | failed   |     10 |
| drift    | ok       |      5 |
| forecast | ok       |     30 |
| report   | ok       |     18 |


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
| 2026-12-15 16:53:33+00:00 | PM10        | data         |    2.02 |        0.25 | logged only; retraining: cooldown: the last training was 2 h ago (limi |
| 2026-12-16 08:08:38+00:00 | PM2.5       | data         |    2.46 |        0.25 | logged only; retraining: cooldown: the last training was 17 h ago (lim |
| 2026-12-16 08:08:38+00:00 | temperature | data         |    5.95 |        0.25 | logged only; retraining: cooldown: the last training was 17 h ago (lim |
| 2026-12-16 08:08:38+00:00 | humidity    | data         |    2.63 |        0.25 | logged only; retraining: cooldown: the last training was 17 h ago (lim |
| 2026-12-16 08:08:38+00:00 | uv_index    | data         |    0.82 |        0.25 | logged only; retraining: cooldown: the last training was 17 h ago (lim |
| 2026-12-16 08:08:38+00:00 | AQI         | data         |    2.44 |        0.25 | logged only; retraining: cooldown: the last training was 17 h ago (lim |
| 2026-12-16 08:08:38+00:00 | wind_speed  | data         |    0.8  |        0.25 | logged only; retraining: cooldown: the last training was 17 h ago (lim |
| 2026-12-16 08:08:38+00:00 | PM10        | data         |    2.02 |        0.25 | logged only; retraining: cooldown: the last training was 17 h ago (lim |

_27 drift rows in total, the newest 8 are shown._

Checks made: 64, drifted: 27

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
| 2026-12-13 09:03:04.625390+00:00 | daily     |   2970 |              175   | ok       |
| 2026-12-14 05:10:27.538199+00:00 | drift     |   2974 |              175.5 | ok       |
| 2026-12-14 09:27:47.862871+00:00 | daily     |   2974 |              158.1 | ok       |
| 2026-12-15 15:22:12.838144+00:00 | daily     |   2975 |              144.4 | ok       |
| 2026-12-16 09:29:27.533597+00:00 | daily     |   2977 |              129.5 | ok       |
