### Agent performance
_Generated 2026-12-15 15:25 UTC from the Hopsworks Feature Store_

#### LLM calls and failures
**Last 24 hours**

_no LLM call in this window_

**Last 7 days**

| agent                |   calls |   failed |   avg_latency_s |   p95_latency_s |   failure_rate_% |
|:---------------------|--------:|---------:|----------------:|----------------:|-----------------:|
| alert_agent          |      15 |       12 |            0.69 |            3.01 |             80   |
| weather_report_agent |      13 |       11 |            0.87 |            4.21 |             84.6 |

**All time**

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
**Last 24 hours**

| agent    | status   |   runs |
|:---------|:---------|-------:|
| alert    | ok       |      1 |
| forecast | ok       |      1 |

**All time**

| agent    | status   |   runs |
|:---------|:---------|-------:|
| alert    | ok       |     26 |
| drift    | failed   |     10 |
| drift    | ok       |      3 |
| forecast | ok       |     26 |
| report   | ok       |     15 |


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
| 2026-12-13 13:33:11+00:00 | PM10        | data         |    0.96 |        0.25 | team alert sent; retraining: request retrain-20261213133313-caab02 cre |
| 2026-12-14 05:09:09+00:00 | temperature | data         |    8.28 |        0.25 | team alert sent; retraining: request retrain-20261214050911-abca80 cre |
| 2026-12-14 05:09:09+00:00 | humidity    | data         |    0.33 |        0.25 | team alert sent; retraining: request retrain-20261214050911-abca80 cre |
| 2026-12-14 05:09:09+00:00 | uv_index    | data         |    0.91 |        0.25 | team alert sent; retraining: request retrain-20261214050911-abca80 cre |
| 2026-12-14 05:09:09+00:00 | AQI         | data         |    0.5  |        0.25 | team alert sent; retraining: request retrain-20261214050911-abca80 cre |
| 2026-12-14 05:09:09+00:00 | wind_speed  | data         |    0.3  |        0.25 | team alert sent; retraining: request retrain-20261214050911-abca80 cre |
| 2026-12-14 05:09:09+00:00 | PM2.5       | data         |    0.4  |        0.25 | team alert sent; retraining: request retrain-20261214050911-abca80 cre |
| 2026-12-14 05:09:09+00:00 | PM10        | data         |    0.88 |        0.25 | team alert sent; retraining: request retrain-20261214050911-abca80 cre |

_14 drift rows in total, the newest 8 are shown._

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
| 2026-12-12 14:58:11.214914+00:00 | manual    |   2966 |              191.7 | failed   |
| 2026-12-12 16:25:46.941361+00:00 | manual    |   2967 |              223   | ok       |
| 2026-12-13 09:03:04.625390+00:00 | daily     |   2970 |              175   | ok       |
| 2026-12-14 05:10:27.538199+00:00 | drift     |   2974 |              175.5 | ok       |
| 2026-12-14 09:27:47.862871+00:00 | daily     |   2974 |              158.1 | ok       |
