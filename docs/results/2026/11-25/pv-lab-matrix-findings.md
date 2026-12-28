# The laboratory matrix raises error in both primary power comparisons

On 2,163 matched five-minute links, both interpolations in the
laboratory matrix increase power MAE under the two registered
primary comparisons. With observed ending irradiance and backside
temperature, MAE rises from **5.230 W** with the fixed coefficient to
**5.487 W** with interpolated watts and **5.507 W** with interpolated
power per irradiance. With origin irradiance and the more accurate
thermal forecast, MAE rises from **6.672 W** to **6.731 W** and
**6.754 W**, respectively. Both results hold in each of four date blocks.
[Frozen method](../../../../successors/pv-lab-matrix-v1/protocol.json) ·
[IEA PVPS validation dataset](https://pvpmc.sandia.gov/datasets/iea-pvps-task-13-module-validation-dataset/)

| Irradiance | Temperature input | Fixed coefficient MAE (W) | Interpolated watts MAE (W) | Interpolated power per irradiance MAE (W) |
| --- | --- | ---: | ---: | ---: |
| Origin | Memory calibrated on origin weather | 6.919 | 6.885 | 6.897 |
| Origin | Memory calibrated on ending weather | 6.672 | 6.731 | 6.754 |
| Origin | Observed ending temperature | 6.386 | 6.353 | 6.363 |
| Ending | Memory calibrated on origin weather | 5.651 | 5.672 | 5.682 |
| Ending | Memory calibrated on ending weather | 5.821 | 6.079 | 6.101 |
| Ending | Observed ending temperature | 5.230 | 5.487 | 5.507 |

The two origin comparisons using the other temperature inputs
show small pooled improvements. Both matrix methods move
mean signed error upward in all six comparisons. With both
ending readings, mean bias rises from +1.167 W to +1.748 W for
interpolated watts and +1.787 W for interpolated power per irradiance.
The maximum absolute error exceeds 155 W for each of the three maps.
[Exact scores, per-link admissions and calendar blocks](../../../../successors/pv-lab-matrix-v1/results/study.json)

## Matched support

The matrix has 22 published measurements across four temperatures
and seven irradiances, with six blank cells. Each query interpolates
from adjacent measured corners. At a measured irradiance or
temperature, only nodes with positive weight are required.
Each link must support all six queries before it enters the common
cohort. This drops 989 of the 3,152 power links from the earlier study.
The 371 earlier exclusions remain recorded separately.
The fixed-coefficient model is rescored on this same narrower cohort.

The two challengers interpolate watts or watts divided by irradiance.
The latter multiplies the interpolated response by the queried
irradiance. Both models use the laboratory values directly with no
outdoor fitting. The result measures performance on the supported
points from one module and site. Cell temperature, measurement
timing, annual energy and transfer to another module remain open.
[IEA PVPS climatic-rating methods](https://iea-pvps.org/key-topics/climatic-rating-of-photovoltaic-modules/)

## Date correction and verification

The preceding power findings incorrectly named August 2015. The
original CSV dates and registered thermal protocol identify **August
2018**. Its calculations already used those 2018 source rows.
[Prior power findings](pv-power-attribution-findings.md) ·
[August 2018 thermal protocol](../../../../successors/pv-august-holdout-v1/protocol.json)

An independent parser checked all 28 matrix cells, including the
written blanks, and recomputed 38,934 exact residuals. Python 3.11 and
3.12 reproduce the study and audit bytes.
[Independent audit](../../../../successors/pv-lab-matrix-v1/results/audit.json) ·
[Verification](pv-lab-matrix-verification.json)
