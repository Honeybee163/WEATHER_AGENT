# Model Comparison Report

All models are compared on the same validation hours, 24 hours ahead. The test set is not used.

## Best model of each metric (lowest validation MAE)

| metric | model | rows | MAE | RMSE | R2 | MAE_vs_naive_% | beats_naive |
| --- | --- | --- | --- | --- | --- | --- | --- |
| temperature | sarimax | 418 | 0.661 | 0.86 | 0.957 | -5.318 | False |
| humidity | random_forest | 418 | 4.002 | 5.024 | 0.883 | 7.013 | True |
| precipitation | sarimax | 418 | 0.002 | 0.019 | -0.509 | 0.0 | True |
| uv_index | sarimax | 418 | 0.091 | 0.204 | 0.972 | -9.95 | False |
| AQI | lstm | 418 | 24.431 | 30.926 | 0.248 | 18.719 | True |
| wind_speed | lstm | 418 | 0.453 | 0.588 | 0.002 | 31.451 | True |
| rain_probability | random_forest | 442 | 5.373 | 8.751 | -0.7 | 8.01 | True |
| wind_direction | random_forest | 442 | 54.038 | 70.801 | 0.064 | 6.539 | True |

## temperature

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 418 | 0.628 | 0.829 | 0.96 | 0.0 |
| random_forest | 418 | 1.229 | 1.757 | 0.82 | -95.788 |
| sarimax | 418 | 0.661 | 0.86 | 0.957 | -5.318 |
| lstm | 418 | 1.373 | 1.805 | 0.81 | -118.854 |

## humidity

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 418 | 4.304 | 5.371 | 0.867 | 0.0 |
| random_forest | 418 | 4.002 | 5.024 | 0.883 | 7.013 |
| sarimax | 418 | 4.012 | 5.021 | 0.884 | 6.791 |
| lstm | 418 | 4.959 | 6.021 | 0.833 | -15.217 |

## precipitation

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 418 | 0.002 | 0.022 | -1.008 | 0.0 |
| random_forest | 418 | 0.061 | 0.096 | -37.667 | -3064.324 |
| sarimax | 418 | 0.002 | 0.019 | -0.509 | 0.0 |
| lstm | 418 | 0.028 | 0.057 | -12.679 | -1367.479 |

## uv_index

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 418 | 0.082 | 0.192 | 0.975 | 0.0 |
| random_forest | 418 | 0.118 | 0.277 | 0.948 | -42.993 |
| sarimax | 418 | 0.091 | 0.204 | 0.972 | -9.95 |
| lstm | 418 | 0.239 | 0.396 | 0.894 | -190.208 |

## AQI

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 418 | 30.057 | 36.153 | -0.027 | 0.0 |
| random_forest | 418 | 26.195 | 32.052 | 0.192 | 12.852 |
| sarimax | 418 | 30.621 | 36.0 | -0.019 | -1.875 |
| lstm | 418 | 24.431 | 30.926 | 0.248 | 18.719 |

## wind_speed

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 418 | 0.66 | 0.82 | -0.944 | 0.0 |
| random_forest | 418 | 0.475 | 0.61 | -0.076 | 28.095 |
| sarimax | 418 | 0.558 | 0.687 | -0.365 | 15.459 |
| lstm | 418 | 0.453 | 0.588 | 0.002 | 31.451 |

## rain_probability

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| random_forest | 442 | 5.373 | 8.751 | -0.7 | 8.01 |
| naive_baseline | 442 | 0.905 | 9.513 | -1.009 | 0.0 |

## wind_direction

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| random_forest | 442 | 54.038 | 70.801 | 0.064 | 6.539 |
| naive_baseline | 442 | 57.819 | 74.768 | -0.044 | 0.0 |

## Top 3 SHAP features (Random Forest)

- temperature: temperature, temperature_rolling_3h, wind_dir_cos
- humidity: humidity, hour, hour_cos
- precipitation: precipitation, wind_speed_rolling_3h, PM2.5
- uv_index: uv_index, hour_cos, humidity
- AQI: AQI, day, SO2
- wind_speed: temperature_rolling_3h, wind_speed, day

## Notes

- Positive MAE_vs_naive_% means the model is better than the naive baseline.
- SARIMAX forecasts the next 24 hours in blocks, so its forecast horizon is 1 to 24 hours. This is slightly easier than the exact 24 hours ahead of the other models.
- precipitation is mostly zero, so R2 can be misleading. Use MAE for it.
- rain_probability is in percent (the target is 0 or 100) and is compared with the baseline by RMSE (Brier score), because MAE favours hard 0 / 100 guesses. wind_direction errors are circular (shortest angle, degrees).