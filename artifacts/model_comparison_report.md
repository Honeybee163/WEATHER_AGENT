# Model Comparison Report

All models are compared on the same validation hours, 24 hours ahead. The test set is not used.

## Best model of each metric (lowest validation MAE)

| metric | model | rows | MAE | RMSE | R2 | MAE_vs_naive_% | beats_naive |
| --- | --- | --- | --- | --- | --- | --- | --- |
| temperature | sarimax | 460 | 0.671 | 0.849 | 0.956 | -15.784 | False |
| humidity | sarimax | 460 | 3.898 | 4.924 | 0.9 | 5.173 | True |
| precipitation | sarimax | 460 | 0.0 | 0.007 | 0.0 | nan | False |
| uv_index | sarimax | 460 | 0.067 | 0.154 | 0.98 | -17.558 | False |
| AQI | lstm | 460 | 32.473 | 40.994 | 0.471 | 6.065 | True |
| wind_speed | lstm | 460 | 0.501 | 0.642 | -0.47 | 14.709 | True |
| rain_probability | random_forest | 484 | 4.296 | 6.564 | -1.09 | -44.413 | False |
| wind_direction | random_forest | 484 | 65.477 | 82.063 | -0.046 | -8.775 | False |

## temperature

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 460 | 0.58 | 0.785 | 0.963 | 0.0 |
| random_forest | 460 | 2.13 | 2.769 | 0.536 | -267.32 |
| sarimax | 460 | 0.671 | 0.849 | 0.956 | -15.784 |
| lstm | 460 | 2.544 | 2.897 | 0.492 | -338.689 |

## humidity

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 460 | 4.111 | 5.278 | 0.886 | 0.0 |
| random_forest | 460 | 4.274 | 5.439 | 0.878 | -3.957 |
| sarimax | 460 | 3.898 | 4.924 | 0.9 | 5.173 |
| lstm | 460 | 6.479 | 7.99 | 0.738 | -57.601 |

## precipitation

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 460 | 0.0 | 0.0 | 1.0 | nan |
| random_forest | 460 | 0.043 | 0.088 | 0.0 | nan |
| sarimax | 460 | 0.0 | 0.007 | 0.0 | nan |
| lstm | 460 | 0.005 | 0.019 | 0.0 | nan |

## uv_index

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 460 | 0.057 | 0.138 | 0.984 | 0.0 |
| random_forest | 460 | 0.102 | 0.237 | 0.953 | -77.754 |
| sarimax | 460 | 0.067 | 0.154 | 0.98 | -17.558 |
| lstm | 460 | 0.189 | 0.328 | 0.91 | -229.452 |

## AQI

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 460 | 34.57 | 44.952 | 0.364 | 0.0 |
| random_forest | 460 | 42.103 | 52.245 | 0.14 | -21.793 |
| sarimax | 460 | 36.471 | 47.376 | 0.293 | -5.5 |
| lstm | 460 | 32.473 | 40.994 | 0.471 | 6.065 |

## wind_speed

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 460 | 0.587 | 0.73 | -0.901 | 0.0 |
| random_forest | 460 | 0.626 | 0.751 | -1.011 | -6.527 |
| sarimax | 460 | 0.512 | 0.624 | -0.388 | 12.802 |
| lstm | 460 | 0.501 | 0.642 | -0.47 | 14.709 |

## rain_probability

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| random_forest | 484 | 4.296 | 6.564 | -1.09 | -44.413 |
| naive_baseline | 484 | 0.207 | 4.545 | -0.002 | 0.0 |

## wind_direction

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| random_forest | 484 | 65.477 | 82.063 | -0.046 | -8.775 |
| naive_baseline | 484 | 60.194 | 77.818 | 0.059 | 0.0 |

## Top 3 SHAP features (Random Forest)

- temperature: temperature, temperature_rolling_3h, hour
- humidity: humidity, hour, hour_cos
- precipitation: precipitation, humidity_rolling_3h, humidity
- uv_index: uv_index, hour_cos, humidity
- AQI: AQI, day_of_week, SO2
- wind_speed: PM10, temperature_rolling_3h, wind_speed

## Notes

- Positive MAE_vs_naive_% means the model is better than the naive baseline.
- SARIMAX forecasts the next 24 hours in blocks, so its forecast horizon is 1 to 24 hours. This is slightly easier than the exact 24 hours ahead of the other models.
- precipitation is mostly zero, so R2 can be misleading. Use MAE for it.
- rain_probability is in percent (the target is 0 or 100) and is compared with the baseline by RMSE (Brier score), because MAE favours hard 0 / 100 guesses. wind_direction errors are circular (shortest angle, degrees).