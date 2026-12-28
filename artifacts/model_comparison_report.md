# Model Comparison Report

All models are compared on the same validation hours, 24 hours ahead. The test set is not used.

## Best model of each metric (lowest validation MAE)

| metric | model | rows | MAE | RMSE | R2 | MAE_vs_naive_% | beats_naive |
| --- | --- | --- | --- | --- | --- | --- | --- |
| temperature | sarimax | 473 | 0.695 | 0.902 | 0.945 | -10.06 | False |
| humidity | sarimax | 473 | 4.237 | 5.659 | 0.876 | -5.804 | False |
| precipitation | sarimax | 473 | 0.01 | 0.075 | 0.106 | 0.975 | True |
| uv_index | sarimax | 473 | 0.075 | 0.183 | 0.967 | -20.417 | False |
| AQI | lstm | 473 | 35.085 | 43.733 | 0.444 | 10.836 | True |
| wind_speed | lstm | 473 | 0.497 | 0.613 | -0.323 | 11.449 | True |
| rain_probability | random_forest | 497 | 5.937 | 13.99 | 0.007 | 22.03 | True |
| wind_direction | random_forest | 497 | 64.977 | 81.011 | -0.032 | -4.173 | False |

## temperature

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 473 | 0.632 | 0.87 | 0.948 | 0.0 |
| random_forest | 473 | 2.22 | 2.83 | 0.454 | -251.31 |
| sarimax | 473 | 0.695 | 0.902 | 0.945 | -10.06 |
| lstm | 473 | 3.086 | 3.473 | 0.178 | -388.383 |

## humidity

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 473 | 4.004 | 5.433 | 0.885 | 0.0 |
| random_forest | 473 | 5.182 | 6.906 | 0.815 | -29.417 |
| sarimax | 473 | 4.237 | 5.659 | 0.876 | -5.804 |
| lstm | 473 | 8.925 | 11.583 | 0.479 | -122.883 |

## precipitation

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 473 | 0.01 | 0.073 | 0.131 | 0.0 |
| random_forest | 473 | 0.057 | 0.128 | -1.655 | -473.405 |
| sarimax | 473 | 0.01 | 0.075 | 0.106 | 0.975 |
| lstm | 473 | 0.01 | 0.079 | -0.016 | -4.3 |

## uv_index

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 473 | 0.062 | 0.169 | 0.972 | 0.0 |
| random_forest | 473 | 0.135 | 0.396 | 0.847 | -118.009 |
| sarimax | 473 | 0.075 | 0.183 | 0.967 | -20.417 |
| lstm | 473 | 0.18 | 0.359 | 0.874 | -190.496 |

## AQI

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 473 | 39.349 | 49.473 | 0.288 | 0.0 |
| random_forest | 473 | 46.144 | 56.796 | 0.062 | -17.27 |
| sarimax | 473 | 41.806 | 52.657 | 0.194 | -6.245 |
| lstm | 473 | 35.085 | 43.733 | 0.444 | 10.836 |

## wind_speed

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 473 | 0.561 | 0.692 | -0.685 | 0.0 |
| random_forest | 473 | 0.638 | 0.768 | -1.073 | -13.684 |
| sarimax | 473 | 0.503 | 0.618 | -0.343 | 10.419 |
| lstm | 473 | 0.497 | 0.613 | -0.323 | 11.449 |

## rain_probability

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| random_forest | 497 | 5.937 | 13.99 | 0.007 | 22.03 |
| naive_baseline | 497 | 3.219 | 17.942 | -0.633 | 0.0 |

## wind_direction

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| random_forest | 497 | 64.977 | 81.011 | -0.032 | -4.173 |
| naive_baseline | 497 | 62.374 | 79.669 | 0.002 | 0.0 |

## Top 3 SHAP features (Random Forest)

- temperature: temperature, temperature_rolling_3h, day_of_week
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