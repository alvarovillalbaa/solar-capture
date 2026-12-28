# Swiss thermal fit ranking transfers for recursively carried forecasts

The ending-weather-calibrated memory fit retained its advantage over
the beginning-weather-calibrated memory fit on 2,552 Cyprus links in
July and August with origin irradiance of at least 200 W/m². Recursive
MAE fell from **3.770 to 3.258 K** and maximum error fell from
**15.053 to 13.684 K**. The ending-calibrated fit had lower absolute
error on 1,542 links. Both forecasts used the preceding weather label
for prediction and frozen Swiss July coefficients.
[Protocol](../../../../successors/pv-cyprus-transfer-v1/protocol.json) ·
[Cyprus dataset](https://zenodo.org/records/15779578) ·
[Swiss dataset](https://pvpmc.sandia.gov/datasets/iea-pvps-task-13-module-validation-dataset/)

| Predictor | Recursive MAE (K) | Recursive max error (K) | One-step MAE from observed origin temperature (K) |
|---|---:|---:|---:|
| Beginning-calibrated memory, composed to 15 min | 3.770 | 15.053 | 2.611 |
| Ending-calibrated memory, composed to 15 min | 3.258 | 13.684 | 2.787 |
| Ending-calibrated memory, original five-minute coefficients | 3.007 | 12.749 | 1.631 |
| Ending-calibrated steady | 2.810 | 11.749 | 2.810 |
| Faiman, fixed published coefficients | 2.962 | 14.163 | 2.962 |
| Persistence | 25.269 | 39.880 | 1.636 |

The ordering of the two composed memory fits reverses on these daylight
links when both receive a new measured module temperature at each origin.
The ending-calibrated steady fit gives the lowest recursive MAE in the
primary population, and the unscaled ending-memory comparison also
improves on the composed version there. Over all 34,770 links, the
composed ending-memory fit lowers recursive MAE relative to beginning
memory in each month and from 6.385 to 3.651 K pooled. The fixed Faiman
control achieves 1.840 K in that pooled recursive comparison.
[Exact scores](../../../../successors/pv-cyprus-transfer-v1/results/study.json) ·
[Faiman coefficients](https://pvpmc.sandia.gov/modeling-guide/2-dc-module-iv/module-temperature/faiman-module-temperature-model/)

The complete archive has 35,136 eligible rows and 365 adjacent pairs
excluded at printed day boundaries. The study checked 347,700 model
predictions by running three original updates for each composed model and
one for the unscaled diagnostic. Ten query points per calibrated
arm used the inherited rise cap where the ordered training extension had
no upper successor. Reproduction used the publisher-matched CC BY 4.0 file
and preserved its original bytes.
[Acquisition](../../../../successors/pv-cyprus-transfer-v1/acquisition.json) ·
[Verification](pv-cyprus-transfer-verification.json)

The archive leaves sensor placement, units and interval timestamp semantics
incompletely documented. The comparison conditions on interpreting the
four channel labels as plane-of-array irradiance, wind speed, and ambient
and module temperatures in the registered units. Changes in assembly,
mounting, weather and sampling all remain possible explanations for the
model differences. Electrical yield and plant operation remain unverified.
