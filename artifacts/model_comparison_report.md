# Model Comparison Report

All models are compared on the same validation hours, 24 hours ahead. The test set is not used.

## Best model of each metric (lowest validation MAE)

| metric | model | rows | MAE | RMSE | R2 | MAE_vs_naive_% | beats_naive |
| --- | --- | --- | --- | --- | --- | --- | --- |
| temperature | sarimax | 460 | 0.671 | 0.849 | 0.956 | -16.061 | False |
| humidity | sarimax | 460 | 3.881 | 4.901 | 0.901 | 4.936 | True |
| precipitation | sarimax | 460 | 0.0 | 0.007 | 0.0 | nan | False |
| uv_index | sarimax | 460 | 0.068 | 0.155 | 0.98 | -17.849 | False |
| AQI | lstm | 460 | 32.125 | 40.718 | 0.485 | 7.141 | True |
| wind_speed | sarimax | 460 | 0.509 | 0.621 | -0.377 | 12.699 | True |
| rain_probability | random_forest | 484 | 4.284 | 6.56 | -1.087 | -44.324 | False |
| wind_direction | random_forest | 484 | 65.086 | 81.962 | -0.037 | -7.558 | False |

## temperature

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 460 | 0.578 | 0.782 | 0.963 | 0.0 |
| random_forest | 460 | 2.131 | 2.767 | 0.537 | -268.463 |
| sarimax | 460 | 0.671 | 0.849 | 0.956 | -16.061 |
| lstm | 460 | 2.456 | 2.828 | 0.516 | -324.668 |

## humidity

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 460 | 4.083 | 5.237 | 0.887 | 0.0 |
| random_forest | 460 | 4.269 | 5.441 | 0.878 | -4.558 |
| sarimax | 460 | 3.881 | 4.901 | 0.901 | 4.936 |
| lstm | 460 | 7.369 | 9.146 | 0.657 | -80.486 |

## precipitation

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 460 | 0.0 | 0.0 | 1.0 | nan |
| random_forest | 460 | 0.043 | 0.089 | 0.0 | nan |
| sarimax | 460 | 0.0 | 0.007 | 0.0 | nan |
| lstm | 460 | 0.006 | 0.018 | 0.0 | nan |

## uv_index

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 460 | 0.057 | 0.138 | 0.984 | 0.0 |
| random_forest | 460 | 0.104 | 0.249 | 0.948 | -80.896 |
| sarimax | 460 | 0.068 | 0.155 | 0.98 | -17.849 |
| lstm | 460 | 0.221 | 0.366 | 0.887 | -285.811 |

## AQI

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 460 | 34.596 | 44.983 | 0.371 | 0.0 |
| random_forest | 460 | 42.265 | 52.618 | 0.139 | -22.169 |
| sarimax | 460 | 36.451 | 47.378 | 0.302 | -5.363 |
| lstm | 460 | 32.125 | 40.718 | 0.485 | 7.141 |

## wind_speed

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 460 | 0.583 | 0.725 | -0.877 | 0.0 |
| random_forest | 460 | 0.617 | 0.74 | -0.955 | -5.797 |
| sarimax | 460 | 0.509 | 0.621 | -0.377 | 12.699 |
| lstm | 460 | 0.528 | 0.678 | -0.642 | 9.528 |

## rain_probability

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| random_forest | 484 | 4.284 | 6.56 | -1.087 | -44.324 |
| naive_baseline | 484 | 0.207 | 4.545 | -0.002 | 0.0 |

## wind_direction

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| random_forest | 484 | 65.086 | 81.962 | -0.037 | -7.558 |
| naive_baseline | 484 | 60.512 | 78.185 | 0.056 | 0.0 |

## Top 3 SHAP features (Random Forest)

- temperature: temperature, temperature_rolling_3h, wind_dir_cos
- humidity: humidity, hour, hour_cos
- precipitation: precipitation, humidity_rolling_3h, temperature_rolling_3h
- uv_index: uv_index, hour_cos, humidity
- AQI: AQI, day_of_week, SO2
- wind_speed: PM10, temperature_rolling_3h, wind_speed

## Notes

- Positive MAE_vs_naive_% means the model is better than the naive baseline.
- SARIMAX forecasts the next 24 hours in blocks, so its forecast horizon is 1 to 24 hours. This is slightly easier than the exact 24 hours ahead of the other models.
- precipitation is mostly zero, so R2 can be misleading. Use MAE for it.
- rain_probability is in percent (the target is 0 or 100) and is compared with the baseline by RMSE (Brier score), because MAE favours hard 0 / 100 guesses. wind_direction errors are circular (shortest angle, degrees).