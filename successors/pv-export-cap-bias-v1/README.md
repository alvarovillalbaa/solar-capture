# Time aggregation before an AC export cap

Use the ten-second Tallinn inverter series to compare an ideal AC
export cap applied to the recorded means with the same cap applied
after averaging generation over one, five or fifteen minutes. Every
resolution uses the identical complete fifteen-minute blocks. Time
averaging preserves the total uncapped energy and can hide generation
above the cap within a block. [Source data](https://doi.org/10.48726/6hayh-x0h25)

Clipping nonnegative power at a constant ceiling is concave.
Consequently, averaging first weakly increases reported export
energy against the recorded ten-second resolution. The gap is
piecewise linear in the cap and has knots at observed and averaged
power levels. Sweep all knots in integer arithmetic, retaining the
smallest and largest caps attaining the maximum together with fixed
nameplate-fraction comparisons. Independently reconstruct the
clipped sums from sorted power histograms.

This is a fixed-cap replay of generation at one site. It treats
each recorded mean as constant for ten seconds. Household load,
inverter controls, hardware transients, and real net meter
export remain outside the replay.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit.py
```

[Protocol](protocol.json) ·
[Findings](../../docs/results/2026/11-25/pv-export-cap-bias-findings.md) ·
[Verification](../../docs/results/2026/11-25/pv-export-cap-bias-verification.json)
