### Agent performance
_Generated 2026-12-12 16:10 UTC from the Hopsworks Feature Store_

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
| alert    | ok       |     20 |
| drift    | failed   |     10 |
| drift    | ok       |      1 |
| forecast | ok       |     20 |
| report   | ok       |     11 |

#### Alert quality
| alert                         |   alerts_issued |   correct |   missed |   precision_% |   recall_% |
|:------------------------------|----------------:|----------:|---------:|--------------:|-----------:|
| High Humidity                 |               3 |         2 |        0 |          66.7 |        100 |
| Poor Air For Sensitive Groups |               0 |         0 |        1 |         nan   |          0 |
| Unhealthy AQI                 |              13 |        13 |        0 |         100   |        100 |

_Precision = share of issued alerts that really happened 24 hours later, recall = share of real hazards that were announced._

#### Drift detection
_no drift event logged_

#### Fallbacks used (Hopsworks / models / LLM)
_no fallback was needed so far_

#### Models (latest training)
_no training run yet_

Last training runs:

| started_at                       | trigger   |   rows |   duration_seconds | status   |
|:---------------------------------|:----------|-------:|-------------------:|:---------|
| 2026-12-09 05:27:25.427082+00:00 | daily     |   2627 |              100.9 | failed   |
| 2026-12-10 09:19:55.822316+00:00 | daily     |   2627 |              126.1 | failed   |
| 2026-12-11 10:51:52.798355+00:00 | daily     |   2627 |              102.2 | failed   |
| 2026-12-12 10:56:20.682774+00:00 | daily     |   2627 |              116   | failed   |
| 2026-12-12 14:58:11.214914+00:00 | manual    |   2966 |              191.7 | failed   |
