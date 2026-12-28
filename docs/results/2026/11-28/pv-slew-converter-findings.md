# PV export ramp smoothing with a lossless buffer

At a 2.1 kW export cap and a symmetric 420 W/min ramp limit,
**1,015 W** is the exact minimum shared bidirectional converter
rating across the 100 admitted ten-second runs. At that rating,
the required common usable capacity lies between **106.74 and
113.79 Wh**, with bounds rounded outward. Each run returns its stock
to one common initial reserve. The model exports the full **1,667.058
kWh** allowed by the static cap, recovering **53.171 kWh** relative
to the symmetric ramp schedule without storage.
[TalTech inverter data](https://data.taltech.ee/records/6hayh-x0h25) ·
[Unbuffered comparison](pv-export-slew-findings.md)

| Mean interval | Exact minimum converter (W) | Runs requiring a buffer | Recovered export (kWh) |
|---|---:|---:|---:|
| 10 s | 1,015 | 96 | 53.171 |
| 1 min | 839.5 | 92 | 18.117 |
| 5 min | 0 | 0 | 0 |
| 15 min | 0 | 0 | 0 |

On July 24 the available power after clipping drops from 2,100 to
0 W across two adjacent means at 17:46:10 and 17:46:20 on the
source clock. Export may drop by at most 70 W between those bins.
The converter therefore needs at least (2,100 − 70)/2 = 1,015 W.
Exact balanced schedules at that rating establish sufficiency on
every admitted run. At 4.2 kW and the same 420 W/min limit, the minimum
falls from 2,029.5 W on ten-second means to about 937.8 W at five
minutes and zero at fifteen minutes.
[Power cut and per-run certificates](../../../../successors/pv-slew-converter-v1/results/study.json)

The lower capacity bound comes from the July 16 run. Even at the
minimum shared converter rating, the future ramp constraints force
at least 12809/120 Wh of net discharge between 15:48:00 and 16:05:10
on the source clock. The largest lower bound from adjacent-window
generation contrast alone is 21.856 Wh. The local smoothing
construction uses a common initial stock of about 57.207 Wh and
has a sufficient capacity of about 113.781 Wh. This narrows the
capacity interval to about 7.039 Wh. The earlier interpolation
across whole-run envelopes requires 5.399 kWh for its much less
localized schedule.
[Local stock method](../../../../successors/pv-slew-local-stock-v1/README.md) ·
[Stock bounds and certificates](../../../../successors/pv-slew-local-stock-v1/results/study.json)

The independent audit checked 9,600 converter cuts and 7,611,688
export and stock positions in the 32-case power grid. It also checked
each of the 785,610 native positions in the local witness. The two
independent source readers used the same 8,729 admitted quarters.
[Verification](pv-slew-converter-verification.json)

The bounds refer to retrospective schedules on measured inverter
means using a lossless buffer, fixed cap and simulated export. Meter
export, household load, battery losses, sub-bin dynamics and operation
across missing observations remain open.

Replay both successors from the owner repository:

```sh
python3.11 -B successors/pv-slew-converter-v1/run_converter.py replay \
  --freeze-sha256 353d371f045d32712c61097f66710d22d373f5f5e1c015e04e2e685e59f1396f \
  --study-sha256 8103a6951fdced9aa967af0051edc27f0e50c526d7156afdd63ca4cc44be22c9
python3.11 -B successors/pv-slew-local-stock-v1/run_stock.py replay \
  --freeze-sha256 ebab6e4b3dcd930a41d0a323ee6b1aa02a9297bb820e6f4faea03a95b3fbb4d8 \
  --study-sha256 91b354ecf135de381cec2accde5a33dcc0cc3fde1776b5ce2a560f2c79a2f465
```
