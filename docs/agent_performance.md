### Agent performance
_Generated 2026-12-24 09:07 UTC from the Hopsworks Feature Store_

_Logs are counted since 2026-12-12 07:55 UTC (log_reset.txt); older entries are kept in Hopsworks but not counted._

#### LLM calls and failures
**Last 24 hours**

_no LLM call in this window_

**Last 7 days**

| agent                |   calls |   failed |   avg_latency_s |   p95_latency_s |   failure_rate_% |
|:---------------------|--------:|---------:|----------------:|----------------:|-----------------:|
| alert_agent          |       4 |        0 |            1.63 |            1.97 |                0 |
| weather_report_agent |       2 |        0 |            2.4  |            3.2  |                0 |

**All time**

| agent                |   calls |   failed |   avg_latency_s |   p95_latency_s |   failure_rate_% |
|:---------------------|--------:|---------:|----------------:|----------------:|-----------------:|
| alert_agent          |      11 |        0 |            1.97 |            3.54 |              0   |
| weather_report_agent |      11 |        3 |            2.77 |            4.49 |             27.3 |

#### Agent runs
**Last 24 hours**

_no run in this window_

**All time**

| agent    | status   |   runs |
|:---------|:---------|-------:|
| alert    | ok       |     16 |
| drift    | ok       |      7 |
| forecast | ok       |     16 |
| report   | ok       |     11 |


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

Checks made: 96, drifted: 39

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
| 2026-12-14 09:27:47.862871+00:00 | daily     |   2974 |              158.1 | ok       |
| 2026-12-15 15:22:12.838144+00:00 | daily     |   2975 |              144.4 | ok       |
| 2026-12-16 09:29:27.533597+00:00 | daily     |   2977 |              129.5 | ok       |
| 2026-12-17 01:45:28.860773+00:00 | daily     |   2979 |              108.1 | ok       |
| 2026-12-18 00:22:05.343050+00:00 | daily     |   2983 |              132.7 | ok       |
