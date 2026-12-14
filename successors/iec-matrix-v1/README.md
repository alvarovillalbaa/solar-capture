# Source-conditioned IEC matrix comparison

The [protocol](protocol.json), [inputs](inputs.json) and [derivation](reference.md)
retain all20author-repackaged module matrices:360published points,60calibration
and300qualification rows. Only1000W/m²rows determine each new nominal rating
and temperature slope. No metadata fit coefficients or qualification powers
enter the predictor. Full Cartesian missingness and separability rectangles
remain explicit; no source point is interpolated or silently dropped.

The [acquisition](acquisition.json) retains23exact Git blobs with attribution
and source measurement notes. The independent audit imports neither primary
model nor study. Execution is offline and standard-library only. First outputs
are exclusive; scientific corrections require successors and deviations.

```sh
python3.11 -B study.py capture --freeze-sha256 FREEZE
python3.11 -B audit.py capture --freeze-sha256 FREEZE --study-sha256 STUDY
python3.11 -B study.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3.11 -B audit.py replay --freeze-sha256 FREEZE --study-sha256 STUDY --audit-sha256 AUDIT
```

This exposed-source condition comparison does not establish calibrated physical
uncertainty,independent specimen identity,material superiority,annual yield or
native API admission. Original source workbooks remain unacquired;dataset
rights inheritance/redistribution review and independent scientific review
remain distinct from file integrity and numerical reproduction.
