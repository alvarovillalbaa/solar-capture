# PV weather alignment with the fitted response held fixed

The earlier comparison changed weather alignment both when fitting
and when evaluating each model. The crossed comparison uses both
weather inputs on every fitted response, holding its training data,
memory coefficient, ordered extension and starting temperatures fixed.
It retains 2,241 matched five-minute links in 65 evaluation segments.
[Method and proof](../../../../successors/pv-forcing-timing-v1/README.md) ·
[Measured module dataset](https://pvpmc.sandia.gov/datasets/iea-pvps-task-13-module-validation-dataset/)

## Models with thermal memory

| Weather used in historical calibration | Weather used in evaluation | MAE (K) | Maximum error (K) |
| --- | --- | ---: | ---: |
| Beginning | Beginning | 2.829 | 13.509 |
| Beginning | Ending | 2.644 | 13.899 |
| Ending | Beginning | 1.660 | 9.777 |
| Ending | Ending | 1.446 | 9.701 |

Using the ending-calibrated model with beginning weather improves both
metrics in every evaluation block. Its pooled MAE falls by **1.169 K**
and its maximum error falls by **3.732 K**, relative to the original
beginning/beginning forecast. The calibration uses only completed past
links. Evaluation still uses the weather at each prediction origin.
On the same 2,241 links it also improves both pooled metrics over each
of the two earlier beginning-weather blends. [Previous blend results](pv-blend-frontier-findings.md)

The symmetric decomposition of the 1.383 K matched-diagonal MAE gain
assigns **1.183 K** to calibration and **0.199 K** to switching the
evaluation weather. This is a descriptive contrast for this model and
record. Switching the evaluation weather with the beginning calibration
reduces MAE by 0.185 K and increases worst error by 0.390 K.

## Effective mixtures and steady controls

A single pooled weight on ending weather reaches a 1.394 K minimum MAE
at weight 0.683 with the ending-calibrated memory model. The minimum
maximum error is 8.060 K at weight 0.383. These optima use the later
weather and observations. The weights interpolate the effective model
inputs after the calibrated response is evaluated.

For steady responses, replacing beginning weather with ending weather
increases pooled MAE at both fixed calibrations. It reduces pooled
maximum error at both. These controls show that the direction of a
timing contrast can depend on both the response and the error metric.

## Verification and scope

The independent audit rebuilds all 24 trajectories, 17,928 prediction
points and 71,712 directed ticks. It checks 35,856 unrounded trajectory
endpoints and certifies the earliest minimizing weights for all 32
continuous optima. All matched original trajectories reproduce exactly.
The intake retains all 3,372 source rows and 226 refusals.

The result covers one exposed module-month and the original observed
segment starts. Physical clock alignment, transfer to new sites and
electrical-yield implications remain open.
[Exact study](../../../../successors/pv-forcing-timing-v1/results/study.json) ·
[Independent audit](../../../../successors/pv-forcing-timing-v1/results/audit.json) ·
[Verification](pv-forcing-timing-verification.json)
