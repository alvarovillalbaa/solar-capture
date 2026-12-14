# Beginning-weather PV forecast blends

The earlier July analysis evaluated 2,241 five-minute links in
three later blocks of one module-month. With weather from the
beginning of each interval, thermal memory lowered maximum error
from 24.836 K to 13.509 K and increased mean absolute error
from 2.518 K to 2.829 K. This successor combines the two existing
temperature trajectories while retaining their forecast origins
and observed segment-start temperatures.
[Earlier chronological results](../11-24/pv-memory-transfer-findings.md)

Each blend weight remains constant within a block. The two
training policies select that weight from the earlier prefix.
One minimizes maximum error while retaining the steady
forecast's mean error as a cap. The other minimizes mean error
while retaining the steady forecast's maximum error as a cap.
Both policies start from independently reconstructed, recursive
training trajectories and carry the resulting weight into the
next block.

The separate retrospective curves use all ending temperatures
to quantify the best error tradeoffs available to these fixed
forecasts. They cover every real weight between zero and one.
The pooled analysis considers both a single common weight and
independent weights for the three blocks. Every reported value
is exact for the operational rational forecast values emitted
from the earlier directed tick ranges.
[Model and proof](../../../../successors/pv-blend-frontier-v1/README.md)

## The weights chosen from earlier observations

| Forecast on 2,241 later links | Mean absolute error (K) | Maximum absolute error (K) |
| --- | ---: | ---: |
| Steady | 2.518 | 24.836 |
| Memory | 2.829 | 13.509 |
| Blend minimizing earlier maximum with a steady mean cap | 2.464 | 17.464 |
| Blend minimizing earlier mean with a steady maximum cap | 2.443 | 21.084 |

The first blend assigns weights of 0.390, 0.444 and 0.444 to
the memory forecast in the three consecutive blocks. Compared
with steady, both errors improve in July 8–14 and 22–31. In
July 15–21, maximum error falls from 15.604 K to 13.400 K and
MAE rises from 2.819 K to 3.183 K. Convexity and the positive
right derivative of MAE at weight zero (0.547 K per unit of
weight) imply that every positive memory weight increases MAE
in that block.

## Bounds from the retrospective frontiers

At the steady pooled MAE of 2.518 K or lower, the minimum
achievable maximum is **14.857 K** with one shared weight
and **13.375 K** with separate block weights. The latter
also attains 2.474 K MAE. These values quantify the room
remaining inside this forecast family after later observations
are known.

The independent audit reads the original source rows, verifies
the chronological cutoffs, reconstructs 13,422 forecast values
and checks 707 frontier endpoints and 699 strict interior
contacts. The intake counts retain all 3,372 literal records
and report the 226 refusals separately from the scored links.
The full study and audit replay byte for byte in Python 3.11
and 3.12.

The study reuses an exposed module-month. Independent-site
validation, physical clock alignment and electrical-energy
transfer remain open.
[Published PV transient modeling context](https://doi.org/10.1109/JPHOTOV.2020.2992351)

[Exact study](../../../../successors/pv-blend-frontier-v1/results/study.json) ·
[Independent audit](../../../../successors/pv-blend-frontier-v1/results/audit.json) ·
[Verification](pv-blend-frontier-verification.json)
