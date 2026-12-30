# Model Comparison Report

All models are compared on the same validation hours, 24 hours ahead. The test set is not used.

## Best model of each metric (lowest validation MAE)

| metric | model | rows | MAE | RMSE | R2 | MAE_vs_naive_% | beats_naive |
| --- | --- | --- | --- | --- | --- | --- | --- |
| temperature | sarimax | 480 | 0.699 | 0.918 | 0.943 | -6.762 | False |
| humidity | sarimax | 480 | 4.784 | 6.63 | 0.819 | -7.515 | False |
| precipitation | sarimax | 480 | 0.018 | 0.094 | -0.434 | -8.229 | False |
| uv_index | sarimax | 480 | 0.09 | 0.232 | 0.945 | -21.53 | False |
| AQI | lstm | 480 | 35.985 | 45.322 | 0.313 | 5.628 | True |
| wind_speed | sarimax | 480 | 0.496 | 0.622 | -0.283 | 10.493 | True |
| rain_probability | random_forest | 504 | 5.871 | 13.886 | 0.008 | 22.064 | True |
| wind_direction | random_forest | 504 | 62.242 | 77.712 | 0.008 | -0.729 | False |

## temperature

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 480 | 0.654 | 0.901 | 0.946 | 0.0 |
| random_forest | 480 | 1.377 | 1.84 | 0.773 | -110.443 |
| sarimax | 480 | 0.699 | 0.918 | 0.943 | -6.762 |
| lstm | 480 | 2.86 | 3.321 | 0.26 | -336.923 |

## humidity

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 480 | 4.45 | 6.222 | 0.841 | 0.0 |
| random_forest | 480 | 5.182 | 6.935 | 0.802 | -16.445 |
| sarimax | 480 | 4.784 | 6.63 | 0.819 | -7.515 |
| lstm | 480 | 8.726 | 10.768 | 0.523 | -96.081 |

## precipitation

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 480 | 0.016 | 0.102 | -0.717 | 0.0 |
| random_forest | 480 | 0.064 | 0.137 | -2.061 | -291.774 |
| sarimax | 480 | 0.018 | 0.094 | -0.434 | -8.229 |
| lstm | 480 | 0.019 | 0.081 | -0.068 | -18.275 |

## uv_index

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 480 | 0.074 | 0.21 | 0.955 | 0.0 |
| random_forest | 480 | 0.145 | 0.413 | 0.825 | -96.902 |
| sarimax | 480 | 0.09 | 0.232 | 0.945 | -21.53 |
| lstm | 480 | 0.229 | 0.389 | 0.845 | -210.612 |

## AQI

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 480 | 38.131 | 48.62 | 0.209 | 0.0 |
| random_forest | 480 | 45.104 | 56.785 | -0.079 | -18.287 |
| sarimax | 480 | 39.649 | 51.52 | 0.112 | -3.98 |
| lstm | 480 | 35.985 | 45.322 | 0.313 | 5.628 |

## wind_speed

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 480 | 0.554 | 0.69 | -0.574 | 0.0 |
| random_forest | 480 | 0.628 | 0.761 | -0.916 | -13.282 |
| sarimax | 480 | 0.496 | 0.622 | -0.283 | 10.493 |
| lstm | 480 | 0.512 | 0.632 | -0.32 | 7.594 |

## rain_probability

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| random_forest | 504 | 5.871 | 13.886 | 0.008 | 22.064 |
| naive_baseline | 504 | 3.175 | 17.817 | -0.632 | 0.0 |

## wind_direction

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| random_forest | 504 | 62.242 | 77.712 | 0.008 | -0.729 |
| naive_baseline | 504 | 61.792 | 79.08 | -0.027 | 0.0 |

## Top 3 SHAP features (Random Forest)

- temperature: temperature, temperature_rolling_3h, wind_dir_sin
- humidity: humidity, hour, temperature
- precipitation: precipitation, humidity, humidity_rolling_3h
- uv_index: uv_index, hour_cos, humidity
- AQI: AQI, day_of_week, SO2
- wind_speed: PM10, temperature_rolling_3h, CO

## Notes

- Positive MAE_vs_naive_% means the model is better than the naive baseline.
- SARIMAX forecasts the next 24 hours in blocks, so its forecast horizon is 1 to 24 hours. This is slightly easier than the exact 24 hours ahead of the other models.
- precipitation is mostly zero, so R2 can be misleading. Use MAE for it.
- rain_probability is in percent (the target is 0 or 100) and is compared with the baseline by RMSE (Brier score), because MAE favours hard 0 / 100 guesses. wind_direction errors are circular (shortest angle, degrees).