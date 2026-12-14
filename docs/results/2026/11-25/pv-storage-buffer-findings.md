# Five-minute PV samples and modeled energy buffers

The largest buffer for the fixed-coefficient schedule is **12.32 Wh**
with sample-linear generation, **433.89 Wh** at the lower assumed
ramp bound, and **876.82 Wh** at twice that ramp. These are per-module
DC capacities for an ideal lossless energy buffer at sampled knots.
The calculation covers 2,163 supported five-minute intervals in
144 continuous runs from August 2018. [IEA PVPS Task 13 dataset](https://pvpmc.sandia.gov/datasets/iea-pvps-task-13-module-validation-dataset/).
The 1× scenario uses each run's largest observed secant rate, with
a floor of 1 W/min.

| Forecast | Point-power MAE (W) | Mean sample-linear buffer (Wh) | Largest sample-linear buffer (Wh) | Largest buffer at 1× ramp (Wh) | Largest buffer at 2× ramp (Wh) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Fixed coefficient | 6.672 | 2.621 | 12.321 | 433.887 | 876.816 |
| Interpolated watts | 6.731 | 2.708 | 12.387 | 433.933 | 876.816 |
| Interpolated power per irradiance | 6.754 | 2.724 | 12.390 | 433.936 | 876.816 |
| Last observed power | 8.943 | 2.936 | 8.156 | 438.490 | 878.521 |

The peak ramp-scenario buffer occurs on August 3, in a run from 07:20
to 12:45 on the archive clock. The fixed-coefficient schedule needs
7.260 Wh on that same run under sample-linear generation. At the wider
ramp bound, feasible total generation spans 876.816 Wh. The low and
high generation paths use the same sampled powers and are both served
from the selected initial stock. Their final stock difference gives a schedule-independent
lower bound, attained there by all three laboratory-based schedules.

With sample-linear generation, persistence has the largest point-power MAE
and the smallest worst-run buffer. Its interval energy errors telescope
to the difference between the first and last measured powers multiplied by
1/24 hour. Its buffer likewise equals the range of sampled power in the run
multiplied by 1/24 hour. The audit checked this identity in all 144 runs.
In the 52 runs lasting at least one hour, the mean sample-linear buffer
for persistence is 4.229 Wh against 4.603 Wh for the fixed coefficient.
[Exact run ledger and paired comparisons](../../../../successors/pv-storage-buffer-v1/results/study.json).

The audit independently reproduces 8,652 forecast values, integrates
8,652 ramp envelopes, and verifies 1,728 binding buffer calculations.
The earlier matrix support exclusions remain in the bound source ledger.
Both energy references start from maximum-power points extracted from
I-V sweeps. The ramp limits are retrospective sensitivity assumptions.
Measured interval energy, sub-interval power, battery losses, inverter
yield and performance beyond this module remain unverified.
[Method and replay](../../../../successors/pv-storage-buffer-v1/README.md) ·
[Verification](pv-storage-buffer-verification.json).
