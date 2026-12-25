# Model Comparison Report

All models are compared on the same validation hours, 24 hours ahead. The test set is not used.

## Best model of each metric (lowest validation MAE)

| metric | model | rows | MAE | RMSE | R2 | MAE_vs_naive_% | beats_naive |
| --- | --- | --- | --- | --- | --- | --- | --- |
| temperature | sarimax | 460 | 0.671 | 0.848 | 0.956 | -15.68 | False |
| humidity | sarimax | 460 | 3.922 | 4.951 | 0.899 | 5.145 | True |
| precipitation | sarimax | 460 | 0.0 | 0.007 | 0.0 | nan | False |
| uv_index | sarimax | 460 | 0.067 | 0.154 | 0.98 | -16.397 | False |
| AQI | lstm | 460 | 32.153 | 40.771 | 0.469 | 6.181 | True |
| wind_speed | lstm | 460 | 0.486 | 0.625 | -0.388 | 17.192 | True |
| rain_probability | random_forest | 484 | 4.316 | 5.111 | nan | nan | False |
| wind_direction | random_forest | 484 | 66.035 | 82.317 | -0.055 | -10.222 | False |

## temperature

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 460 | 0.58 | 0.785 | 0.963 | 0.0 |
| random_forest | 460 | 2.129 | 2.762 | 0.538 | -266.956 |
| sarimax | 460 | 0.671 | 0.848 | 0.956 | -15.68 |
| lstm | 460 | 2.369 | 2.76 | 0.539 | -308.366 |

## humidity

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 460 | 4.135 | 5.321 | 0.884 | 0.0 |
| random_forest | 460 | 4.276 | 5.454 | 0.878 | -3.423 |
| sarimax | 460 | 3.922 | 4.951 | 0.899 | 5.145 |
| lstm | 460 | 5.716 | 6.99 | 0.8 | -38.233 |

## precipitation

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 460 | 0.0 | 0.0 | 1.0 | nan |
| random_forest | 460 | 0.042 | 0.086 | 0.0 | nan |
| sarimax | 460 | 0.0 | 0.007 | 0.0 | nan |
| lstm | 460 | 0.007 | 0.021 | 0.0 | nan |

## uv_index

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 460 | 0.058 | 0.138 | 0.984 | 0.0 |
| random_forest | 460 | 0.098 | 0.224 | 0.958 | -71.1 |
| sarimax | 460 | 0.067 | 0.154 | 0.98 | -16.397 |
| lstm | 460 | 0.207 | 0.349 | 0.897 | -259.38 |

## AQI

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 460 | 34.272 | 44.153 | 0.378 | 0.0 |
| random_forest | 460 | 41.679 | 51.483 | 0.154 | -21.614 |
| sarimax | 460 | 36.146 | 46.546 | 0.308 | -5.467 |
| lstm | 460 | 32.153 | 40.771 | 0.469 | 6.181 |

## wind_speed

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 460 | 0.587 | 0.73 | -0.897 | 0.0 |
| random_forest | 460 | 0.625 | 0.75 | -1.002 | -6.346 |
| sarimax | 460 | 0.512 | 0.624 | -0.386 | 12.77 |
| lstm | 460 | 0.486 | 0.625 | -0.388 | 17.192 |

## rain_probability

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| random_forest | 484 | 4.316 | 5.111 | nan | nan |
| naive_baseline | 484 | 0.0 | 0.0 | nan | nan |

## wind_direction

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| random_forest | 484 | 66.035 | 82.317 | -0.055 | -10.222 |
| naive_baseline | 484 | 59.911 | 77.419 | 0.067 | 0.0 |

## Top 3 SHAP features (Random Forest)

- temperature: temperature, temperature_rolling_3h, wind_dir_cos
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