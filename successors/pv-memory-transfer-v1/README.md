# Forward-block photovoltaic thermal prediction

EN-01 compares steady, first-order memory and persistence forecasts
on three later July blocks using earlier observations for calibration.
The starting-weather forecast and the retrospective ending-weather
case share the same link mask and segment initial values.

- [Model and extension proof](reference.md)
- [Frozen protocol](protocol.json)
- [Forecasts and fold scores](results/study.json)
- [Independent audit](results/audit.json)
- [Findings](../../docs/results/2026/11-24/pv-memory-transfer-findings.md)

From this directory, set `PV_MEMORY_TRANSFER_FREEZE_SHA256` to
the freeze digest in the
[owner verification](../../docs/results/2026/11-24/pv-memory-transfer-verification.json).

```sh
python3 -B run.py replay --freeze-sha256 "$PV_MEMORY_TRANSFER_FREEZE_SHA256"
```
