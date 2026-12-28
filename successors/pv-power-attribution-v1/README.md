# DC point-power errors with temperature and irradiance held apart

This study takes the two frozen August temperature forecasts and
applies the same electrical model to both. The 25°C maximum-power
column and relative temperature coefficient come from the supplied
laboratory workbook. No outdoor power coefficients are fitted.
[Protocol](protocol.json) ·
[Module dataset](https://pvpmc.sandia.gov/datasets/iea-pvps-task-13-module-validation-dataset/)

For each admitted August link, the model crosses the four temperature
inputs with origin and ending irradiance. Ending measurements supply
diagnostic controls for the size and sign of each substitution.
The measurement target is maximum DC power from the I-V record.
Matched links and all excluded roles are retained.

Reproduce from this directory with Python 3.11 or 3.12.

```sh
python3 -B run.py replay --freeze-sha256 "$(shasum -a 256 freeze.json | cut -d ' ' -f 1)"
```
