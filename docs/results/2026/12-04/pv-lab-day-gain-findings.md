# Date-correlated gain can change the August photovoltaic rankings

On all matched August power readings, the lead of power per irradiance over direct watt interpolation disappears at **±0.03230% reference gain drift** when each date can have its own gain, or **±0.03780%** when all of August shares one gain error. With just one affected date, the nearest tie needs **+0.70801% on August 26**. The July fit stays fixed in each comparison. [Exact ties and perturbations](../../../../successors/pv-lab-day-gain-v1/results/study.json) · [Earlier ranking](../12-02/pv-lab-ranking-uncertainty-findings.md)

## First gain halfwidth that can remove the pooled lead

The drift is relative to July. Each affected date can use its own gain anywhere within the halfwidth. The last column uses one gain for all scored August dates. Thresholds are percentages, rounded to six decimal places.

| August metric and July gain fit | Nominal leader | One date | Up to three dates | Up to seven dates | Any dates | Common August gain |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Instantaneous power MAE, point-power fit | Power per irradiance | 0.708010 | 0.163260 | 0.072308 | 0.032305 | 0.037797 |
| Matched daily energy MAE, point-power fit | Fixed coefficient | Excluded through ±100% | 0.363487 | 0.256505 | 0.256505 | 0.277805 |
| Matched daily energy MAE, daily-energy fit | Power per irradiance | 0.510479 | 0.106000 | 0.106000 | 0.106000 | 0.106000 |

The fixed-coefficient leader on pooled daily energy with point-power calibration needs at least two altered dates anywhere in the tested gain range. The first tie with independent dates occurs at ±0.256505% and uses seven dates. After daily-energy calibration, a decrease of 0.510479% on August 16 is enough for watt interpolation to tie the pooled leader. The date-deletion study and the gain perturbation answer different questions about the same matched daily spans. [Original matched daily-energy comparisons](../12-03/pv-lab-daily-energy-findings.md)

The added triangle points give direct watt interpolation a more durable instantaneous lead. One affected date cannot erase it through ±100%. The first independent-date tie is at ±1.755141%, and the first common August tie is at ±1.853768%. The pooled instantaneous lead is lost at much smaller drift. Across the rectangular points alone, the fixed-coefficient lead can disappear at ±0.010333% with independent date gains. [All support comparisons](../../../../successors/pv-lab-day-gain-v1/results/study.json)

The result models relative calibration drift in the August reference response. A positive gain shared by both measured months would scale the refitted July gains, the predictions and the reported errors together, preserving these rankings. The gain perturbations are deterministic sensitivity cases. The archive does not measure their likelihood or a sensor's actual gain uncertainty. Physical calibration, input-sensor drift, unpaired intervals and transfer to other seasons remain open. [IEA PVPS Task 13 measurements](https://pvpmc.sandia.gov/datasets/iea-pvps-task-13-module-validation-dataset/)

The independent audit rebuilt both July calibrations and the matched point and energy observations. For each reported tie it checked an attaining gain sequence and verified a positive derivative as the halfwidth approached from below. This rules out a tie at a smaller halfwidth. [Method](../../../../successors/pv-lab-day-gain-v1/README.md) · [Verification](pv-lab-day-gain-verification.json)
