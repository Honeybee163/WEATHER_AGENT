# Model Comparison Report

All models are compared on the same validation hours, 24 hours ahead. The test set is not used.

## Best model of each metric (lowest validation MAE)

| metric | model | rows | MAE | RMSE | R2 | MAE_vs_naive_% | beats_naive |
| --- | --- | --- | --- | --- | --- | --- | --- |
| temperature | sarimax | 483 | 0.706 | 0.924 | 0.941 | -6.384 | False |
| humidity | sarimax | 483 | 4.824 | 6.653 | 0.809 | -9.434 | False |
| precipitation | sarimax | 483 | 0.017 | 0.093 | -0.434 | -8.229 | False |
| uv_index | sarimax | 483 | 0.095 | 0.239 | 0.94 | -24.112 | False |
| AQI | lstm | 483 | 34.503 | 43.83 | 0.36 | 5.167 | True |
| wind_speed | sarimax | 483 | 0.5 | 0.626 | -0.34 | 8.678 | True |
| rain_probability | random_forest | 507 | 5.687 | 14.381 | 0.026 | 21.464 | True |
| wind_direction | random_forest | 507 | 61.447 | 77.257 | -0.012 | -0.83 | False |

## temperature

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 483 | 0.664 | 0.908 | 0.943 | 0.0 |
| random_forest | 483 | 1.073 | 1.439 | 0.856 | -61.513 |
| sarimax | 483 | 0.706 | 0.924 | 0.941 | -6.384 |
| lstm | 483 | 2.492 | 2.949 | 0.395 | -275.197 |

## humidity

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 483 | 4.408 | 6.196 | 0.834 | 0.0 |
| random_forest | 483 | 5.224 | 6.946 | 0.792 | -18.519 |
| sarimax | 483 | 4.824 | 6.653 | 0.809 | -9.434 |
| lstm | 483 | 8.759 | 10.81 | 0.496 | -98.712 |

## precipitation

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 483 | 0.016 | 0.102 | -0.717 | 0.0 |
| random_forest | 483 | 0.062 | 0.137 | -2.084 | -281.821 |
| sarimax | 483 | 0.017 | 0.093 | -0.434 | -8.229 |
| lstm | 483 | 0.019 | 0.081 | -0.069 | -17.849 |

## uv_index

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 483 | 0.077 | 0.213 | 0.952 | 0.0 |
| random_forest | 483 | 0.147 | 0.411 | 0.822 | -91.696 |
| sarimax | 483 | 0.095 | 0.239 | 0.94 | -24.112 |
| lstm | 483 | 0.235 | 0.44 | 0.796 | -205.261 |

## AQI

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 483 | 36.383 | 47.543 | 0.247 | 0.0 |
| random_forest | 483 | 45.141 | 56.898 | -0.079 | -24.072 |
| sarimax | 483 | 37.784 | 50.649 | 0.145 | -3.852 |
| lstm | 483 | 34.503 | 43.83 | 0.36 | 5.167 |

## wind_speed

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 483 | 0.547 | 0.685 | -0.602 | 0.0 |
| random_forest | 483 | 0.62 | 0.754 | -0.942 | -13.219 |
| sarimax | 483 | 0.5 | 0.626 | -0.34 | 8.678 |
| lstm | 483 | 0.513 | 0.628 | -0.346 | 6.379 |

## rain_probability

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| random_forest | 507 | 5.687 | 14.381 | 0.026 | 21.464 |
| naive_baseline | 507 | 3.353 | 18.311 | -0.58 | 0.0 |

## wind_direction

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| random_forest | 507 | 61.447 | 77.257 | -0.012 | -0.83 |
| naive_baseline | 507 | 60.941 | 78.081 | -0.033 | 0.0 |

## Top 3 SHAP features (Random Forest)

- temperature: temperature, temperature_rolling_3h, wind_dir_sin
- humidity: humidity, hour, temperature
- precipitation: precipitation, humidity, temperature_rolling_3h
- uv_index: uv_index, hour_cos, humidity
- AQI: AQI, day_of_week, SO2
- wind_speed: PM10, temperature_rolling_3h, wind_speed

## Notes

- Positive MAE_vs_naive_% means the model is better than the naive baseline.
- SARIMAX forecasts the next 24 hours in blocks, so its forecast horizon is 1 to 24 hours. This is slightly easier than the exact 24 hours ahead of the other models.
- precipitation is mostly zero, so R2 can be misleading. Use MAE for it.
- rain_probability is in percent (the target is 0 or 100) and is compared with the baseline by RMSE (Brier score), because MAE favours hard 0 / 100 guesses. wind_direction errors are circular (shortest angle, degrees).