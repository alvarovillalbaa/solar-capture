# Direct mean-POA bridge and paired cooling envelope

Read [requests](requests.json), [inputs](inputs.json), [protocol](protocol.json),
[theory](reference.md), [source review](source-review.json),
[source bindings](source-binding.json) and
[findings](../../docs/results/2026/11-19/poa-bridge-findings.md).

This is a new conditional mean-forcing boundary. It consumes already-transposed
30degree-south components without inventing DNI/solar azimuth or changing the
legacy API. Unknown beam response remains a shared continuous interval in the
reference/cooling comparison;inverter clipping and signed fan imports remain.
It is not a calibrated physical/subhourly PVproduction model.

Use actual pins from the [receipt](../../docs/results/2026/11-19/poa-bridge-verification.json):

```sh
python3.11 -B transfer.py prepare --freeze-sha256 FREEZE
# Execute each registered direct managed-curl command and record its actual terminal code:
python3.11 -B transfer.py record --freeze-sha256 FREEZE --site SITE --returncode CODE
python3.11 -B transfer.py finish --freeze-sha256 FREEZE
python3.11 -B study.py capture --freeze-sha256 FREEZE --acquisition-sha256 ACQUISITION
python3.11 -B audit.py capture --freeze-sha256 FREEZE --acquisition-sha256 ACQUISITION --study-sha256 STUDY
python3.11 -B study.py replay --freeze-sha256 FREEZE --acquisition-sha256 ACQUISITION --study-sha256 STUDY
python3.11 -B audit.py replay --freeze-sha256 FREEZE --acquisition-sha256 ACQUISITION --study-sha256 STUDY --audit-sha256 AUDIT
python3.11 -B -m unittest discover -s tests
```

First transfers/captures are exclusive. No retries,source replacement or
post-outcome tuning. Replay/audit make no source requests. Old weather,models,
failures and physical-validation limits remain unchanged.
