# Corrected PVGIS publisher-schema intake

Read the [deviation](deviation.json), [protocol](protocol.json),
[original source/rights review](../pvgis-weather-intake-v1/source-review.json),
[original UTC/arithmetic derivation](../pvgis-weather-intake-v1/reference.md)
and [findings](../../docs/results/2026/11-19/pvgis-intake-findings.md).

The first incomplete intake remains immutable. This successor makes UTC
provenance explicit when the response omits its time-variable metadata,and
normalizes only numeric Int tokens exactly0or1. It reuses both existing source
bodies and registers one Madrid transport recovery;no successful site is
refetched. Raw bytes remain separate from the in-memory publisher-schema view.

Use actual pins from the [receipt](../../docs/results/2026/11-19/pvgis-intake-verification.json):

```sh
python3.11 -B transfer.py prepare --freeze-sha256 FREEZE
# Execute the single printed managed-curl command,then record its actual terminal code:
python3.11 -B transfer.py record --freeze-sha256 FREEZE --returncode CODE
python3.11 -B study.py capture --freeze-sha256 FREEZE --acquisition-sha256 ACQUISITION
python3.11 -B independent.py capture --freeze-sha256 FREEZE --acquisition-sha256 ACQUISITION --study-sha256 STUDY
python3.11 -B study.py replay --freeze-sha256 FREEZE --acquisition-sha256 ACQUISITION --study-sha256 STUDY
python3.11 -B independent.py replay --freeze-sha256 FREEZE --acquisition-sha256 ACQUISITION --study-sha256 STUDY --audit-sha256 AUDIT
```

Acquisition and first captures are exclusive. Replay is offline. Resource
irradiation is not electrical yield,and ERA5 is not measured PV validation.
Direct legacy-model admission stays refused pending interval geometry/optics.
