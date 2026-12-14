# Irradiance dominates DC forecast error in the Cyprus record

On 2,552 matched daylight links, the better recursive thermal fit
reduced DC MAE from **52.48 to 50.42 W** with origin irradiance and
from **21.45 to 20.15 W** with observed ending irradiance. The power
map used the same June-calibrated 1,235.64 W scale for both forecasts
and a temperature coefficient of −0.0037 K⁻¹. The thermal models were
unchanged from the Swiss calibration and the Cyprus transfer study.
[Protocol](../../../../successors/pv-cyprus-dc-v1/protocol.json) ·
[Thermal transfer](pv-cyprus-transfer-findings.md)

| Temperature input or baseline | DC MAE with origin irradiance (W) | DC MAE with observed ending irradiance (W) |
|---|---:|---:|
| Beginning-calibrated memory, composed to 15 min | 52.48 | 21.45 |
| Ending-calibrated memory, composed to 15 min | 50.42 | 20.15 |
| Ending-calibrated memory, original coefficients | 47.26 | 21.22 |
| Ending-calibrated steady | 51.08 | 20.10 |
| Fixed Faiman coefficients | 49.46 | 19.89 |
| Observed origin temperature | 48.04 | 22.64 |
| Observed ending temperature | 51.00 | 20.56 |
| Measured origin DC persistence | 55.57 | — |

For the composed ending-calibrated fit, substituting the observed
ending irradiance reduced power MAE by 30.27 W. Substituting the
ending temperature then increased it by 0.41 W. In the signed error
decomposition, the irradiance substitution has a mean absolute
magnitude of 58.54 W, the temperature substitution 11.47 W and the
remaining map discrepancy 20.56 W. Those magnitudes reflect each
step of the substitution, while their signed values sum to the
origin prediction error at every link.
[Exact error and sensitivity ledger](../../../../successors/pv-cyprus-dc-v1/results/study.json)

At the stronger authored coefficient of −0.006 K⁻¹, the ranking of the
two composed memory arms reverses when both use the observed ending
irradiance. Its MAE changes from 35.51 to 35.70 W under ending
calibration. Origin-irradiance MAE still favors ending calibration at
all three nonzero coefficients. The separately calibrated
temperature-free control gives 62.22 W with origin irradiance and
31.38 W with observed ending irradiance.
[Reference coefficient](https://samrepo.nlr.gov/help/pvwatts_system_design.html) ·
[Point-power model](https://pvpmc.sandia.gov/modeling-guide/2-dc-module-iv/point-value-models/pvwatts/)

All 2,552 scored ending readings satisfy the diagnostic tolerance
of the greater of 5 W or 5% between recorded DC power and voltage
times current. Their mean absolute discrepancy is 0.439 W.
The electrical map uses 1,228 June rows, and a separate Decimal
calculation reconciles the scale fits and 66,352 control residuals.
The 2,552 July and August links reproduce the frozen thermal
forecast scores exactly.
[Verification](pv-cyprus-dc-verification.json) ·
[Original archive](https://zenodo.org/records/15779578)

The result applies to recorded DC point labels and the stated
temperature map. The ending-field substitutions use retrospective
observations. The archive leaves the precise timestamp convention,
cell versus sensor temperature, inverter behavior and interval energy
unverified.
