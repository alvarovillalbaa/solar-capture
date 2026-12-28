# Directional ramp limits and the efficiency needed for full export

On the June 22 TalTech run, the minimum round-trip efficiency
for full export falls from **91.080668–91.080669%** with the
symmetric ramp to **88.327247–88.327248%** with only the upward
ramp and **88.274328–88.274329%** with only the downward ramp.
The three other shortfall runs require exactly **100%** in all
three ramp arms. They have no above-cap input and still require
positive discharge under either single-direction constraint.
[Method](../../../../successors/pv-slew-directional-efficiency-v1.0.1/README.md) ·
[Earlier hardware ablation](pv-slew-hardware-ablation-findings.md)

The comparison uses the 2.1 kW export cap and 420 W/min in each
retained direction on the same ten-second bins. Each run must
export its clipped-energy target and restore its opening stock.
Converter power and finite stock bounds are redundant in all arms.

| TalTech run | Above-cap input (Wh) | Minimum discharge with both ramps (Wh) | Upward ramp only (Wh) | Downward ramp only (Wh) |
|---|---:|---:|---:|---:|
| June 22 | 6.847 | 69.921 | 51.813 | 51.548 |
| July 2 | 0 | 4.499 | 1.986 | 2.623 |
| July 8 | 0 | 21.992 | 11.678 | 13.394 |
| August 30 | 0 | 0.926 | 0.065 | 0.862 |

Discharge is rounded to the nearest 0.001 Wh. The rational
intervals in the capture give the exact outward bounds. At the
target, above-cap energy must cover all conversion losses. Three
runs have zero excess, so any positive discharge makes the target
unattainable at every efficiency below one. Reducing the amount
discharged in those runs therefore leaves their threshold at one.
[Exact threshold and discharge certificates](../../../../successors/pv-slew-directional-efficiency-v1.0.1/results/study.json)

| Round-trip efficiency | Full runs with both ramps | Upward ramp only | Downward ramp only |
|---:|---:|---:|---:|
| 81% | 96 | 96 | 96 |
| 90% | 96 | 97 | 97 |
| 95% | 97 | 97 | 97 |
| 100% | 100 | 100 | 100 |

The 96 runs already attaining full export at 81% retain their
feasible schedules under the same conditions or weaker ramps.
Higher efficiency can retain the same export by using less charge
and curtailing the extra input. The maximum minimum efficiency
across the 100 runs is exactly one in every arm.

Version 1.0.0 stopped when the input guard required positive
above-cap energy in the July 2 run. It produced no numerical
outcome. Version 1.0.1 accepts zero excess and includes the exact
direct-export and positive-discharge cases. The source runs,
arms and targets follow the original protocol.
[Preserved first failure](../../../../successors/pv-slew-directional-efficiency-v1/results/failure.json)

The independent audit verified all 12 rational duals and the
closing witnesses at 69,660 ten-second stock steps, including
all nine zero-excess cases. The capture replayed byte for byte
in a Gitless export with SciPy and NumPy imports disabled.
Metered export, actual battery behavior and operation across
missing bins remain open.
[Verification](pv-slew-directional-efficiency-verification.json)

## Reproduce the verification

```sh
python3.12 -B scripts/verify_directional_efficiency_export.py \
  --freeze-sha256 8aaacbdf202c3b5caeb329b05de4eb3aea3418b079e7b2ccb5adf051042d6e06 \
  --study-sha256 9d4244456495686b34982d9eb411400f865f01fd26bf4bc110e9c141a525e9a0 \
  --proposal-sha256 bb0bddf6bb3d39a6e81d8477f6235992614d09f341cf2ebeacd5680dc526b58a \
  --replay-python python3.11 --audit-python python3.12
```
