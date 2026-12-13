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
