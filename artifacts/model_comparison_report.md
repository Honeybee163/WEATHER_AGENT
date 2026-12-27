# Model Comparison Report

All models are compared on the same validation hours, 24 hours ahead. The test set is not used.

## Best model of each metric (lowest validation MAE)

| metric | model | rows | MAE | RMSE | R2 | MAE_vs_naive_% | beats_naive |
| --- | --- | --- | --- | --- | --- | --- | --- |
| temperature | sarimax | 469 | 0.711 | 0.924 | 0.943 | -12.559 | False |
| humidity | sarimax | 469 | 4.162 | 5.48 | 0.884 | -3.764 | False |
| precipitation | sarimax | 469 | 0.003 | 0.032 | -0.016 | 2.866 | True |
| uv_index | sarimax | 469 | 0.073 | 0.172 | 0.973 | -19.923 | False |
| AQI | lstm | 469 | 35.331 | 44.251 | 0.453 | 8.441 | True |
| wind_speed | sarimax | 469 | 0.5 | 0.612 | -0.364 | 10.974 | True |
| rain_probability | random_forest | 493 | 5.772 | 13.922 | 0.025 | 10.764 | True |
| wind_direction | random_forest | 493 | 63.533 | 79.977 | 0.015 | -4.014 | False |

## temperature

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 469 | 0.632 | 0.868 | 0.95 | 0.0 |
| random_forest | 469 | 2.32 | 2.941 | 0.427 | -267.095 |
| sarimax | 469 | 0.711 | 0.924 | 0.943 | -12.559 |
| lstm | 469 | 2.829 | 3.301 | 0.278 | -347.752 |

## humidity

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 469 | 4.011 | 5.363 | 0.889 | 0.0 |
| random_forest | 469 | 4.93 | 6.526 | 0.836 | -22.925 |
| sarimax | 469 | 4.162 | 5.48 | 0.884 | -3.764 |
| lstm | 469 | 7.803 | 9.883 | 0.624 | -94.562 |

## precipitation

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 469 | 0.003 | 0.033 | -0.03 | 0.0 |
| random_forest | 469 | 0.043 | 0.089 | -6.738 | -1155.703 |
| sarimax | 469 | 0.003 | 0.032 | -0.016 | 2.866 |
| lstm | 469 | 0.006 | 0.033 | -0.054 | -63.717 |

## uv_index

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 469 | 0.061 | 0.151 | 0.979 | 0.0 |
| random_forest | 469 | 0.123 | 0.361 | 0.88 | -102.498 |
| sarimax | 469 | 0.073 | 0.172 | 0.973 | -19.923 |
| lstm | 469 | 0.196 | 0.371 | 0.874 | -223.399 |

## AQI

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 469 | 38.588 | 49.152 | 0.326 | 0.0 |
| random_forest | 469 | 46.551 | 57.015 | 0.093 | -20.634 |
| sarimax | 469 | 40.79 | 52.133 | 0.241 | -5.705 |
| lstm | 469 | 35.331 | 44.251 | 0.453 | 8.441 |

## wind_speed

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 469 | 0.562 | 0.696 | -0.764 | 0.0 |
| random_forest | 469 | 0.64 | 0.766 | -1.136 | -13.794 |
| sarimax | 469 | 0.5 | 0.612 | -0.364 | 10.974 |
| lstm | 469 | 0.51 | 0.628 | -0.437 | 9.295 |

## rain_probability

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| random_forest | 493 | 5.772 | 13.922 | 0.025 | 10.764 |
| naive_baseline | 493 | 2.434 | 15.602 | -0.225 | 0.0 |

## wind_direction

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| random_forest | 493 | 63.533 | 79.977 | 0.015 | -4.014 |
| naive_baseline | 493 | 61.081 | 78.994 | 0.039 | 0.0 |

## Top 3 SHAP features (Random Forest)

- temperature: temperature, temperature_rolling_3h, wind_dir_cos
- humidity: humidity, hour, hour_cos
- precipitation: precipitation, humidity, humidity_rolling_3h
- uv_index: uv_index, hour_cos, SO2
- AQI: AQI, day_of_week, SO2
- wind_speed: PM10, temperature_rolling_3h, PM2.5

## Notes

- Positive MAE_vs_naive_% means the model is better than the naive baseline.
- SARIMAX forecasts the next 24 hours in blocks, so its forecast horizon is 1 to 24 hours. This is slightly easier than the exact 24 hours ahead of the other models.
- precipitation is mostly zero, so R2 can be misleading. Use MAE for it.
- rain_probability is in percent (the target is 0 or 100) and is compared with the baseline by RMSE (Brier score), because MAE favours hard 0 / 100 guesses. wind_direction errors are circular (shortest angle, degrees).