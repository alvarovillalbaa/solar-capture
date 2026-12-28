# Cyprus DC power with frozen thermal forecasts

The [protocol](protocol.json) compares thermal forecasts at fixed
irradiance using one electrical calibration month and two later test
months. The [Cyprus thermal successor](../pv-cyprus-transfer-v1/README.md)
owns the frozen forecast source and the archive.
[University of Cyprus archive](https://zenodo.org/records/15779578) ·
[PVWatts point-value model](https://pvpmc.sandia.gov/modeling-guide/2-dc-module-iv/point-value-models/pvwatts/) ·
[Standard temperature coefficient](https://samrepo.nlr.gov/help/pvwatts_system_design.html)

The electrical scale is fit once for each registered temperature
coefficient using only June observations. Sensitivities share July
and August evaluation links. The ending irradiance and temperature
comparisons use observations unavailable at the forecast origin.

From this directory, run `python3 -B run.py replay --freeze-sha256 SHA256`
with the digest in the
[verification receipt](../../docs/results/2026/11-25/pv-cyprus-dc-verification.json).
