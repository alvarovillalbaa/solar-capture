# EN01 exact steady temperature shape comparison

Version `en01/pv-shape/1.0.2` proves seven exact minimum uniform errors using
the admitted July 2018 backside readings. It also closes the earlier
constant Faiman bracket at a unique attained optimum. The two earlier
source-admission failures are retained. [Derivation](reference.md) ·
[Deviation](deviation.md) · [Findings](../../docs/results/2026/11-24/pv-shape-findings.md)

Run these commands with Python 3.11 or 3.12 from this directory.

```sh
python3 -B -m unittest discover -s tests/unit
python3 -B run.py replay study --freeze-sha256 0fd1ffb6e7fd8e7f57607f1264e85b9b9d7fc5948278bd51ca08400d00eb821e --study-sha256 4d545c4008ff2a330b95b34e1b6785428052ec4527c7bb7a2d5254f41d659f62
python3 -B run.py replay audit --freeze-sha256 0fd1ffb6e7fd8e7f57607f1264e85b9b9d7fc5948278bd51ca08400d00eb821e --study-sha256 4d545c4008ff2a330b95b34e1b6785428052ec4527c7bb7a2d5254f41d659f62 --audit-sha256 2506b65ce566e2ede0a3db314f23dfce5fa7f65a8962e716398eb1553936ebb6
```

Every original source row retains its status. The assignment table stores
exact predicted temperature rises for admitted rows and empty predictions
for refusals. Conditional model compatibility and physical calibration remain
separate. [Assignments](results/witnesses.csv) ·
[Verification](../../docs/results/2026/11-24/pv-shape-verification.json)
