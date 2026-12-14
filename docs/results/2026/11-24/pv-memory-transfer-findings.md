# PV thermal memory on later blocks of the July record

With weather from the beginning of each five-minute interval, first-order
memory reduces the largest absolute error from **24.836 K to 13.509 K**
and increases mean absolute error from **2.518 K to 2.829 K**. Both
directions recur in each of the three evaluated blocks. The memory fit
has lower error on 966 of the 2,241 matched links. The fit is trained
only on links before each evaluation block.
[Forecast model](../../../../successors/pv-memory-transfer-v1/reference.md)

| Weather used | Predictor | Mean absolute error (K) | Maximum absolute error (K) | Lower error than steady on the same weather |
| --- | --- | ---: | ---: | ---: |
| Beginning of interval | Steady | 2.518 | 24.836 | — |
| Beginning of interval | Memory | 2.829 | 13.509 | 966 / 2,241 |
| End of interval | Steady | 2.743 | 15.871 | — |
| End of interval | Memory | 1.446 | 9.701 | 1,700 / 2,241 |
| Segment-start temperature | Persistence | 12.418 | 36.282 | — |

The ending-weather memory case improves both metrics in all three
blocks. It uses observations at the end of the forecast interval, so
that score characterizes retrospective alignment. The two alignments
are fitted separately on the same training links. Ending-weather
memory has lower error on 1,733 of the 2,241 paired links compared
with beginning-weather memory. The protocol minimizes maximum
one-step training error and scores the recursively carried midpoint
on later blocks by both mean and worst error.

| July evaluation days | Training links | Evaluation links | Beginning weather, steady MAE (K) | Beginning weather, memory MAE (K) | Ending weather, steady MAE (K) | Ending weather, memory MAE (K) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 8–14 | 832 | 779 | 2.195 | 2.259 | 2.396 | 1.254 |
| 15–21 | 1,611 | 416 | 2.819 | 3.862 | 3.237 | 1.940 |
| 22–31 | 2,027 | 1,046 | 2.639 | 2.842 | 2.806 | 1.393 |

The evaluation uses 65 contiguous segments, each initialized with one
observed starting temperature. All subsequent temperature states in
each segment are predicted. At the fitted memory coefficient, the
ordered and capped class of optimal training responses encloses the
observations at 1,751 of 2,241 links with beginning weather and 2,054
with ending weather. The remaining 490 and 187 respectively fall
outside the corresponding ranges. These are descriptive class checks
with a training-derived cap and a fixed fitted coefficient.
For each alignment, 35 of the test inputs have no ordered successor
in training, so their upper response uses the cap. The fitted memory
coefficients range from 0.659 to 0.703 for beginning weather and from
0.514 to 0.649 for ending weather, below the authored upper limit.

All 3,372 literal rows, 226 original refusals and 3,073 eligible
five-minute links are represented. The forecasts score the 2,241
links after the initial calibration period. The separate audit
refits no coefficient. It checks 18 exact supporting lines, 17,880
training strip constraints and 22,410 exact trajectory endpoints.
It reopens the original source and verifies the chronological cutoffs.
The study and audit replay exactly on Python 3.11 and 3.12.
[Complete study](../../../../successors/pv-memory-transfer-v1/results/study.json) ·
[Independent audit](../../../../successors/pv-memory-transfer-v1/results/audit.json) ·
[Owner verification](pv-memory-transfer-verification.json)

The first native verification command lacked the repository root
on the Python module path. The command was repeated with the root
included. [Initial run](pv-memory-transfer-native.json) ·
[Corrected verification](pv-memory-transfer-native-import-path.json)

This is a temporal evaluation inside one previously exposed
module-month. Physical sensor timing, independent sites, and the
effect on electrical yield remain open. The assumed weather
alignment and segment restarts are part of the experiment.
[PV thermal-filter context](https://www.osti.gov/pages/servlets/purl/1634788)
