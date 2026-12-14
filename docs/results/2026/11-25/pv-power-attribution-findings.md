# Temperature forecast gains barely transfer to DC point power

The August comparison holds the electrical curve fixed and scores all
methods against maximum DC power measured from outdoor I-V traces.
The better thermal forecast reduces temperature MAE by 1.326 °C.
At the irradiance observed at the start of each five-minute interval,
it reduces power MAE by 0.085 W on the same readings. When both methods
use the irradiance measured at the end, it increases power MAE by
0.164 W. The ending covariates are available for retrospective diagnosis.
[Frozen protocol](../../../../successors/pv-power-attribution-v1/protocol.json)

## Common cohort and fixed curve

The study admits 3,152 of the 3,523 August 2015 links already admitted
by the temperature study. The 371 exclusions carry overlapping
reasons. At least one endpoint lies outside the laboratory irradiance
range on 269 links, at least one power reading is missing on 128, and
one ending measured temperature falls outside the study's 15–75 °C
screen.

The same electrical model uses linear interpolation between seven
25 °C calibration points covering 100–1,100 W/m². It applies the
workbook's relative maximum-power coefficient of −0.405% per °C
uniformly over that span and uses module backside temperature as its
temperature argument. The laboratory curve was fixed before this
study extracted and scored the archived outdoor power field.
[Public module dataset](https://pvpmc.sandia.gov/datasets/iea-pvps-task-13-module-validation-dataset/)

## Pooled errors

| Temperature input | Temperature MAE (°C) | DC power MAE with origin irradiance (W) | DC power MAE with ending irradiance (W) |
|---|---:|---:|---:|
| Memory calibrated on origin weather | 3.082 | 8.923 | 7.656 |
| Memory calibrated on ending weather | 1.757 | 8.838 | 7.820 |
| Fixed 25 °C | | 25.358 | 24.906 |
| Measured ending backside temperature | | 8.782 | 7.444 |

The two frozen memory models use origin weather to forecast temperature
in August. Reusing the previous measured power yields 11.975 W MAE.
On 1,537 links the more accurate temperature model lowers individual
power error with origin irradiance, compared with 1,615 links for the
other model. It lowers MAE in two of four calendar blocks
with origin irradiance and one of four with ending irradiance.
[Full scores by block](../../../../successors/pv-power-attribution-v1/results/study.json)

## Signed substitution effects

| Temperature calibration | Mean absolute irradiance substitution (W) | Mean absolute temperature substitution (W) | Mean signed temperature substitution (W) |
|---|---:|---:|---:|
| Origin weather | 10.286 | 1.887 | −0.946 |
| Ending weather | 10.395 | 1.279 | +0.368 |

With both ending measurements supplied, the fixed electrical map has
a mean residual of +1.186 W and an MAE of 7.444 W. At ending irradiance,
the predominantly warm origin-weather forecast subtracts 0.946 W
on average from that signed residual. The ending-weather forecast adds
0.368 W. This cancellation helps explain the differing signed biases.
Components can reinforce or cancel one another within individual
intervals, depending on their signs.

An independent parser recomputed all 28,368 power residuals and
verified the exact signed sum for all 6,304 two-model interval
decompositions. Python 3.11 and 3.12 replayed the archived results
byte for byte. The evidence covers one module and site on the matched
five-minute DC observations. Cell temperature, cross-site transfer,
interval energy, inverter output, and annual yield remain open.
[Independent audit](../../../../successors/pv-power-attribution-v1/results/audit.json) ·
[Verification](pv-power-attribution-verification.json)
