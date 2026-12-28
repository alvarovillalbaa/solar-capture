# Lower TalTech stock closes six Hakadi cutoff settings

The 100 archived TalTech runs fit within **54.302 Wh** of
AC-deliverable capacity, down **0.442 Wh** from the previous
witness. All use the same common opening and closing reserve.
An opening of **22.438 Wh** works, and every run exports at least
its reference target minus **0.001 Wh**. The 1,015 W converter, 2.1 kW export
cap, 420 W/min symmetric ramp and two 90% efficiencies are unchanged.
[TalTech measured data](https://data.taltech.ee/records/6hayh-x0h25) ·
[Previous dispatch witness](../12-02/pv-slew-hakadi-threshold-findings.md)

The new dispatch establishes the smaller string count in six
settings that were previously open. The 2C case can use **55
strings on a 5 or 10 mV grid** with **±0.5 mV** extra common
cutoff error. It also fits on all three grids at **±1 mV**.
At 1C, 105 strings suffice on a 10 mV grid at ±2.5 mV.

| Rate and count | Grid steps | Extra common error | Fixed cutoff | Stock margin above the new witness |
|---|---|---|---|---:|
| 2C, 55 | 5 and 10 mV | ±0.5 mV | 3.510 V | 282.884 mWh |
| 2C, 55 | 1, 5 and 10 mV | ±1 mV | 3.510 V | 10.156 mWh |
| 1C, 105 | 10 mV | ±2.5 mV | 3.710 V | 0.336 mWh |

Margins use the lower endpoint of the cell work enclosure and
the exact dispatch witness, rounded to the nearest 0.001 mWh.
The combined evidence now resolves **23 of 30** registered grid
settings. The existing 56-string result at 2C on the 10 mV grid
with ±5 mV still follows from the unchanged necessary dispatch
bound. The global stock minimum lies between **50.379937 Wh**
and **54.302 Wh**, rounded outward.
[Cutoff-grid resource bounds](../../../../../energy-orchestration/docs/results/2026/12-03/solar-hakadi-grid-stock-findings.md) ·
[Exact dispatch and matched settings](../../../../successors/pv-slew-grid-stock-v1/results/study.json)

The frozen numerical study retained 68 solver attempts, including
14 timeouts. The later July 16 proposal helped close both larger
stock targets. The 53.011 Wh trial still had 12 open runs. A
separate deterministic search for mixtures of archived paths
at the same opening kept all 12 open. Feasibility at 53.011 Wh
remains open.
[Numerical trial archive](../../../../successors/pv-slew-grid-stock-v1/results/proposals.json.gz) ·
[Archived mixture results](../../../../successors/pv-slew-grid-stock-v1.1/results/study.json)

Each independent audit checked **1,571,220 stock transitions**
across the 100 runs at both endpoints of the common reserve
interval. Both outcomes replayed byte for byte with Python 3.11.
The audit used Python 3.12. The Gitless checks used the archived
proposals and ran without network access. The 20 native unit
tests passed. The dispatch uses full archived paths. Causal
control and installed pack behavior remain open.
[First verification](pv-slew-grid-stock-first-verification.json) ·
[Mixture verification](pv-slew-grid-stock-blend-verification.json)

## Reproduce the verification

```sh
python3.12 -B scripts/verify_grid_stock_dispatch_export.py \
  --freeze-sha256 d55efcc29f1df9f830b2d475d5e695a4b07d0948d3c96af94443a662d01ada16 \
  --study-sha256 7717b7c18df5ff3ea0ae2dd087cc8d1714c79e4b27d8b629dd4e920b1e3c8690 \
  --proposal-sha256 b5b8f958f7267b7da0fb005f8441671cb054895e9ebde62b2fba535ac2589f6b \
  --replay-python python3.11 --audit-python python3.12
python3.12 -B scripts/verify_grid_stock_dispatch_export.py --repair \
  --freeze-sha256 a7828e0b70a40943691c184fb87c68dc0fa1818040f28b96d186d47463ab0e7f \
  --study-sha256 2758d8d839d4c98185e0919c9e4e681866c6bc145f486cf735eba5f8d7a059f6 \
  --proposal-sha256 30056b4cf0f87818a44655a03fb24f8bb4eb2320339963f9dabc0f00c5e5eab6 \
  --replay-python python3.11 --audit-python python3.12
```
