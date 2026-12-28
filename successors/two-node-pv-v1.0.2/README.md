# Two-node PV numerical correction 1.0.2

The [first version](../two-node-pv-v1/README.md) completed all288runs and balances
but failed seven rear-extrema refinements and two independent controls.
[Version1.0.1](../two-node-pv-v1.0.1/README.md) reduced those to two primary
coarse-step failures with all96independent controls passing. Both complete
first outcomes remain immutable.

This version halves only the primary steps to0.0625/0.03125/0.015625s,retaining
the independent0.015625sHeun reference,all96variants,the288-slot denominator,
physical inputs,temperature metrics and numerical gates. The primary/reference
CPU caps are250000steps per case;the finest one-hour run takes230400steps.
No dependency installation,source-export copy or storage-reserve override follows.

The [protocol](protocol.json) and [derivation](reference.md) distinguish the
active/front thermal node from the rear node. Total heat capacity and combined
convection remain unchanged;internal transfer cancels from the total balance.
A rear-temperature electrical readout is diagnostic only. Extrema remain sampled.

```sh
python3.12 -B -m unittest discover -s successors/two-node-pv-v1.0.2/tests/unit
python3.12 -B successors/two-node-pv-v1.0.2/study.py seal
python3.12 -B successors/two-node-pv-v1.0.2/study.py capture --freeze-sha256 FREEZE
python3.12 -B successors/two-node-pv-v1.0.2/study.py audit --freeze-sha256 FREEZE --study-sha256 STUDY
python3.12 -B successors/two-node-pv-v1.0.2/study.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3.12 -B successors/two-node-pv-v1.0.2/study.py audit-replay --freeze-sha256 FREEZE --study-sha256 STUDY --audit-sha256 AUDIT
```

This is exposed-input numerical correction,not new measurements,physical
calibration or independent confirmation. First artifacts are exclusive and
externally hash-bound. No layer-stack/material qualification,annual yield,
measured sensor mapping or operating authority follows. Current source export
and fresh installation remain storage-gated.

