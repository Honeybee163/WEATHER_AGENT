# Model Comparison Report

All models are compared on the same validation hours, 24 hours ahead. The test set is not used.

## Best model of each metric (lowest validation MAE)

| metric | model | rows | MAE | RMSE | R2 | MAE_vs_naive_% | beats_naive |
| --- | --- | --- | --- | --- | --- | --- | --- |
| temperature | sarimax | 469 | 0.708 | 0.918 | 0.944 | -13.254 | False |
| humidity | sarimax | 469 | 4.273 | 5.679 | 0.877 | -5.583 | False |
| precipitation | sarimax | 469 | 0.006 | 0.058 | 0.125 | -6.792 | False |
| uv_index | sarimax | 469 | 0.075 | 0.175 | 0.972 | -20.837 | False |
| AQI | lstm | 469 | 35.336 | 44.19 | 0.453 | 9.058 | True |
| wind_speed | sarimax | 469 | 0.501 | 0.612 | -0.364 | 11.025 | True |
| rain_probability | random_forest | 493 | 5.823 | 13.928 | 0.024 | 17.351 | True |
| wind_direction | random_forest | 493 | 64.095 | 80.769 | -0.006 | -4.851 | False |

## temperature

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 469 | 0.625 | 0.861 | 0.951 | 0.0 |
| random_forest | 469 | 2.332 | 2.99 | 0.408 | -273.129 |
| sarimax | 469 | 0.708 | 0.918 | 0.944 | -13.254 |
| lstm | 469 | 2.875 | 3.33 | 0.266 | -359.92 |

## humidity

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 469 | 4.047 | 5.415 | 0.888 | 0.0 |
| random_forest | 469 | 5.067 | 6.764 | 0.825 | -25.206 |
| sarimax | 469 | 4.273 | 5.679 | 0.877 | -5.583 |
| lstm | 469 | 8.064 | 10.286 | 0.595 | -99.271 |

## precipitation

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 469 | 0.006 | 0.057 | 0.175 | 0.0 |
| random_forest | 469 | 0.044 | 0.101 | -1.626 | -662.232 |
| sarimax | 469 | 0.006 | 0.058 | 0.125 | -6.792 |
| lstm | 469 | 0.009 | 0.063 | -0.022 | -50.929 |

## uv_index

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 469 | 0.062 | 0.153 | 0.978 | 0.0 |
| random_forest | 469 | 0.129 | 0.383 | 0.865 | -108.224 |
| sarimax | 469 | 0.075 | 0.175 | 0.972 | -20.837 |
| lstm | 469 | 0.194 | 0.362 | 0.879 | -211.602 |

## AQI

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 469 | 38.855 | 49.294 | 0.319 | 0.0 |
| random_forest | 469 | 46.77 | 57.009 | 0.089 | -20.372 |
| sarimax | 469 | 41.07 | 52.305 | 0.234 | -5.701 |
| lstm | 469 | 35.336 | 44.19 | 0.453 | 9.058 |

## wind_speed

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 469 | 0.563 | 0.697 | -0.766 | 0.0 |
| random_forest | 469 | 0.637 | 0.762 | -1.112 | -13.172 |
| sarimax | 469 | 0.501 | 0.612 | -0.364 | 11.025 |
| lstm | 469 | 0.514 | 0.631 | -0.45 | 8.811 |

## rain_probability

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| random_forest | 493 | 5.823 | 13.928 | 0.024 | 17.351 |
| naive_baseline | 493 | 2.84 | 16.852 | -0.429 | 0.0 |

## wind_direction

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| random_forest | 493 | 64.095 | 80.769 | -0.006 | -4.851 |
| naive_baseline | 493 | 61.13 | 79.034 | 0.037 | 0.0 |

## Top 3 SHAP features (Random Forest)

- temperature: temperature, temperature_rolling_3h, day_of_week
- humidity: humidity, hour, hour_cos
- precipitation: precipitation, humidity, humidity_rolling_3h
- uv_index: uv_index, hour_cos, humidity
- AQI: AQI, day_of_week, SO2
- wind_speed: PM10, temperature_rolling_3h, PM2.5

## Notes

- Positive MAE_vs_naive_% means the model is better than the naive baseline.
- SARIMAX forecasts the next 24 hours in blocks, so its forecast horizon is 1 to 24 hours. This is slightly easier than the exact 24 hours ahead of the other models.
- precipitation is mostly zero, so R2 can be misleading. Use MAE for it.
- rain_probability is in percent (the target is 0 or 100) and is compared with the baseline by RMSE (Brier score), because MAE favours hard 0 / 100 guesses. wind_direction errors are circular (shortest angle, degrees).