### Agent performance
_Generated 2027-01-02 01:53 UTC from the Hopsworks Feature Store_

_Logs are counted since 2026-12-12 07:55 UTC (log_reset.txt); older entries are kept in Hopsworks but not counted._

#### LLM calls and failures
**Last 24 hours**

| agent                |   calls |   failed |   avg_latency_s |   p95_latency_s |   failure_rate_% |
|:---------------------|--------:|---------:|----------------:|----------------:|-----------------:|
| alert_agent          |       1 |        0 |            0.52 |            0.52 |                0 |
| weather_report_agent |       1 |        0 |            0.84 |            0.84 |                0 |

**Last 7 days**

| agent                |   calls |   failed |   avg_latency_s |   p95_latency_s |   failure_rate_% |
|:---------------------|--------:|---------:|----------------:|----------------:|-----------------:|
| alert_agent          |      23 |        0 |            0.72 |            1.36 |              0   |
| weather_report_agent |      13 |        3 |            1.11 |            2.39 |             23.1 |

**All time**

| agent                |   calls |   failed |   avg_latency_s |   p95_latency_s |   failure_rate_% |
|:---------------------|--------:|---------:|----------------:|----------------:|-----------------:|
| alert_agent          |      47 |        3 |            1.13 |            2.08 |              6.4 |
| weather_report_agent |      32 |        9 |            1.73 |            4.21 |             28.1 |

Failures by type and what happened next:

| agent                | error_type   | fallback                           |   count |
|:---------------------|:-------------|:-----------------------------------|--------:|
| alert_agent          | error        | retry with llama-3.1-8b-instant    |       1 |
| alert_agent          | error        | rule templates                     |       1 |
| alert_agent          | validation   | retry with llama-3.3-70b-versatile |       1 |
| weather_report_agent | error        | python template                    |       2 |
| weather_report_agent | error        | retry with llama-3.1-8b-instant    |       1 |
| weather_report_agent | validation   | retry with llama-3.3-70b-versatile |       1 |
| weather_report_agent | validation   | retry with openai/gpt-oss-20b      |       1 |
| weather_report_agent | validation   | retry with qwen/qwen3.6-27b        |       1 |

Calls that ended in the template fallback: 3 (every one produced a valid alert or report).

#### Agent runs
**Last 24 hours**

| agent    | status   |   runs |
|:---------|:---------|-------:|
| alert    | ok       |      2 |
| drift    | ok       |      1 |
| forecast | ok       |      2 |
| report   | ok       |      1 |

**All time**

| agent    | status   |   runs |
|:---------|:---------|-------:|
| alert    | ok       |     46 |
| drift    | ok       |     16 |
| forecast | ok       |     46 |
| report   | ok       |     26 |


#### Alert quality
| alert                         |   alerts_issued |   correct |   missed |   precision_% |   recall_% |
|:------------------------------|----------------:|----------:|---------:|--------------:|-----------:|
| Hazardous AQI                 |               2 |         0 |        0 |           0   |      nan   |
| High Humidity                 |              18 |        10 |        4 |          55.6 |       71.4 |
| Poor Air For Sensitive Groups |               3 |         1 |        1 |          33.3 |       50   |
| Rain Expected                 |               2 |         0 |        2 |           0   |        0   |
| Rain Likely                   |               0 |         0 |        3 |         nan   |        0   |
| Unhealthy AQI                 |              49 |        49 |        4 |         100   |       92.5 |

_Precision = share of issued alerts that really happened 24 hours later, recall = share of real hazards that were announced._

#### Drift detection
| event_time                | metric      | drift_type   |   score |   threshold | action_taken                                                           |
|:--------------------------|:------------|:-------------|--------:|------------:|:-----------------------------------------------------------------------|
| 2026-12-30 06:27:09+00:00 | PM2.5       | data         |    0.83 |        0.25 | team alert sent; retraining: request retrain-20261230062714-23b958 cre |
| 2026-12-31 02:44:55+00:00 | wind_speed  | data         |    0.38 |        0.25 | team alert sent; retraining: request retrain-20261231024500-01353b cre |
| 2026-12-31 02:44:55+00:00 | humidity    | data         |    0.69 |        0.25 | team alert sent; retraining: request retrain-20261231024500-01353b cre |
| 2026-12-31 02:44:55+00:00 | PM10        | data         |    0.93 |        0.25 | team alert sent; retraining: request retrain-20261231024500-01353b cre |
| 2026-12-31 02:44:55+00:00 | temperature | data         |    3.07 |        0.25 | team alert sent; retraining: request retrain-20261231024500-01353b cre |
| 2027-01-01 08:22:26+00:00 | humidity    | data         |    0.39 |        0.25 | logged only; retraining: cooldown: the last training was 7 h ago (limi |
| 2027-01-01 08:22:26+00:00 | wind_speed  | data         |    0.36 |        0.25 | logged only; retraining: cooldown: the last training was 7 h ago (limi |
| 2027-01-01 08:22:26+00:00 | temperature | data         |    3.35 |        0.25 | logged only; retraining: cooldown: the last training was 7 h ago (limi |

_82 drift rows in total, the newest 8 are shown._

Checks made: 240, drifted: 82

Retraining requests by status:

| status   |   count |
|:---------|--------:|
| done     |       1 |

#### Fallbacks used (Hopsworks / models / LLM)
| component   | primary                | fallback                                                           |   times |
|:------------|:-----------------------|:-------------------------------------------------------------------|--------:|
| llm.models  | configured model chain | skipped: meta-llama/llama-4-scout-17b-16e-instruct, qwen/qwen3-32b |       1 |

#### Models (latest training)
| metric           | model         |    MAE |   RMSE |     R2 |   MAE_vs_naive_% | beats_naive   |
|:-----------------|:--------------|-------:|-------:|-------:|-----------------:|:--------------|
| temperature      | sarimax       |  0.752 |  0.991 |  0.932 |           -5.56  | False         |
| humidity         | sarimax       |  5.222 |  7.315 |  0.773 |           -7.241 | False         |
| precipitation    | lstm          |  0.028 |  0.142 | -0.031 |            0.459 | True          |
| uv_index         | sarimax       |  0.111 |  0.303 |  0.898 |          -20.118 | False         |
| AQI              | lstm          | 34.918 | 43.537 |  0.385 |            3.098 | True          |
| wind_speed       | sarimax       |  0.497 |  0.625 | -0.305 |            5.743 | True          |
| rain_probability | random_forest |  9.34  | 23.602 |  0.017 |           12.03  | True          |
| wind_direction   | random_forest | 66.278 | 81.374 | -0.193 |           -4.992 | False         |

Last training runs:

| started_at                       | trigger   |   rows |   duration_seconds | status   |
|:---------------------------------|:----------|-------:|-------------------:|:---------|
| 2026-12-30 01:47:48.840268+00:00 | daily     |   3384 |              185.6 | ok       |
| 2026-12-30 06:28:42.735746+00:00 | drift     |   3384 |              174.6 | ok       |
| 2026-12-31 01:31:26.249127+00:00 | daily     |   3406 |              188.9 | ok       |
| 2026-12-31 02:46:30.374043+00:00 | drift     |   3406 |              160.7 | ok       |
| 2027-01-01 01:48:41.316781+00:00 | daily     |   3433 |              145.9 | ok       |
