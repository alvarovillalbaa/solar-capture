# Storage required to follow the calibrated PV maps

The fixed-coefficient map calibrated on July point power needs **21.57 Wh** of ideal DC storage in the most demanding August block if the opening stock can be chosen separately for each block. It needs **37.93 Wh** with the same opening stock before every block. The two DC port limits are **153.34 W charging** and **153.70 W discharging**. The common opening is 18.38 Wh and assumes it can be restored before each independent block. [Publisher and measurement method](https://pvpmc.sandia.gov/datasets/iea-pvps-task-13-module-validation-dataset/)

The 3,626 printed August rows supply 2,722 admitted five-minute spans. They form 122 uninterrupted blocks within 31 printed dates. These are the same spans as in the previous matched-energy study. Three DC maps each use two sets of full-calendar July gains. A shortfall against the reference draws from the store. A surplus charges it. The largest charge and discharge residuals give separate port ratings. [Matched daily energy](pv-lab-daily-energy-findings.md)

## Raw references with an ideal store

| July fit | Map | Maximum capacity across individual blocks (Wh) | Capacity with common reset stock (Wh) | Charge (W) | Discharge (W) |
| --- | --- | ---: | ---: | ---: | ---: |
| Point power | Fixed coefficient | **21.57** | **37.93** | 153.34 | 153.70 |
| Point power | Interpolated watts | 21.63 | 38.97 | 152.52 | 153.90 |
| Point power | Power per irradiance | 21.63 | 38.92 | 152.62 | 153.90 |
| Daily energy | Fixed coefficient | 26.74 | **39.14** | 153.96 | 152.71 |
| Daily energy | Interpolated watts | 26.68 | 40.37 | 153.25 | 152.75 |
| Daily energy | Power per irradiance | **26.55** | 40.28 | 153.32 | 152.79 |

The choice between per-block opening and a common preset changes the raw storage ranking under the daily-energy fit. Power per irradiance leads with per-block openings and fixed coefficient leads with the common preset. For the point-power fixed-coefficient map, the limiting block spans August 10 from 11:15 to 12:55 in the printed clock. Across its raw runs, evaluating stock only at the five-minute knots understates the required capacity in 102 of 122 blocks. The largest per-block underestimate is 2.23 Wh. All six raw references have nonzero terminal stock drift in every block.

## Equal reconstructed energy with losses

Adding a constant chosen from each completed block makes the reference deliver the same reconstructed DC energy as the observations. With zero losses this closes all 122 cycles for every map and calibration. With 95% efficiency in each direction the same references close **zero** cycles. For the point-power fixed-coefficient map, the largest per-block capacity changes from 20.27 to 21.34 Wh. The sum of the terminal stock changes across these independent runs is approximately −64.67 Wh. The archive retains charge, discharge, stock extrema and the exact per-block drift, with outward-rounded totals. The 95% values are sensitivity assumptions. The constant reference adjustment uses retrospective information. [Frozen result](../../../../successors/pv-lab-balancing-v1/results/study.json)

This compares module-level DC references reconstructed between I–V sweeps. Metered continuous power, real battery efficiency, viable resets, stock through gaps, causal forecasting and AC delivery remain unverified. Sandia lists September and October records, but this session could not retrieve the files. [Publisher catalog](https://pvpmc.sandia.gov/datasets/iea-pvps-task-13-module-validation-dataset/)

An independent implementation reopens the August archive and audits **2,196 block scenarios**, **16,619 interior turning points** and **186 daily residual reconciliations**. A network-denied Gitless export reproduces the captured bytes on Python 3.11 and audits on Python 3.12. A witness with a rehashed invalid time is rejected. [Protocol](../../../../successors/pv-lab-balancing-v1/README.md) · [Verification](pv-lab-balancing-verification.json)
