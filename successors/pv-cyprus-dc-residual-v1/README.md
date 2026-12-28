# Correcting Cyprus DC forecasts with the origin measurement

The [prior work](../pv-cyprus-irradiance-v1/README.md) sends a
frozen irradiance forecast through a temperature-adjusted DC
response. This study uses measured origin DC, irradiance and
module temperature to compute the origin modeling discrepancy.
It tests carrying a fraction of that discrepancy as either
an additive correction or a change in the effective scale.

The absolute and corrected forecasts share the same fresh-origin
thermal estimate. June selects the correction on a fixed grid.
July and August retain every paired daylight case. Replacing
the ending irradiance, then the ending temperature, characterizes
how the archived measurement errors interact with the correction.
Those two views use realized values as retrospective diagnostics.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_residual.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit_residual.py --freeze-sha256 <recorded-pin>
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-26/pv-cyprus-dc-residual-findings.md) · [Verification](../../docs/results/2026/11-26/pv-cyprus-dc-residual-verification.json)
