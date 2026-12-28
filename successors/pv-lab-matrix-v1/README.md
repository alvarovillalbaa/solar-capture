# Measured PV power at two operating variables

Compare the original fixed temperature coefficient with interpolation
in the same module's irradiance–temperature laboratory table. Two
challengers interpolate measured watts and watts divided by irradiance.
Each challenger uses only the adjacent measured points required for
the query. All arms score the same five-minute links and admit every
required irradiance and temperature combination before scoring.
[Protocol](protocol.json) ·
[IEA PVPS validation dataset](https://pvpmc.sandia.gov/datasets/iea-pvps-task-13-module-validation-dataset/)

The archive and original thermal protocol date this sample to August
2018. This corrects the year in the previous power findings. The earlier
calculation already used the 2018 archive.
[Original power study](../pv-power-attribution-v1/README.md)

Reproduce on Python 3.11 or 3.12 from this directory.

```sh
python3 -B run.py replay --freeze-sha256 "$(shasum -a 256 freeze.json | cut -d ' ' -f 1)"
```
