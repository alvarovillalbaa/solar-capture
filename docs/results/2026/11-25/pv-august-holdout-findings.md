# The July calibration improvement carried into August

The ending-weather calibration lowered mean absolute error by **1.586 K**
and maximum absolute error by **5.355 K** on 3,523 measured August links.
Both errors fell in each of the four fixed calendar blocks. The
ending-calibrated memory model was closer on 2,514 links and farther
away on 1,009. Every August forecast used beginning weather.

[Frozen protocol](../../../../successors/pv-august-holdout-v1/protocol.json) ·
[Official measurements](https://pvpmc.sandia.gov/datasets/iea-pvps-task-13-module-validation-dataset/)

## Matched models

| July calibration weather | Model | August MAE (K) | August maximum error (K) |
| --- | --- | ---: | ---: |
| Beginning | Steady | 4.579 | 17.616 |
| Beginning | Memory | 3.476 | 18.654 |
| Ending | Steady | 3.104 | 18.130 |
| Ending | Memory | **1.890** | **13.299** |
| Segment start | Persistence | 18.877 | 39.330 |

Ending-weather calibration also lowers steady-model MAE, while its
maximum error rises by 0.514 K. Thermal memory lowers MAE under either
calibration and lowers maximum error under ending-weather calibration.
The memory coefficients fitted to 3,073 July links were 0.732 with
beginning weather and 0.570 with ending weather. These are fitted
discrete model parameters under the source conventions.

| August dates | Links | Beginning-calibrated MAE (K) | Ending-calibrated MAE (K) | Beginning-calibrated max (K) | Ending-calibrated max (K) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1–7 | 823 | 3.028 | 1.808 | 14.900 | 9.213 |
| 8–14 | 793 | 4.254 | 2.139 | 18.654 | 12.927 |
| 15–21 | 802 | 2.801 | 1.656 | 18.045 | 13.299 |
| 22–31 | 1,105 | 3.742 | 1.942 | 15.095 | 9.611 |

## Measurement and verification

The July fits precede all August prediction and scoring. The August
archive retains all 3,626 literal rows and records 71 thermal-input
refusals. Recursion starts from 32 observed temperatures and crosses
calendar-block boundaries where the original five-minute sequence
continues. Complete-case eligibility uses both endpoints. Only beginning
weather and the temperature that starts each segment enter the forecast.
The independent audit reconstructs 12,292 July training constraints and
70,460 directed ticks over 17,615 scored forecasts.

This is a same-module, same-site temporal holdout selected after the July
analysis. Sensor time and averaging conventions, transfer to independent
sites, and electrical-yield implications remain open. Temperature errors
refer to the measured back of the module under the previously stated
unit conventions.

[Source conventions](../../../../successors/measured-module-intake-v1/reference.md) ·
[Acquisition](../../../../successors/pv-august-holdout-v1/acquisition.json) ·
[Exact study](../../../../successors/pv-august-holdout-v1/results/study.json) ·
[Independent audit](../../../../successors/pv-august-holdout-v1/results/audit.json) ·
[Verification](pv-august-holdout-verification.json)
