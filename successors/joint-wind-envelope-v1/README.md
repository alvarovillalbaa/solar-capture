# Sharp joint irradiance/wind mean envelopes

Version `en01/joint-wind-envelope/1.0.0`. The [protocol](protocol.json) and
[reference](reference.md) derive sharp attained steady Faiman model-temperature
means at fixed hourly irradiance/wind means and authored support. This separate
reference leaves the [older models](../thermal-chronology-v1/README.md) intact.
Read the [source review](source-review.json) and [deviation](deviation.md).

The complete inherited cohort contains78,840UTC resource hours across nine
site-years. Every hour retains lower/upper affine duals,finite attaining profiles
and a constant-profile comparison in the exact certificate-stream hash. The
complete outward hourly table and121summary groups remain reproducible;critical
profiles are retained without copying source bodies or a large certificate tree.

Use external hashes in the [findings](../../docs/results/2026/11-20/joint-wind-findings.md)
and [owner receipt](../../docs/results/2026/11-20/joint-wind-verification.json)
with `study.py replay` and `audit.py replay`,passing `--freeze-sha256`,
`--study-sha256` and,for the audit,`--audit-sha256`. Python3.11+stdlib,offline.

The reference coefficients are not calibrated for these sites or10mwind. The
envelopes do not cover physical temperatures,the old finite-capacity/radiative
models,actual weather,cooling gains or electricity. A measured five-minute
dataset was discovered but not acquired after download failures. Physical
validation,empirical holdout and native/consumer admission remain pending.
