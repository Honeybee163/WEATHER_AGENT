# Model Comparison Report

All models are compared on the same validation hours, 24 hours ahead. The test set is not used.

## Best model of each metric (lowest validation MAE)

| metric | model | rows | MAE | RMSE | R2 | MAE_vs_naive_% | beats_naive |
| --- | --- | --- | --- | --- | --- | --- | --- |
| temperature | sarimax | 418 | 0.661 | 0.86 | 0.957 | -5.399 | False |
| humidity | sarimax | 418 | 4.034 | 5.034 | 0.882 | 6.537 | True |
| precipitation | sarimax | 418 | 0.002 | 0.019 | -0.509 | 0.0 | True |
| uv_index | sarimax | 418 | 0.089 | 0.203 | 0.972 | -10.171 | False |
| AQI | lstm | 418 | 23.977 | 30.468 | 0.269 | 18.934 | True |
| wind_speed | lstm | 418 | 0.461 | 0.596 | -0.023 | 30.195 | True |
| rain_probability | random_forest | 442 | 5.47 | 8.784 | -0.713 | 7.669 | True |
| wind_direction | random_forest | 442 | 54.54 | 71.384 | 0.047 | 5.689 | True |

## temperature

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 418 | 0.627 | 0.828 | 0.96 | 0.0 |
| random_forest | 418 | 1.23 | 1.755 | 0.82 | -96.089 |
| sarimax | 418 | 0.661 | 0.86 | 0.957 | -5.399 |
| lstm | 418 | 1.349 | 1.783 | 0.814 | -115.172 |

## humidity

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 418 | 4.316 | 5.379 | 0.866 | 0.0 |
| random_forest | 418 | 4.035 | 5.049 | 0.882 | 6.498 |
| sarimax | 418 | 4.034 | 5.034 | 0.882 | 6.537 |
| lstm | 418 | 4.949 | 6.002 | 0.833 | -14.671 |

## precipitation

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 418 | 0.002 | 0.022 | -1.008 | 0.0 |
| random_forest | 418 | 0.059 | 0.094 | -36.062 | -2981.174 |
| sarimax | 418 | 0.002 | 0.019 | -0.509 | 0.0 |
| lstm | 418 | 0.028 | 0.057 | -12.707 | -1375.115 |

## uv_index

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 418 | 0.081 | 0.191 | 0.975 | 0.0 |
| random_forest | 418 | 0.116 | 0.274 | 0.948 | -42.856 |
| sarimax | 418 | 0.089 | 0.203 | 0.972 | -10.171 |
| lstm | 418 | 0.238 | 0.387 | 0.897 | -193.008 |

## AQI

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 418 | 29.577 | 35.417 | 0.012 | 0.0 |
| random_forest | 418 | 26.013 | 31.96 | 0.196 | 12.05 |
| sarimax | 418 | 30.155 | 35.35 | 0.016 | -1.957 |
| lstm | 418 | 23.977 | 30.468 | 0.269 | 18.934 |

## wind_speed

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 418 | 0.661 | 0.82 | -0.94 | 0.0 |
| random_forest | 418 | 0.477 | 0.613 | -0.083 | 27.732 |
| sarimax | 418 | 0.56 | 0.688 | -0.364 | 15.269 |
| lstm | 418 | 0.461 | 0.596 | -0.023 | 30.195 |

## rain_probability

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| random_forest | 442 | 5.47 | 8.784 | -0.713 | 7.669 |
| naive_baseline | 442 | 0.905 | 9.513 | -1.009 | 0.0 |

## wind_direction

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| random_forest | 442 | 54.54 | 71.384 | 0.047 | 5.689 |
| naive_baseline | 442 | 57.83 | 74.774 | -0.045 | 0.0 |

## Top 3 SHAP features (Random Forest)

- temperature: temperature, temperature_rolling_3h, wind_dir_cos
- humidity: humidity, hour, NO2
- precipitation: precipitation, wind_speed_rolling_3h, PM2.5
- uv_index: uv_index, hour_cos, wind_speed_change
- AQI: AQI, day, SO2
- wind_speed: temperature_rolling_3h, wind_speed, day

## Notes

- Positive MAE_vs_naive_% means the model is better than the naive baseline.
- SARIMAX forecasts the next 24 hours in blocks, so its forecast horizon is 1 to 24 hours. This is slightly easier than the exact 24 hours ahead of the other models.
- precipitation is mostly zero, so R2 can be misleading. Use MAE for it.
- rain_probability is in percent (the target is 0 or 100) and is compared with the baseline by RMSE (Brier score), because MAE favours hard 0 / 100 guesses. wind_direction errors are circular (shortest angle, degrees).