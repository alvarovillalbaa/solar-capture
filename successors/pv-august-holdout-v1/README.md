# August holdout for PV module temperature

The study fits the existing ordered-response models on July and scores
the historical calibration choices on the adjacent month. All models
see only the beginning weather in August. Each contiguous August
segment begins with its first measured temperature.

The four model combinations cross beginning or ending weather in
historical calibration with steady or recursive temperature response.
Segment-start persistence gives a fifth comparison. The registered
primary contrast is ending-calibrated memory versus beginning-calibrated
memory on pooled mean and maximum absolute temperature error.

The [protocol](protocol.json) defines admission and numerical checks.
The [acquisition receipt](acquisition.json) binds the unchanged downloaded
CSV. Both months refer to the same monitored module and site. The data
support a temporal test within that setting. Sensor synchronization,
independent sites, and electrical yield remain open.
[Official dataset](https://pvpmc.sandia.gov/datasets/iea-pvps-task-13-module-validation-dataset/)

Reproduce the frozen artifacts with Python 3.11 or newer.

```sh
python3 -B run.py replay --freeze-sha256 "$(shasum -a 256 freeze.json | cut -d ' ' -f 1)"
```
