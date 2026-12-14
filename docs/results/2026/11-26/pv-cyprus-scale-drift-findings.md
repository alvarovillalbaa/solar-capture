# Cyprus DC scale changes concentrate at a published time label

After adjusting for irradiance and module temperature, both electrical
readings require an effective DC scale increase of more than 5% on
**18 of 2,552** matched links. All 18 end at **17:00** on the printed
August 2015 clock, out of 29 August links ending at that label. They
survive independent ±10 W, ±20 W/m² and ±1 K reading offsets and every
shared thermal coefficient between −0.006 and −0.002 per K.
[Frozen protocol](../../../../successors/pv-cyprus-scale-drift-v1/README.md) ·
[Published Cyprus data](https://doi.org/10.5281/zenodo.15779578)

## Fifteen-minute links

Counts give strictly larger than 5% increases and decreases using
the inherited −0.0037 per K coefficient. The remaining links admit
values without a change of that magnitude. The two electrical
readings share the same 2,552 links.

| Offset coupling | Pdc increases | Pdc decreases | Vdc × Idc increases | Vdc × Idc decreases |
| --- | ---: | ---: | ---: | ---: |
| Shared | 54 | 9 | 54 | 9 |
| Quarter-band drift | 28 | 4 | 28 | 4 |
| Half-band drift | 24 | 1 | 24 | 1 |
| Independent | 20 | 0 | 19 | 0 |
| Independent, wider thermal coefficient | 18 | 0 | 18 | 0 |

For Pdc, a constant scale remains compatible on 735 links with
shared offsets. Allowing drift resolves another 1,796. The remaining
21 exclude exactly constant scale under independent offsets at the
inherited coefficient. All 20 increases above 5% under those offsets
are among the 195 links with an observed irradiance change of at
least 100 W/m². These strata are defined from both observed endpoints.

## Daily variation and low-light sensitivity

Across each day's admitted samples, a constant scale is incompatible
on the same **56 of 62 days** in both channels. On the same 40 days
the minimum possible high-to-low spread exceeds 5%. This daily test
allows each sample its own offset and thermal coefficient, so imposing
a common coefficient can only narrow the allowed scales.

After observing the time concentration, a separately pinned exploratory
calculation replaced the quadratic low-light response with a linear
response over the full irradiance range. It identified the **same 18
increases** in both channels. The clock concentration and alternative
response were examined on this same archive.
[Exploratory result](../../../../successors/pv-cyprus-scale-drift-v1/results/linear-light.json) ·
[Verification](pv-cyprus-scale-drift-verification.json)

The repeated time label localizes the discrepancy in the recorded
channels. Its physical cause remains unresolved. Sensor calibration,
clock and aggregation semantics, shading and comparison with an
independent irradiance reference remain unverified. Agreement between
Pdc and Vdc × Idc does not establish independent instruments.
