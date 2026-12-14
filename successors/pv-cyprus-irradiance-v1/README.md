# Cyprus 15-minute irradiance forecast

EN-01 tests whether past irradiance improves archived point-label DC forecasts
at a fixed temperature model. The two thermal trajectories, DC conversion
and 2,552 July–August evaluation links come from
[pv-cyprus-dc-v1](../pv-cyprus-dc-v1/README.md). The archive comes from the
[University of Cyprus dataset](https://doi.org/10.5281/zenodo.15779578).

June 1–20 supplies a median irradiance for each printed clock time. June
21–30 selects a fixed pair of weights on the latest departure from that
profile and its last 15-minute change. The July–August forecast uses the
selected weights and only irradiance at or before each origin label.
Measured ending irradiance supplies a retrospective comparator.

Use Python 3.11+ with the standard library from this directory.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 <recorded-freeze-sha256>
```

[Protocol](protocol.json) ·
[Findings](../../docs/results/2026/11-25/pv-cyprus-irradiance-findings.md) ·
[Verification](../../docs/results/2026/11-25/pv-cyprus-irradiance-verification.json)
