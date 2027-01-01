# Model Comparison Report

All models are compared on the same validation hours, 24 hours ahead. The test set is not used.

## Best model of each metric (lowest validation MAE)

| metric | model | rows | MAE | RMSE | R2 | MAE_vs_naive_% | beats_naive |
| --- | --- | --- | --- | --- | --- | --- | --- |
| temperature | sarimax | 487 | 0.713 | 0.929 | 0.94 | -5.871 | False |
| humidity | sarimax | 487 | 4.992 | 6.81 | 0.803 | -9.357 | False |
| precipitation | lstm | 487 | 0.016 | 0.085 | -0.027 | 7.766 | True |
| uv_index | sarimax | 487 | 0.096 | 0.238 | 0.938 | -24.162 | False |
| AQI | lstm | 487 | 35.119 | 44.183 | 0.348 | 1.617 | True |
| wind_speed | sarimax | 487 | 0.497 | 0.624 | -0.339 | 7.36 | True |
| rain_probability | random_forest | 511 | 7.779 | 20.398 | -0.01 | 14.376 | True |
| wind_direction | random_forest | 511 | 65.6 | 80.8 | -0.149 | -5.437 | False |

## temperature

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 487 | 0.674 | 0.915 | 0.942 | 0.0 |
| random_forest | 487 | 0.843 | 1.127 | 0.912 | -25.132 |
| sarimax | 487 | 0.713 | 0.929 | 0.94 | -5.871 |
| lstm | 487 | 2.407 | 2.894 | 0.419 | -257.19 |

## humidity

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 487 | 4.565 | 6.363 | 0.828 | 0.0 |
| random_forest | 487 | 5.258 | 6.978 | 0.793 | -15.186 |
| sarimax | 487 | 4.992 | 6.81 | 0.803 | -9.357 |
| lstm | 487 | 8.307 | 10.299 | 0.55 | -81.984 |

## precipitation

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 487 | 0.017 | 0.107 | -0.621 | 0.0 |
| random_forest | 487 | 0.063 | 0.141 | -1.852 | -259.504 |
| sarimax | 487 | 0.019 | 0.098 | -0.378 | -7.551 |
| lstm | 487 | 0.016 | 0.085 | -0.027 | 7.766 |

## uv_index

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 487 | 0.077 | 0.213 | 0.95 | 0.0 |
| random_forest | 487 | 0.151 | 0.414 | 0.811 | -95.792 |
| sarimax | 487 | 0.096 | 0.238 | 0.938 | -24.162 |
| lstm | 487 | 0.22 | 0.404 | 0.82 | -185.88 |

## AQI

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 487 | 35.696 | 47.123 | 0.259 | 0.0 |
| random_forest | 487 | 44.404 | 56.083 | -0.05 | -24.395 |
| sarimax | 487 | 37.044 | 50.126 | 0.161 | -3.777 |
| lstm | 487 | 35.119 | 44.183 | 0.348 | 1.617 |

## wind_speed

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 487 | 0.536 | 0.673 | -0.558 | 0.0 |
| random_forest | 487 | 0.608 | 0.748 | -0.921 | -13.336 |
| sarimax | 487 | 0.497 | 0.624 | -0.339 | 7.36 |
| lstm | 487 | 0.517 | 0.634 | -0.38 | 3.609 |

## rain_probability

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| random_forest | 511 | 7.779 | 20.398 | -0.01 | 14.376 |
| naive_baseline | 511 | 5.675 | 23.823 | -0.377 | 0.0 |

## wind_direction

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| random_forest | 511 | 65.6 | 80.8 | -0.149 | -5.437 |
| naive_baseline | 511 | 62.217 | 78.888 | -0.095 | 0.0 |

## Top 3 SHAP features (Random Forest)

- temperature: temperature, temperature_rolling_3h, PM10
- humidity: humidity, hour, hour_cos
- precipitation: precipitation, humidity, temperature_rolling_3h
- uv_index: uv_index, hour_cos, humidity
- AQI: AQI, day_of_week, SO2
- wind_speed: PM10, temperature_rolling_3h, wind_speed

## Notes

- Positive MAE_vs_naive_% means the model is better than the naive baseline.
- SARIMAX forecasts the next 24 hours in blocks, so its forecast horizon is 1 to 24 hours. This is slightly easier than the exact 24 hours ahead of the other models.
- precipitation is mostly zero, so R2 can be misleading. Use MAE for it.
- rain_probability is in percent (the target is 0 or 100) and is compared with the baseline by RMSE (Brier score), because MAE favours hard 0 / 100 guesses. wind_direction errors are circular (shortest angle, degrees).