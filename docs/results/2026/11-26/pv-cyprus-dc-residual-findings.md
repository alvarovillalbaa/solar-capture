# Origin DC correction at 15 minutes

On 2,552 daylight forecasts from the Cyprus archive, carrying 75% of the
relative origin DC discrepancy lowers mean absolute error from 44.598 to
37.211 W with the registered irradiance forecast. Measured DC persistence
gives 55.572 W. Both monthly comparisons meet the registered criterion.
Holding origin irradiance flat instead raises MAE from 50.064 to 57.768 W
with the same correction.

## Selection and evaluation

At each origin, the model evaluates DC power `M0` at the measured
irradiance and module backside temperature. The series supplies measured
power `Y0`. The selected forecast is `M1 × (1 + 0.75 × (Y0/M0 − 1))`,
where `M1` uses the frozen June irradiance forecast and a one-step
forecast initialized at the measured origin module temperature. The matched
DC model uses `M1` directly. The electrical scale and temperature
coefficient are inherited.

Ten candidate combinations were evaluated on 419 links from 21–30 June
2015. The selected candidate reaches 56.125 W MAE in June. The best additive
candidate also uses a 75% weight and reaches 56.170 W. The selection card was
written before the new method scored July or August. The test links match
the earlier Cyprus studies, so the comparison adds a new model contrast
on an established cohort. Forecasts and observations use a 1 mW grid.
The timestamp labels are nominally 15 minutes apart and include no timezone.
[Protocol](../../../../successors/pv-cyprus-dc-residual-v1/protocol.json) ·
[June selection card](../../../../successors/pv-cyprus-dc-residual-v1/results/calibration.json) ·
[Publisher archive](https://zenodo.org/records/15779578)

| Period with forecast irradiance | Links | DC model MAE (W) | Selected correction MAE (W) | DC persistence MAE (W) | Days improved vs DC model |
| --- | ---: | ---: | ---: | ---: | ---: |
| July 2015 | 1,306 | 45.880 | 34.613 | 53.015 | 31/31 |
| August 2015 | 1,246 | 43.254 | 39.934 | 58.251 | 27/31 |
| Pooled | 2,552 | 44.598 | 37.211 | 55.572 | 58/62 |

The correction beats persistence on all 62 days and worsens the uncorrected
forecast on four August days. Pooled signed bias moves from +5.426 W to
−5.711 W. Maximum absolute error moves from 626.276 W to 624.239 W.
The zero clamp was inactive in all registered comparisons.

## Sensitivity to irradiance and temperature

Each row uses the same July–August links. Columns give pooled MAE in watts.
The last two rows use measurements available at the forecast target label
and are retrospective diagnostics.

| Endpoint inputs to the DC model | DC model | Selected 75% relative | Full additive | Full relative |
| --- | ---: | ---: | ---: | ---: |
| Forecast irradiance, forecast temperature | 44.598 | 37.211 | 37.939 | 38.377 |
| Origin irradiance, forecast temperature | 50.064 | 57.768 | 61.216 | 61.020 |
| Observed irradiance, forecast temperature | 19.640 | 11.538 | 12.880 | 14.145 |
| Observed irradiance and temperature | 20.557 | 6.251 | 5.132 | 6.426 |

Replacing flat origin irradiance with the registered forecast lowers MAE
by 5.47 W for the uncorrected model and 20.56 W with the selected correction.
With both endpoint channels observed, full additive transport gives the
lowest error of the tested arms. The difference shows how the apparent
value of a DC correction depends on the weather inputs used for prediction.
The origin discrepancy combines model and measurement effects. The archive
covers one site and one summer, with operational sensor availability and
cross-site transfer still to be measured. [Exact study](../../../../successors/pv-cyprus-dc-residual-v1/results/study.json) ·
[Verification](pv-cyprus-dc-residual-verification.json)
