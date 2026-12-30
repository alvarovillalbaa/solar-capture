# Model and measurement boundary

Last updated: 2026-10-31

The aperture is 10 m², installation envelope 30 m² and inverter 1600 W for every
matched comparison. Capacity follows aperture × STC efficiency × 1000 W/m²;
the hypothetical optical arm changes it from 2000 to 2080 W. Mass increases are
explicit and bounded at 15 kg/m². There is no land/inverter reoptimization arm.
Self-shading is supplied as a scenario loss; the model does not infer array
spacing, terrain or spectral response. No tracking or bifacial arm is registered
because no measured parameter card exists. These are source-permitted exclusions.

Input windows are interval-average W/m² with explicit UTC starts and duration in
seconds. Solar azimuth is clockwise from north, tilt from horizontal. Transpose
raw DNI/DHI/GHI by beam cosine plus isotropic sky and ground view factors.
GHI must close as DNI × positive cosine(zenith) + DHI. Precorrected POA is rejected
to prevent a second reflective-loss correction. Broadband angular optics uses
`max(0, 1 - b0*(1/cos(AOI)-1))` on the beam and a separate diffuse factor. Soiling
and shading are multiplicative attenuation. Absorbed power is effective irradiance
times broadband absorptance, separate from electrical response and nominal rating.

DC uses the **legacy two-branch PVWatts point-value model documented by Sandia**,
not a full/current PVWatts service: the irradiance multiplier is E/1000 above
125 W/m² and .008 E²/1000 below, multiplied by nominal power and
`1 + gamma*(cell_C-25)`. See the [source register](../provenance/original-register.md).
Independent hand calculations check both branches and the exact boundary.

The thermal extension is our uncalibrated steady-state balance:
`absorbed_W_m2 - dc_W/aperture = h*(cell_C-air_C)`, where
`h = h0 + hwind*wind + cooling`. We solve this linear coupled equation
algebraically and check its residual. This is not a measured thermal model or
an implementation of Faiman/NOCT. Cooling adds a heat-transfer coefficient and
15 W fan load during illumination; it can lose net energy. Coefficient ranges
are sensitivity assumptions, never probability distributions or component specs.
The optical-only ablation fixes cell temperature to 25°C and disables the heat
balance claim. No transient or radiative physics is independently validated.

DC wiring losses precede constant inverter efficiency and AC clipping.
Unavailable intervals export zero AC. Fans can draw from the grid even when
the inverter is unavailable. Net AC may be negative; it is never floored to
hide auxiliary imports. The current electrical boundary assumes potential DC
power is extracted and any unavailable AC is curtailed outside the module;
open-circuit thermal behavior is outside the applicability of this release.

Missing weather produces null trace values and missing seconds. Timestamp gaps,
missing weather and imputed seconds are separate. Annual yields require complete
calendar coverage without missing weather, including leap days. Imputed inputs
remain flagged in every summary. No interpolation is performed. An unavailable
inverter with known weather is different from an unknown weather interval.

Input support is deliberately finite: raw irradiance and POA ≤2000 W/m², ambient
−60..65°C, modeled cell −60..120°C, wind 0..60 m/s. Invalid or unstable thermal
parameters fail. Validation is software domain checking, not feasibility evidence.

Paired effects use whole site-years, equal-weight site means and a site bootstrap.
All scheduled designs, failures and infeasible outcomes remain in the comparison.
If any required pair fails or is incomplete, the primary effect is not reported;
a labelled complete-case diagnostic cannot promote that arm. With only three
invented sites, intervals demonstrate bookkeeping only. The full trace is retained
for the executable example; annual study summaries bind regenerated inputs by hash.

## Successor observation comparison

The [net-AC comparison successor](../../successors/measured-validation-v1/README.md)
adds exact-window matching, duration-weighted residuals/energy, explicit
coverage and deterministic meter-uncertainty bounds. It preserves this frozen
model and all original results. A synthetic comparison or unverified measurement
declaration cannot establish empirical acceptance; representative independent
measured weather/output and physical applicability remain unresolved.
