# Model Comparison Report

All models are compared on the same validation hours, 24 hours ahead. The test set is not used.

## Best model of each metric (lowest validation MAE)

| metric | model | rows | MAE | RMSE | R2 | MAE_vs_naive_% | beats_naive |
| --- | --- | --- | --- | --- | --- | --- | --- |
| temperature | sarimax | 490 | 0.752 | 0.991 | 0.932 | -5.56 | False |
| humidity | sarimax | 490 | 5.222 | 7.315 | 0.773 | -7.241 | False |
| precipitation | lstm | 490 | 0.028 | 0.142 | -0.031 | 0.459 | True |
| uv_index | sarimax | 490 | 0.111 | 0.303 | 0.898 | -20.118 | False |
| AQI | lstm | 490 | 34.918 | 43.537 | 0.385 | 3.098 | True |
| wind_speed | sarimax | 490 | 0.497 | 0.625 | -0.305 | 5.743 | True |
| rain_probability | random_forest | 514 | 9.34 | 23.602 | 0.017 | 12.03 | True |
| wind_direction | random_forest | 514 | 66.278 | 81.374 | -0.193 | -4.992 | False |

## temperature

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 490 | 0.713 | 0.986 | 0.932 | 0.0 |
| random_forest | 490 | 0.874 | 1.173 | 0.904 | -22.693 |
| sarimax | 490 | 0.752 | 0.991 | 0.932 | -5.56 |
| lstm | 490 | 2.465 | 2.939 | 0.399 | -245.909 |

## humidity

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 490 | 4.869 | 7.123 | 0.785 | 0.0 |
| random_forest | 490 | 5.652 | 7.721 | 0.747 | -16.073 |
| sarimax | 490 | 5.222 | 7.315 | 0.773 | -7.241 |
| lstm | 490 | 9.833 | 11.951 | 0.394 | -101.936 |

## precipitation

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 490 | 0.028 | 0.155 | -0.24 | 0.0 |
| random_forest | 490 | 0.074 | 0.181 | -0.692 | -165.523 |
| sarimax | 490 | 0.029 | 0.15 | -0.152 | -4.719 |
| lstm | 490 | 0.028 | 0.142 | -0.031 | 0.459 |

## uv_index

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 490 | 0.093 | 0.283 | 0.912 | 0.0 |
| random_forest | 490 | 0.168 | 0.459 | 0.767 | -81.64 |
| sarimax | 490 | 0.111 | 0.303 | 0.898 | -20.118 |
| lstm | 490 | 0.206 | 0.378 | 0.842 | -122.915 |

## AQI

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 490 | 36.035 | 47.206 | 0.277 | 0.0 |
| random_forest | 490 | 44.31 | 56.2 | -0.024 | -22.964 |
| sarimax | 490 | 37.378 | 50.211 | 0.182 | -3.729 |
| lstm | 490 | 34.918 | 43.537 | 0.385 | 3.098 |

## wind_speed

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 490 | 0.527 | 0.663 | -0.47 | 0.0 |
| random_forest | 490 | 0.611 | 0.744 | -0.85 | -15.898 |
| sarimax | 490 | 0.497 | 0.625 | -0.305 | 5.743 |
| lstm | 490 | 0.543 | 0.663 | -0.469 | -3.155 |

## rain_probability

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| random_forest | 514 | 9.34 | 23.602 | 0.017 | 12.03 |
| naive_baseline | 514 | 7.198 | 26.83 | -0.27 | 0.0 |

## wind_direction

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| random_forest | 514 | 66.278 | 81.374 | -0.193 | -4.992 |
| naive_baseline | 514 | 63.126 | 79.404 | -0.136 | 0.0 |

## Top 3 SHAP features (Random Forest)

- temperature: temperature, temperature_rolling_3h, PM10
- humidity: humidity, hour, hour_cos
- precipitation: precipitation, humidity, temperature_rolling_3h
- uv_index: uv_index, hour_cos, humidity
- AQI: AQI, day_of_week, SO2
- wind_speed: PM10, temperature_rolling_3h, wind_speed_rolling_3h

## Notes

- Positive MAE_vs_naive_% means the model is better than the naive baseline.
- SARIMAX forecasts the next 24 hours in blocks, so its forecast horizon is 1 to 24 hours. This is slightly easier than the exact 24 hours ahead of the other models.
- precipitation is mostly zero, so R2 can be misleading. Use MAE for it.
- rain_probability is in percent (the target is 0 or 100) and is compared with the baseline by RMSE (Brier score), because MAE favours hard 0 / 100 guesses. wind_direction errors are circular (shortest angle, degrees).