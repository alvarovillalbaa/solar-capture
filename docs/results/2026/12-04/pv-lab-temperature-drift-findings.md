# August photovoltaic ranking under a common temperature offset

The nominal power-per-irradiance leader loses its unique instantaneous MAE
lead when the same **+0.19795 °C** is added to every retained August
back-of-module temperature. Direct watt interpolation leads beyond that
tie through +2 °C. With July point-power gains, the corresponding daily
energy comparison switches from fixed coefficient to direct watts at
**+0.66404 °C**. With July daily-energy gains, subtracting **0.13955 °C**
first takes the daily lead from power per irradiance to fixed coefficient.

## Comparisons on fixed support

| August estimand | July gain fit | Zero-offset leader | Stable MAE at zero | Full original roster MAE for that leader | First tie toward colder | First tie toward warmer |
|---|---|---|---:|---:|---|---|
| Pooled point-power MAE | Point power | Power per irradiance | 7.07795 W | 7.22489 W | None through −2 °C | +0.19795 °C with watts |
| Mean absolute daily energy error | Point power | Fixed coefficient | 7.18459 Wh | 7.66142 Wh | None through −2 °C | +0.66404 °C with watts |
| Mean absolute daily energy error | Daily energy | Power per irradiance | 8.23690 Wh | 8.67921 Wh | −0.13955 °C with fixed coefficient | None through +2 °C |

With daily-energy gains, direct watts lead at the cold end of the sweep.
The best map switches from watts to fixed coefficient at −1.64526 °C,
then to power per irradiance at −0.13955 °C as the offset increases.
The exact result stores all pairwise ties, including ties above the
minimum loss.

## Support and interpretation

The [source archive](https://pvpmc.sandia.gov/datasets/iea-pvps-task-13-module-validation-dataset/)
publishes paired outdoor DC power, in-plane irradiance, and back-of-module
temperature at five-minute spacing. The closed ±2 °C envelope retained
**2,790 of 2,857** nominally admitted points. It retained 2,506 of 2,519
points originally on rectangular support and 284 of 338 originally on
added triangle support. Daily energy used **2,646 of 2,722** original
matched five-minute intervals. Every August date retained data. The
zero-offset leader was the same on the stable and original rosters in all
three comparisons. Stable-roster MAEs and offsets apply to those retained
observations and intervals.

An exact sweep covers the entire closed domain. The predictors are affine
between temperature knots and relevant triangle edges. Absolute loss adds
breakpoints at signed residual zeros. For daily energy the sweep adds
signed trapezoids within each date before taking the absolute value. An
independent audit re-extracts the workbook and CSV data, tests both cell
diagonals, and rebuilds the loss curves from slope jumps. It verifies all
reported ties and the original and fixed-roster MAEs.

The offset is a deterministic stress on one archived module and test month.
July gains, August irradiance and August observed DC power are held fixed.
The thresholds are conditional on this offset envelope and its retained
support. Estimating actual instrument bias or transferred uncertainty would
require separate measurement evidence.

[Protocol](../../../../successors/pv-lab-temperature-drift-v1/protocol.json) ·
[Exact output](../../../../successors/pv-lab-temperature-drift-v1/results/study.json) ·
[Offline verification](pv-lab-temperature-drift-verification.json)
