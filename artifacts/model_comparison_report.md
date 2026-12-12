# Model Comparison Report

All models are compared on the same validation hours, 24 hours ahead. The test set is not used.

## Best model of each metric (lowest validation MAE)

| metric | model | rows | MAE | RMSE | R2 | MAE_vs_naive_% | beats_naive |
| --- | --- | --- | --- | --- | --- | --- | --- |
| temperature | sarimax | 417 | 0.659 | 0.859 | 0.957 | -5.275 | False |
| humidity | sarimax | 417 | 4.054 | 5.049 | 0.882 | 6.489 | True |
| precipitation | sarimax | 417 | 0.002 | 0.019 | -0.509 | 0.0 | False |
| uv_index | sarimax | 417 | 0.087 | 0.201 | 0.972 | -10.381 | False |
| AQI | lstm | 417 | 23.608 | 30.012 | 0.292 | 18.473 | True |
| wind_speed | lstm | 417 | 0.467 | 0.603 | -0.05 | 29.568 | True |
| rain_probability | random_forest | 441 | 5.599 | 8.866 | -0.741 | 6.911 | True |
| wind_direction | random_forest | 441 | 54.606 | 71.502 | 0.04 | 5.548 | True |

## temperature

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 417 | 0.626 | 0.828 | 0.96 | 0.0 |
| random_forest | 417 | 1.236 | 1.766 | 0.818 | -97.33 |
| sarimax | 417 | 0.659 | 0.859 | 0.957 | -5.275 |
| lstm | 417 | 1.372 | 1.819 | 0.807 | -118.97 |

## humidity

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 417 | 4.336 | 5.396 | 0.865 | 0.0 |
| random_forest | 417 | 4.056 | 5.074 | 0.881 | 6.443 |
| sarimax | 417 | 4.054 | 5.049 | 0.882 | 6.489 |
| lstm | 417 | 4.995 | 6.068 | 0.829 | -15.207 |

## precipitation

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 417 | 0.002 | 0.022 | -1.008 | 0.0 |
| random_forest | 417 | 0.061 | 0.097 | -38.6 | -3056.901 |
| sarimax | 417 | 0.002 | 0.019 | -0.509 | 0.0 |
| lstm | 417 | 0.027 | 0.056 | -11.956 | -1284.502 |

## uv_index

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 417 | 0.079 | 0.189 | 0.975 | 0.0 |
| random_forest | 417 | 0.115 | 0.276 | 0.946 | -45.845 |
| sarimax | 417 | 0.087 | 0.201 | 0.972 | -10.381 |
| lstm | 417 | 0.228 | 0.363 | 0.908 | -189.3 |

## AQI

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 417 | 28.957 | 34.444 | 0.067 | 0.0 |
| random_forest | 417 | 26.042 | 32.16 | 0.186 | 10.065 |
| sarimax | 417 | 29.571 | 34.516 | 0.063 | -2.121 |
| lstm | 417 | 23.608 | 30.012 | 0.292 | 18.473 |

## wind_speed

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| naive_baseline | 417 | 0.663 | 0.822 | -0.954 | 0.0 |
| random_forest | 417 | 0.478 | 0.614 | -0.091 | 27.867 |
| sarimax | 417 | 0.562 | 0.689 | -0.373 | 15.325 |
| lstm | 417 | 0.467 | 0.603 | -0.05 | 29.568 |

## rain_probability

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| random_forest | 441 | 5.599 | 8.866 | -0.741 | 6.911 |
| naive_baseline | 441 | 0.907 | 9.524 | -1.009 | 0.0 |

## wind_direction

| model | rows | MAE | RMSE | R2 | MAE_vs_naive_% |
| --- | --- | --- | --- | --- | --- |
| random_forest | 441 | 54.606 | 71.502 | 0.04 | 5.548 |
| naive_baseline | 441 | 57.814 | 74.792 | -0.051 | 0.0 |

## Top 3 SHAP features (Random Forest)

- temperature: temperature, temperature_rolling_3h, wind_dir_cos
- humidity: humidity, hour, NO2
- precipitation: precipitation, day, PM2.5
- uv_index: uv_index, hour_cos, humidity
- AQI: AQI, day, SO2
- wind_speed: temperature_rolling_3h, wind_speed, day

## Notes

- Positive MAE_vs_naive_% means the model is better than the naive baseline.
- SARIMAX forecasts the next 24 hours in blocks, so its forecast horizon is 1 to 24 hours. This is slightly easier than the exact 24 hours ahead of the other models.
- precipitation is mostly zero, so R2 can be misleading. Use MAE for it.
- rain_probability is in percent (the target is 0 or 100) and is compared with the baseline by RMSE (Brier score), because MAE favours hard 0 / 100 guesses. wind_direction errors are circular (shortest angle, degrees).