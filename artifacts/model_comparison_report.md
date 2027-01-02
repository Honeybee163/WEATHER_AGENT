# Model Comparison Report

All models are compared on the same validation hours, 24 hours ahead. The test set is not used.

## Best model of each metric (lowest validation MAE)

| metric | model | rows | MAE | RMSE | R2 | MAE_vs_naive_% | beats_naive |
| --- | --- | --- | --- | --- | --- | --- | --- |
| temperature | sarimax | 492 | 0.806 | 1.098 | 0.915 | -4.909 | False |
| humidity | sarimax | 492 | 5.787 | 8.634 | 0.686 | -5.969 | False |
| precipitation | lstm | 492 | 0.027 | 0.142 | -0.029 | 8.14 | True |
| uv_index | sarimax | 492 | 0.117 | 0.323 | 0.88 | -19.407 | False |
| AQI | lstm | 492 | 36.504 | 44.768 | 0.381 | 0.14 | True |
| wind_speed | sarimax | 492 | 0.506 | 0.636 | -0.269 | 4.668 | True |
| rain_probability | random_forest | 516 | 9.796 | 24.283 | 0.015 | 13.853 | True |
| wind_direction | random_forest | 516 | 64.619 | 79.376 | -0.16 | -4.309 | False |

## temperature

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 492 | 0.768 | 1.105 | 0.914 | 0.0 |
| random_forest | 492 | 0.877 | 1.188 | 0.901 | -14.111 |
| sarimax | 492 | 0.806 | 1.098 | 0.915 | -4.909 |
| lstm | 492 | 2.525 | 3.019 | 0.36 | -228.743 |

## humidity

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 492 | 5.461 | 8.676 | 0.683 | 0.0 |
| random_forest | 492 | 6.182 | 9.071 | 0.654 | -13.199 |
| sarimax | 492 | 5.787 | 8.634 | 0.686 | -5.969 |
| lstm | 492 | 9.566 | 12.33 | 0.36 | -75.154 |

## precipitation

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 492 | 0.03 | 0.159 | -0.291 | 0.0 |
| random_forest | 492 | 0.076 | 0.182 | -0.698 | -155.064 |
| sarimax | 492 | 0.031 | 0.151 | -0.168 | -2.183 |
| lstm | 492 | 0.027 | 0.142 | -0.029 | 8.14 |

## uv_index

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 492 | 0.098 | 0.302 | 0.895 | 0.0 |
| random_forest | 492 | 0.174 | 0.472 | 0.744 | -77.45 |
| sarimax | 492 | 0.117 | 0.323 | 0.88 | -19.407 |
| lstm | 492 | 0.236 | 0.44 | 0.778 | -140.447 |

## AQI

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 492 | 36.555 | 47.481 | 0.304 | 0.0 |
| random_forest | 492 | 43.848 | 55.616 | 0.045 | -19.951 |
| sarimax | 492 | 38.026 | 50.498 | 0.213 | -4.026 |
| lstm | 492 | 36.504 | 44.768 | 0.381 | 0.14 |

## wind_speed

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 492 | 0.531 | 0.667 | -0.396 | 0.0 |
| random_forest | 492 | 0.625 | 0.754 | -0.781 | -17.674 |
| sarimax | 492 | 0.506 | 0.636 | -0.269 | 4.668 |
| lstm | 492 | 0.538 | 0.657 | -0.352 | -1.288 |

## rain_probability

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| random_forest | 516 | 9.796 | 24.283 | 0.015 | 13.853 |
| naive_baseline | 516 | 7.946 | 28.188 | -0.327 | 0.0 |

## wind_direction

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| random_forest | 516 | 64.619 | 79.376 | -0.16 | -4.309 |
| naive_baseline | 516 | 61.95 | 77.848 | -0.115 | 0.0 |

## Top 3 SHAP features (Random Forest)

- temperature: temperature, temperature_rolling_3h, PM10
- humidity: humidity, hour, hour_cos
- precipitation: humidity, precipitation, temperature_rolling_3h
- uv_index: uv_index, hour_cos, humidity
- AQI: AQI, day_of_week, SO2
- wind_speed: temperature_rolling_3h, PM10, temperature

## Notes

- Positive MAE_vs_naive_% means the model is better than the naive baseline.
- SARIMAX forecasts the next 24 hours in blocks, so its forecast horizon is 1 to 24 hours. This is slightly easier than the exact 24 hours ahead of the other models.
- precipitation is mostly zero, so R2 can be misleading. Use MAE for it.
- rain_probability is in percent (the target is 0 or 100) and is compared with the baseline by RMSE (Brier score), because MAE favours hard 0 / 100 guesses. wind_direction errors are circular (shortest angle, degrees).