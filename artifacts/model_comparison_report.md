# Model Comparison Report

All models are compared on the same validation hours, 24 hours ahead. The test set is not used.

## Best model of each metric (lowest validation MAE)

| metric | model | rows | MAE | RMSE | R2 | MAE_vs_naive_% | beats_naive |
| --- | --- | --- | --- | --- | --- | --- | --- |
| temperature | sarimax | 477 | 0.699 | 0.919 | 0.944 | -8.337 | False |
| humidity | sarimax | 477 | 4.4 | 6.063 | 0.855 | -3.637 | False |
| precipitation | sarimax | 477 | 0.015 | 0.088 | -0.256 | 9.992 | True |
| uv_index | sarimax | 477 | 0.081 | 0.208 | 0.955 | -14.959 | False |
| AQI | lstm | 477 | 32.143 | 41.438 | 0.462 | 17.515 | True |
| wind_speed | lstm | 477 | 0.452 | 0.558 | -0.019 | 20.297 | True |
| rain_probability | random_forest | 501 | 5.809 | 13.886 | 0.014 | 22.299 | True |
| wind_direction | random_forest | 501 | 62.258 | 78.214 | 0.003 | -0.358 | False |

## temperature

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 477 | 0.646 | 0.899 | 0.947 | 0.0 |
| random_forest | 477 | 1.425 | 1.9 | 0.761 | -120.724 |
| sarimax | 477 | 0.699 | 0.919 | 0.944 | -8.337 |
| lstm | 477 | 3.717 | 4.153 | -0.139 | -475.71 |

## humidity

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 477 | 4.245 | 6.087 | 0.854 | 0.0 |
| random_forest | 477 | 5.219 | 6.984 | 0.808 | -22.943 |
| sarimax | 477 | 4.4 | 6.063 | 0.855 | -3.637 |
| lstm | 477 | 7.542 | 9.637 | 0.635 | -77.646 |

## precipitation

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 477 | 0.016 | 0.103 | -0.717 | 0.0 |
| random_forest | 477 | 0.064 | 0.14 | -2.166 | -294.36 |
| sarimax | 477 | 0.015 | 0.088 | -0.256 | 9.992 |
| lstm | 477 | 0.022 | 0.083 | -0.11 | -34.041 |

## uv_index

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 477 | 0.07 | 0.206 | 0.956 | 0.0 |
| random_forest | 477 | 0.143 | 0.414 | 0.823 | -102.97 |
| sarimax | 477 | 0.081 | 0.208 | 0.955 | -14.959 |
| lstm | 477 | 0.238 | 0.466 | 0.776 | -238.955 |

## AQI

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 477 | 38.969 | 49.098 | 0.244 | 0.0 |
| random_forest | 477 | 45.42 | 57.062 | -0.021 | -16.556 |
| sarimax | 477 | 40.861 | 51.923 | 0.155 | -4.855 |
| lstm | 477 | 32.143 | 41.438 | 0.462 | 17.515 |

## wind_speed

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 477 | 0.567 | 0.702 | -0.616 | 0.0 |
| random_forest | 477 | 0.642 | 0.774 | -0.96 | -13.281 |
| sarimax | 477 | 0.5 | 0.626 | -0.283 | 11.682 |
| lstm | 477 | 0.452 | 0.558 | -0.019 | 20.297 |

## rain_probability

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| random_forest | 501 | 5.809 | 13.886 | 0.014 | 22.299 |
| naive_baseline | 501 | 3.194 | 17.871 | -0.633 | 0.0 |

## wind_direction

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| random_forest | 501 | 62.258 | 78.214 | 0.003 | -0.358 |
| naive_baseline | 501 | 62.036 | 79.389 | -0.027 | 0.0 |

## Top 3 SHAP features (Random Forest)

- temperature: temperature, temperature_rolling_3h, wind_dir_sin
- humidity: humidity, hour, temperature
- precipitation: humidity, precipitation, temperature_rolling_3h
- uv_index: uv_index, hour_cos, humidity
- AQI: AQI, day_of_week, SO2
- wind_speed: PM10, temperature_rolling_3h, wind_speed

## Notes

- Positive MAE_vs_naive_% means the model is better than the naive baseline.
- SARIMAX forecasts the next 24 hours in blocks, so its forecast horizon is 1 to 24 hours. This is slightly easier than the exact 24 hours ahead of the other models.
- precipitation is mostly zero, so R2 can be misleading. Use MAE for it.
- rain_probability is in percent (the target is 0 or 100) and is compared with the baseline by RMSE (Brier score), because MAE favours hard 0 / 100 guesses. wind_direction errors are circular (shortest angle, degrees).