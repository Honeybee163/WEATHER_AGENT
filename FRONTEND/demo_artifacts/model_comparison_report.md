# Model Comparison Report

All models are compared on the same validation hours, 24 hours ahead. The test set is not used.

## Best model of each metric (lowest validation MAE)

| metric | model | rows | MAE | RMSE | R2 | MAE_vs_naive_% | beats_naive |
| --- | --- | --- | --- | --- | --- | --- | --- |
| temperature | sarimax | 330 | 1.005 | 1.22 | 0.924 | 16.127 | True |
| humidity | random_forest | 330 | 5.513 | 6.94 | 0.512 | 19.007 | True |
| precipitation | sarimax | 320 | 0.303 | 0.729 | -0.393 | 6.929 | True |
| uv_index | sarimax | 320 | 0.001 | 0.001 | 1.0 | 93.609 | True |
| AQI | sarimax | 324 | 20.251 | 25.277 | 0.363 | 11.279 | True |
| wind_speed | random_forest | 330 | 0.86 | 1.029 | -0.083 | 20.922 | True |
| rain_probability | random_forest | 342 | 20.706 | 30.414 | -0.061 | -7.292 | False |
| wind_direction | random_forest | 354 | 30.576 | 38.734 | -0.118 | 18.477 | True |

## temperature

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 330 | 1.198 | 1.432 | 0.895 | 0.0 |
| random_forest | 330 | 1.195 | 1.458 | 0.891 | 0.272 |
| sarimax | 330 | 1.005 | 1.22 | 0.924 | 16.127 |

## humidity

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 330 | 6.806 | 8.796 | 0.215 | 0.0 |
| random_forest | 330 | 5.513 | 6.94 | 0.512 | 19.007 |
| sarimax | 330 | 5.807 | 7.624 | 0.411 | 14.686 |

## precipitation

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 320 | 0.325 | 0.862 | -0.947 | 0.0 |
| random_forest | 320 | 0.475 | 0.674 | -0.191 | -45.964 |
| sarimax | 320 | 0.303 | 0.729 | -0.393 | 6.929 |

## uv_index

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 320 | 0.012 | 0.018 | 1.0 | 0.0 |
| random_forest | 320 | 0.079 | 0.165 | 0.995 | -582.524 |
| sarimax | 320 | 0.001 | 0.001 | 1.0 | 93.609 |

## AQI

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 324 | 22.826 | 29.156 | 0.152 | 0.0 |
| random_forest | 324 | 22.213 | 26.845 | 0.281 | 2.686 |
| sarimax | 324 | 20.251 | 25.277 | 0.363 | 11.279 |

## wind_speed

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 330 | 1.088 | 1.428 | -1.087 | 0.0 |
| random_forest | 330 | 0.86 | 1.029 | -0.083 | 20.922 |
| sarimax | 330 | 0.945 | 1.226 | -0.537 | 13.144 |

## rain_probability

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| random_forest | 342 | 20.706 | 30.414 | -0.061 | -7.292 |
| naive_baseline | 342 | 19.298 | 43.93 | -1.214 | 0.0 |

## wind_direction

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| random_forest | 354 | 30.576 | 38.734 | -0.118 | 18.477 |
| naive_baseline | 354 | 37.506 | 46.237 | -0.593 | 0.0 |

## Top 3 SHAP features (Random Forest)

- temperature: temperature, temperature_rolling_3h, uv_index
- humidity: temperature, temperature_rolling_3h, uv_index
- precipitation: month_sin, day, temperature
- uv_index: O3, uv_index, day
- AQI: AQI_rolling_3h, temperature_rolling_3h, month
- wind_speed: temperature_rolling_3h, SO2, AQI_change

## Notes

- Positive MAE_vs_naive_% means the model is better than the naive baseline.
- SARIMAX forecasts the next 24 hours in blocks, so its forecast horizon is 1 to 24 hours. This is slightly easier than the exact 24 hours ahead of the other models.
- precipitation is mostly zero, so R2 can be misleading. Use MAE for it.
- rain_probability is in percent (the target is 0 or 100), wind_direction errors are circular (shortest angle, degrees).