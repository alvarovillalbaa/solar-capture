# Lower DC forecasts for the Cyprus summer archive

This successor reuses the accepted 15-minute irradiance and DC point
forecasts. July calibrates a margin under the point forecast and August
evaluates it. An August day counts as covered if every evaluated DC reading
on that printed date is at least its lower forecast. July and August use
the same complete-case admission and origin irradiance threshold as the
predecessor. [University of Cyprus data release](https://zenodo.org/records/15779578)

Compare a rank over individual July links, a rank over daily maximum
overestimates, and a daily rank that scales each overestimate by the recent
irradiance change. A measured-origin DC persistence forecast uses the same
daily method as another control. Every lower forecast is at least zero.
The registered rank may produce a trivial zero lower forecast when the
calibration set is too small. The study reports the August tradeoff between
coverage and the size of the lower forecast under each fixed method.

The calibration file precedes evaluation. The audit reconstructs the
irradiance inputs from the publisher CSV, reopens the pinned temperature
predictions and checks each calibration score and lower forecast exactly.
Point-label power uses W and the reported means do not represent energy.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit.py
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-25/pv-cyprus-dc-floor-findings.md) · [Verification](../../docs/results/2026/11-25/pv-cyprus-dc-floor-verification.json)
