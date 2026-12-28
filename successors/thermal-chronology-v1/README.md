# EN-01 finite thermal chronology

Question: does the previous same-mean cooling-sign comparison survive finite
heat capacity, continuous multi-year temperature history and reversed pulse order?

Read the [protocol](protocol.json) and [equations and boundary](reference.md).
This is an additive sensitivity successor, using all78,840exposed source hours,
three hypothetical capacities, two optical endpoints and three fixed profiles.
Both initial-temperature endpoints and a nominal ambient start are retained.
It changes no earlier scientific result and supplies no physical PV validation.

After capture, reproduce both phases with their external receipt pins:

```sh
python3.12 -B study.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3.12 -B audit.py replay --freeze-sha256 FREEZE --study-sha256 STUDY --audit-sha256 AUDIT
python3.12 -B -m unittest discover -s tests/unit
```

Results remain local; storage policy prevents a fresh source copy/installation.
The two computations share written physics and source parameters, not physical
ground truth. No plant controller, startup/dwell model or recovered-data merge.
