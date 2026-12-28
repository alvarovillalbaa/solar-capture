# When a constant DC scale can explain the Cyprus readings

Reuse all 2,552 July–August links from the archived origin-correction
comparison. Form the effective DC scale at a label by dividing its
electrical reading by the inherited irradiance response and the
relative temperature factor. Compute the ratio of ending to opening
scale. Repeat with the archived Pdc channel and the product Vdc × Idc
on identical support. This is a retrospective model diagnostic.
[Cyprus dataset](https://doi.org/10.5281/zenodo.15779578) ·
[Source DC response](../pv-cyprus-dc-v1/README.md)

Vary additive reading offsets by ±10 W, ±20 W/m² and ±1 K. These
are prescribed sensitivity radii. The power radius applies to the
constructed Vdc × Idc reading as a whole. Refuse a link for both
channels if any offset could make an endpoint's electrical reading,
irradiance or thermal factor nonpositive. Preserve every refusal.
Keep the two-branch irradiance response across the 125 W/m² join.

Let r be the allowed change in each offset divided by the width of
its uncertainty band. Evaluate shared offsets at r=0, rising freedom
at r=1/4 and 1/2, and independent offsets at r=1. Split the ratio
into three positive factors with separate nuisance coordinates.
Each factor's extrema fall at vertices of its two-offset feasible
region. On horizontal or vertical segments the factor is monotone.
On diagonal segments the derivative of its log is a difference of
log slopes. For positive affine functions and the inherited
irradiance response, the log slopes are nonincreasing. For the latter,
they fall from 2/G below the join to 1/G above it. Thus the ratio of
two values under the same shift is monotone along each diagonal.
The three extrema can be realized together. Their product gives an
attained endpoint, and all intermediate ratios are possible by
continuity. Compare the interval to 0.95 and 1.05, keeping equality
unresolved. Classify measured irradiance changes of at least
100 W/m² in absolute value as a separate retrospective stratum.

Find the first drift allowance compatible with a ratio of one on a
1/64 grid, retaining the adjacent failing bound. For the wide
temperature-coefficient arm, require a shared coefficient across
a link. Its extrema lie at −0.006 and −0.002 per K because the
thermal ratio is linear fractional in the coefficient at every
temperature-offset pair.

For each labeled day, retain exactly the unique endpoint samples
from supported links. Give each reading independent offsets and
allow its own temperature coefficient within the broad interval.
If L is the largest lower scale bound and U is the smallest upper
scale bound, the minimum maximum-to-minimum ratio is max(1,L/U).
When L>U any selected scales have at least that ratio, and every
node can select a value in [U,L]. This is exact for the relaxed
daily model and gives a necessary spread under a shared coefficient.

The power channels may share hardware and errors. The analysis
addresses variation relative to a fixed response on one archive.
The sensitivity radii do not identify instrument accuracy,
optical losses, changes in inverter operation or thermal parameters.
Unobserved periods and annual AC yield are outside this comparison.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit.py <recorded-pin>
```

[Findings](../../docs/results/2026/11-26/pv-cyprus-scale-drift-findings.md) ·
[Verification](../../docs/results/2026/11-26/pv-cyprus-scale-drift-verification.json)
