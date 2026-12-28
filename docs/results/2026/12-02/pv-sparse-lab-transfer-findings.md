# Three measured corners expand the outdoor comparison

Local triangular interpolation adds **338 August measurements**
to the **2,519** already inside the measured rectangular support,
increasing coverage by **13.4%**. The July archive gains 254 over
2,179 rectangular points. Each added prediction uses three
actually measured laboratory vertices. Low-irradiance missing
cells at 200 W/m² and 50 °C, and at 400 W/m² and 75 °C, account
for 259 and 79 of the additional August points, respectively.
[Laboratory and outdoor archive](https://pvpmc.sandia.gov/datasets/iea-pvps-task-13-module-validation-dataset/) ·
[Method](../../../../successors/pv-sparse-lab-transfer-v1/README.md)

The comparison uses each row's measured plane-of-array
irradiance and back-of-module temperature to estimate that
row's I-V maximum power. The three curves share every scored
point. Each gain uses the 2,179 July rectangular points only.
The factors are 0.992237 for the fixed coefficient, 0.990011
for interpolated watts and 0.989634 for interpolated power
per irradiance. August powers do not enter any fit.

| August support | Gain | Points | Fixed coefficient MAE (W) | Interpolated watts MAE (W) | Power per irradiance MAE (W) |
|---|---|---:|---:|---:|---:|
| Rectangular | None | 2,519 | 6.5571 | 6.8175 | 6.8335 |
| Rectangular | July-only | 2,519 | 6.3650 | 6.3738 | 6.3664 |
| Added triangles | None | 338 | 13.9756 | 13.9760 | 14.0615 |
| Added triangles | July-only | 338 | 13.7046 | 13.5748 | 13.6229 |
| Combined | July-only | 2,857 | 7.2333 | 7.2257 | 7.2249 |

On the rectangular points, July calibration shrinks the
power-per-irradiance penalty from 0.2765 W to 0.0014 W.
On the triangular points, calibrated watt interpolation improves
on the calibrated fixed coefficient on 26 of 30 scored days.
The three calibrated means on the expanded August cohort differ
by at most 0.0085 W, rounded upward. The clearest change is the
larger set of measurements the matrix can score.
[Exact results and row dispositions](../../../../successors/pv-sparse-lab-transfer-v1/results/study.json)

The 3,626 August source rows include 98 with missing inputs,
259 outside the irradiance grid, and 412 outside the supported
local cells after admitting triangles. The row-wise admission
differs from the earlier study's matched five-minute links.
The publisher's list includes additional months, but the
direct source lookup failed DNS. These are retrospective
calibration tests for one instrumented module and site.
The larger domain and near-tied errors leave seasonal
transfer, sensor uncertainty and AC energy unverified.

The Python 3.11 replay reproduced the result bytes from a
read-only Gitless stage. The Python 3.12 audit recomputed
6,998 source dispositions, the three gain conditions and
31,740 residuals. The native replay also passed its 20 unit
tests, 254 scheduled outcomes, 18 integrated traces and
17 FND-01 envelopes.
[Verification](pv-sparse-lab-transfer-verification.json)

```sh
python3.12 -B scripts/verify_sparse_lab_transfer_export.py \
  --freeze-sha256 16555c3684b17ae13e712bb1a7d35d2464df4d95446aa24792ebd80bf5aafb46 \
  --study-sha256 bd6b928aba5b066a2038372df0b492336f9d5873bcb521ef1d5497dda36b1970 \
  --replay-python python3.11 --audit-python python3.12
```
