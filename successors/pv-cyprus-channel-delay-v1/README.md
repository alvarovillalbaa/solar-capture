# A shared irradiance timestamp offset on the Cyprus archive

The predecessor found 18 robust scale increases ending at 17:00.
This study tests whether a common shift of the irradiance channel
accounts for them while electrical and module-temperature labels
stay fixed. With a positive shift, an electrical sample is matched
to a later irradiance label. Interpolate irradiance linearly between
archived labels and use the predecessor's linear-light sensitivity.
[Source data](https://doi.org/10.5281/zenodo.15779578) ·
[Predecessor](../pv-cyprus-scale-drift-v1/README.md)

For the whole-archive comparison, screen consecutive within-day
links with origin irradiance at least 200 W/m². Require neighboring
irradiance readings so every shift between −900 and +900 seconds
has the same matched support under the modeled offsets. Both power
readings use the same cohort. Score the nominal ratio R of end to
origin effective scale with the inherited thermal coefficient.
The symmetric relative change is 2|R−1|/(R+1). Quantize per-channel
scores before aggregation and retain all support refusals.
June selects one fixed offset from the grid. July and August are
the exposed diagnostic cohort. September through May evaluate
the frozen selection on other months from the same installation.

For the 18 predecessor links and the five consecutive link endings
around each, compute the full continuous compatibility set. Nearby
low-light links are included when the full shift interval stays
positive under the inherited reading perturbations. For each channel,
let A be the uncertain electrical power ratio and B the shared
irradiance/temperature ratio. Their product must fall in [0.95,1.05].
The allowable interval for B is
`[0.95/max(A),1.05/min(A)]`. Intersect that requirement across Pdc and
Vdc × Idc before comparing it with the attainable optical and thermal
interval. With a linear light response, multiplied positive
denominators turn both overlap conditions into affine inequalities
on each side of zero offset. The endpoints are exact rational seconds.

Each link may choose independent reading offsets and any common
temperature coefficient from the predecessor's broad range.
The same optical and thermal values serve both electrical channels
within a link. Across links, the diagnostic permits different
nuisance values even for a sample appearing in more than one link.
An empty common set therefore rules out the tested offset family
even in that relaxation. A nonempty set gives candidate offsets
for this diagnostic.

The offset is a retrospective shift of label associations. The
source leaves sensor time windows, clocks, shading and operational
events unresolved. This study does not shift the archive, infer a
true clock correction or test prospective delivery of future data.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit.py <recorded-pin>
```

[Findings](../../docs/results/2026/11-26/pv-cyprus-channel-delay-findings.md) ·
[Verification](../../docs/results/2026/11-26/pv-cyprus-channel-delay-verification.json)
