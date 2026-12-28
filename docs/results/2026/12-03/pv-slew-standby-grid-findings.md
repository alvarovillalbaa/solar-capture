# Standby draw with the TalTech export target held fixed

The verified 54.302 Wh TalTech schedules and the six associated
Hakadi cutoff settings can support **0 W of continuous standby**
over all 100 runs with the original exports. The 45-minute run
starting at quarter 91 on July 7 already uses all the charging
energy available to its fixed export profile. More capacity or
a different common opening cannot restore the reserve on that
run once a positive auxiliary draw is added.
[TalTech measured data](https://data.taltech.ee/records/6hayh-x0h25) ·
[Prior export and cutoff comparison](pv-slew-grid-stock-findings.md)

| Deliverable capacity, rounded (Wh) | Associated setting | Maximum continuous standby on the fixed path |
|---:|---|---:|
| 54.302000 | Original dispatch witness | 0 W |
| 54.302336 | 105 strings at 1C, 10 mV grid, ±2.5 mV common error | 0 W |
| 54.312156 | 55 strings at 2C, 1, 5 or 10 mV grid, ±1 mV | 0 W |
| 54.584884 | 55 strings at 2C, 5 or 10 mV grid, ±0.5 mV | 0 W |

Allowing the export profiles to change while preserving their
energy targets still gives a necessary upper bound of about
**34.1053 µW** on continuous standby. The binding August 19 run
lasts 23.75 h. Its reference export already equals its measured
PV energy. The allowed 1 mWh reduction can store at most 0.81 mWh
on the AC-deliverable boundary, which gives the upper bound. A 1 W
auxiliary would instead consume 23.75 Wh in that run. At the same
conversion efficiency it requires at least 29.321 Wh less export
than the original reference. The retuning bound relaxes finite
stock and the joint ramp constraints. Attainment of that upper
bound remains open.

The independent calculation closed 6,284,880 stock transitions at
the opening-interval endpoints of the four capacity cases. It
checked the relaxed upper bound directly over 785,610 measured
bins using marginal-price inequalities and rejected a wrong study
hash in both replay and audit. The stock-side auxiliary is a model
assumption. The results describe continuous operation across
the recorded intervals, including bins with no generation.
Mode-dependent standby, energy replenishment from the grid and
physically connected pack behavior remain open.

[Frozen method](../../../../successors/pv-slew-standby-grid-v1/README.md) ·
[Exact results](../../../../successors/pv-slew-standby-grid-v1/results/study.json) ·
[Verification](pv-slew-standby-grid-verification.json)

Run the bounded Gitless verification from the solar-capture root
with the energy-orchestration repository beside it.

```sh
python3.12 -B successors/pv-slew-standby-grid-v1/verify_export.py \
  --freeze-sha256 553fb320bed2d0cd6473d2759b76942ccaa5221d474ce7544099c8c216cf661f \
  --study-sha256 c9565065a9bb50a204bc0d41a94bf2e1cc9000e77398f239d4623888043d0fcf \
  --replay-python "$(command -v python3.11)" --audit-python "$(command -v python3.12)"
```
