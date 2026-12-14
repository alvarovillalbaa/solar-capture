# TalTech storage reaches both smaller Hakadi string-count thresholds

The 100 archived TalTech runs fit within **54.744 Wh of AC-deliverable
stock** with **22.880 Wh** of common opening and closing reserve.
The 1,015 W converter, 2.1 kW export cap, 420 W/min symmetric ramp and
90% efficiency in each direction remain fixed. Across the 35 revised runs,
the largest shortfall against retained export is below 0.001 Wh and the
sum of positive shortfalls is below 0.010128 Wh. The other 65 runs keep
their frozen profiles.
[Frozen schedules](pv-slew-lossy-stock-findings.md) ·
[Earlier 70 Wh witness](pv-slew-stock-reoptimization-findings.md)

The first trial used half the 54.744 Wh capacity as opening stock.
The June 22 solver reported infeasibility at that opening. The 28
accepted proposals from the other attempted runs still improved the
sufficient capacity to 58.308950 Wh, rounded up. That witness already
met the 105-string 1C threshold. The 55-string 2C threshold needed a
smaller capacity witness.
[First attempt and solver records](../../../../successors/pv-slew-hakadi-threshold-v1/results/) ·
[First verification](pv-slew-hakadi-threshold-first-verification.json)

The second trial set opening stock by subtracting June 22's exact
31.863997 Wh headroom requirement from the target capacity and rounding
the remainder down to 0.001 Wh. Six remaining runs received new
proposals. The resulting 54.744 Wh suffices for both integer thresholds.
The global solar capacity minimum is enclosed between **50.379937 and
54.744 Wh**, rounded outward. Compared with 113.042636 Wh at the same
converter rating for fixed export, the sufficient capacity falls by
approximately 51.6%.
[Revised method](../../../../successors/pv-slew-hakadi-threshold-v1.1/README.md) ·
[Exact stock result](../../../../successors/pv-slew-hakadi-threshold-v1.1/results/study.json) ·
[EN-03 count certificate](../../../../../energy-orchestration/docs/results/2026/12-02/solar-hakadi-string-count-findings.md)

The independent audit rebuilt all 100 runs and checked 1,571,220
stock steps at both endpoints of the common reserve interval. Replay
matched byte for byte and both Gitless checks rejected a changed
input hash. The dispatch uses full archived paths. Causal control,
charging behavior and hardware operation remain unverified.
[Verification](pv-slew-hakadi-threshold-verification.json)

## Reproduce the verification

```sh
python3.12 -B scripts/verify_hakadi_threshold_export.py --refined \
  --freeze-sha256 efb62912f405065ca3ee8b882d2e3bf8199d25bd40d575e7cea78c70df344647 \
  --study-sha256 d79460aee81b936343369b62f8b4ad187914815aef2bcb7ae73170c16483564f \
  --proposal-sha256 f97d994bd32e1df8e9321a62a44038929ca1369c4aafbe429c82b78e8154a2d9 \
  --replay-python python3.11 --audit-python python3.12
```
