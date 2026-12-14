# EN-01: continuous convection allocation

At fixed total convection, compare front/rear allocation using the declared
steady two-node PV equations. Read [reference](reference.md),
[protocol](protocol.json), [authored inputs](inputs.json) and the
[findings](../../docs/results/2026/11-19/cooling-allocation-findings.md).
This version adds an endpoint theorem and exact rational root enclosures;
five sampled splits alone would not certify a continuous optimum.

After the local freeze, the write-once commands are:

```sh
python3.11 -B study.py capture --freeze-sha256 FREEZE
python3.11 -B audit.py capture --freeze-sha256 FREEZE --study-sha256 STUDY
python3.11 -B study.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3.11 -B audit.py replay --freeze-sha256 FREEZE --study-sha256 STUDY --audit-sha256 AUDIT
```

Supply actual SHA256 values from the [verification receipt](../../docs/results/2026/11-19/cooling-allocation-verification.json).
Run `python3.11 -B -m unittest discover -s tests` for focused controls.
No physical cooling design, measured gain, net-AC/annual gain or deployment
authority follows. G=0 temperature ranking is never promoted to a DC gain.
