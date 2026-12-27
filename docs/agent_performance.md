### Agent performance
_Generated 2026-12-27 00:26 UTC from the Hopsworks Feature Store_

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
| 2026-12-25 10:32:25+00:00 | humidity    | data         |    1.7  |        0.25 | team alert sent; retraining: request retrain-20261225103230-4da207 cre |
| 2026-12-25 10:32:25+00:00 | AQI         | data         |    1.07 |        0.25 | team alert sent; retraining: request retrain-20261225103230-4da207 cre |
| 2026-12-25 10:32:25+00:00 | PM2.5       | data         |    1.06 |        0.25 | team alert sent; retraining: request retrain-20261225103230-4da207 cre |
| 2026-12-26 03:01:42+00:00 | AQI         | data         |    2.26 |        0.25 | team alert sent; retraining: request retrain-20261226030147-e7d72a cre |
| 2026-12-26 03:01:42+00:00 | PM2.5       | data         |    2.25 |        0.25 | team alert sent; retraining: request retrain-20261226030147-e7d72a cre |
| 2026-12-26 03:01:42+00:00 | temperature | data         |    3.49 |        0.25 | team alert sent; retraining: request retrain-20261226030147-e7d72a cre |
| 2026-12-26 03:01:42+00:00 | humidity    | data         |    1.74 |        0.25 | team alert sent; retraining: request retrain-20261226030147-e7d72a cre |
| 2026-12-26 03:01:42+00:00 | PM10        | data         |    2.77 |        0.25 | team alert sent; retraining: request retrain-20261226030147-e7d72a cre |

_49 drift rows in total, the newest 8 are shown._

Checks made: 144, drifted: 49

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
| temperature      | sarimax       |  0.711 |  0.924 |  0.943 |          -12.559 | False         |
| humidity         | sarimax       |  4.162 |  5.48  |  0.884 |           -3.764 | False         |
| precipitation    | sarimax       |  0.003 |  0.032 | -0.016 |            2.866 | True          |
| uv_index         | sarimax       |  0.073 |  0.172 |  0.973 |          -19.923 | False         |
| AQI              | lstm          | 35.331 | 44.251 |  0.453 |            8.441 | True          |
| wind_speed       | sarimax       |  0.5   |  0.612 | -0.364 |           10.974 | True          |
| rain_probability | random_forest |  5.772 | 13.922 |  0.025 |           10.764 | True          |
| wind_direction   | random_forest | 63.533 | 79.977 |  0.015 |           -4.014 | False         |

Last training runs:

| started_at                       | trigger   |   rows |   duration_seconds | status   |
|:---------------------------------|:----------|-------:|-------------------:|:---------|
| 2026-12-14 09:27:47.862871+00:00 | daily     |   2974 |              158.1 | ok       |
| 2026-12-15 15:22:12.838144+00:00 | daily     |   2975 |              144.4 | ok       |
| 2026-12-16 09:29:27.533597+00:00 | daily     |   2977 |              129.5 | ok       |
| 2026-12-17 01:45:28.860773+00:00 | daily     |   2979 |              108.1 | ok       |
| 2026-12-18 00:22:05.343050+00:00 | daily     |   2983 |              132.7 | ok       |
