### Agent performance
_Generated 2027-01-01 01:51 UTC from the Hopsworks Feature Store_

_Logs are counted since 2026-12-12 07:55 UTC (log_reset.txt); older entries are kept in Hopsworks but not counted._

#### LLM calls and failures
**Last 24 hours**

_no LLM call in this window_

**Last 7 days**

_no LLM call in this window_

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
| 2026-12-30 06:27:09+00:00 | wind_speed  | data         |    0.27 |        0.25 | team alert sent; retraining: request retrain-20261230062714-23b958 cre |
| 2026-12-30 06:27:09+00:00 | temperature | data         |    2.87 |        0.25 | team alert sent; retraining: request retrain-20261230062714-23b958 cre |
| 2026-12-30 06:27:09+00:00 | humidity    | data         |    0.88 |        0.25 | team alert sent; retraining: request retrain-20261230062714-23b958 cre |
| 2026-12-30 06:27:09+00:00 | AQI         | data         |    0.83 |        0.25 | team alert sent; retraining: request retrain-20261230062714-23b958 cre |
| 2026-12-31 02:44:55+00:00 | wind_speed  | data         |    0.38 |        0.25 | team alert sent; retraining: request retrain-20261231024500-01353b cre |
| 2026-12-31 02:44:55+00:00 | temperature | data         |    3.07 |        0.25 | team alert sent; retraining: request retrain-20261231024500-01353b cre |
| 2026-12-31 02:44:55+00:00 | humidity    | data         |    0.69 |        0.25 | team alert sent; retraining: request retrain-20261231024500-01353b cre |
| 2026-12-31 02:44:55+00:00 | PM10        | data         |    0.93 |        0.25 | team alert sent; retraining: request retrain-20261231024500-01353b cre |

_79 drift rows in total, the newest 8 are shown._

Checks made: 224, drifted: 79

Retraining requests by status:

| status   |   count |
|:---------|--------:|
| done     |       1 |

#### Fallbacks used (Hopsworks / models / LLM)
| component             | primary                 | fallback                                                           |   times |
|:----------------------|:------------------------|:-------------------------------------------------------------------|--------:|
| ingestion             | Hopsworks Feature Store | local mirror                                                       |      10 |
| llm.models            | configured model chain  | skipped: meta-llama/llama-4-scout-17b-16e-instruct, qwen/qwen3-32b |      16 |
| store.forecast_ledger | Hopsworks insert        | pending file (retried at the next run)                             |       1 |

#### Models (latest training)
| metric           | model         |    MAE |   RMSE |     R2 |   MAE_vs_naive_% | beats_naive   |
|:-----------------|:--------------|-------:|-------:|-------:|-----------------:|:--------------|
| temperature      | sarimax       |  0.713 |  0.929 |  0.94  |           -5.871 | False         |
| humidity         | sarimax       |  4.992 |  6.81  |  0.803 |           -9.357 | False         |
| precipitation    | lstm          |  0.016 |  0.085 | -0.027 |            7.766 | True          |
| uv_index         | sarimax       |  0.096 |  0.238 |  0.938 |          -24.162 | False         |
| AQI              | lstm          | 35.119 | 44.183 |  0.348 |            1.617 | True          |
| wind_speed       | sarimax       |  0.497 |  0.624 | -0.339 |            7.36  | True          |
| rain_probability | random_forest |  7.779 | 20.398 | -0.01  |           14.376 | True          |
| wind_direction   | random_forest | 65.6   | 80.8   | -0.149 |           -5.437 | False         |

Last training runs:

| started_at                       | trigger   |   rows |   duration_seconds | status   |
|:---------------------------------|:----------|-------:|-------------------:|:---------|
| 2026-12-14 09:27:47.862871+00:00 | daily     |   2974 |              158.1 | ok       |
| 2026-12-15 15:22:12.838144+00:00 | daily     |   2975 |              144.4 | ok       |
| 2026-12-16 09:29:27.533597+00:00 | daily     |   2977 |              129.5 | ok       |
| 2026-12-17 01:45:28.860773+00:00 | daily     |   2979 |              108.1 | ok       |
| 2026-12-18 00:22:05.343050+00:00 | daily     |   2983 |              132.7 | ok       |
