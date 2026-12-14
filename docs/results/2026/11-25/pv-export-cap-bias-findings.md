# AC export-cap bias from averaging Tallinn power readings

At a constant 2,100 W export cap, the ten-second reference delivers
1,667.058 kWh over the retained summer windows. Averaging before
applying the cap adds 9.650 kWh at one minute, 31.414 kWh at five
minutes, and 57.382 kWh at fifteen minutes. The fifteen-minute
estimate is 3.44% above the ten-second reference. The matched
cohort contains 8,729 quarter-hours and 785,610 ten-second means
from June through August 2023. Eleven quarter-hours on the
comparison grid lack complete support. [Tallinn inverter data](https://doi.org/10.48726/6hayh-x0h25)

| Hypothetical cap (W) | Ten-second capped export (kWh) | 1-minute bias (kWh) | 5-minute bias (kWh) | 15-minute bias (kWh) |
|---:|---:|---:|---:|---:|
| 420 | 514.798 | 0.458 | 2.213 | 5.635 |
| 1,050 | 1,070.989 | 2.629 | 10.902 | 22.194 |
| 2,100 | 1,667.058 | 9.650 | 31.414 | 57.382 |
| 3,150 | 2,041.867 | 9.502 | 27.961 | 44.375 |
| 4,200 | 2,247.656 | 0.639 | 1.493 | 1.959 |

Uncapped generation is 2,251.556 kWh on that same support at every
resolution. At 2,100 W, the successive changes from ten seconds
to one minute, five minutes and fifteen minutes add 9.650,
21.764 and 25.968 kWh of bias, respectively. July contributes
28.521 kWh of the 57.382 kWh fifteen-minute bias.

## Maximum over continuous cap values

| Averaging interval | Summer maximum bias (kWh) | Cap attaining the maximum (W) |
|---:|---:|---:|
| 1 minute | 10.866 | 2,606.667 |
| 5 minutes | 34.032 | 2,501.233 |
| 15 minutes | 59.963 | 2,383.700 |

Capping power at `C` evaluates the concave function
`min(P, C)`. A group that straddles the cap has a smaller
mean capped output than the cap applied to its mean. Groups
on one side of the cap have zero gap. The aggregate bias is
affine between exact native and group-mean power levels.
Sweeping all those knots finds the maximum over the full
continuous cap domain. The four resolutions share the same
intervals, so the concavity order also holds between the knots.

This is a counterfactual AC generation accounting calculation.
The retained observations are already ten-second means, the
cap is flat, and all available generation may be exported.
Household net flow, real inverter controls, storage and
faster transients remain outside the calculation.
[Data descriptor](https://doi.org/10.1038/s41597-025-04747-w)

An independent decoder rebuilds the quarter-hours from 91
required tags each. It checks every recorded clipping curve
using prefix-weighted histogram sums.
[Protocol](../../../../successors/pv-export-cap-bias-v1/protocol.json) ·
[Exact results](../../../../successors/pv-export-cap-bias-v1/results/study.json) ·
[Verification](pv-export-cap-bias-verification.json)
