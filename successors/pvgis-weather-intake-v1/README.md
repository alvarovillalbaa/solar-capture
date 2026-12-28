# PVGIS5.3/ERA5 public resource intake

Read [requests](requests.json), [protocol](protocol.json),
[publisher/usage review](source-review.json), [normalization](reference.md),
[source binding](source-binding.json) and
[findings](../../docs/results/2026/11-19/pvgis-intake-findings.md).

This independently owned stage retains raw responses and exact UTC resource
summaries for the registered locations/years. ERA5 is reanalysis-derived weather,
not measured PV validation. No old synthetic result is reclassified.

Use actual pins from the [verification receipt](../../docs/results/2026/11-19/pvgis-intake-verification.json):

```sh
python3.11 -B acquire.py --freeze-sha256 FREEZE
python3.11 -B study.py capture --freeze-sha256 FREEZE --acquisition-sha256 ACQUISITION
python3.11 -B audit.py capture --freeze-sha256 FREEZE --acquisition-sha256 ACQUISITION --study-sha256 STUDY
python3.11 -B study.py replay --freeze-sha256 FREEZE --acquisition-sha256 ACQUISITION --study-sha256 STUDY
python3.11 -B audit.py replay --freeze-sha256 FREEZE --acquisition-sha256 ACQUISITION --study-sha256 STUDY --audit-sha256 AUDIT
python3.11 -B -m unittest discover -s tests
```

Acquisition is exclusive and limited to three public GETs;never rerun over
existing acquisition/partial raw files. Replay/audit are offline and do not
refresh source bytes. Direct legacy-model admission is refused pending a
versioned geometry/optics bridge. No electrical yield or physical validation.
