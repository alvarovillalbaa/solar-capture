# EN-01: useful photovoltaic yield under hypothetical optical and thermal changes

Last updated: 2026-10-31

This is a **simulation-only sensitivity release**. It does not establish a
manufacturable optical intervention, calibrated annual PV yield or empirical
climate transfer. The source specification permits this release when measured
optical parameters or reference output cannot be obtained. No measured dataset
was acquired. Research review is deferred by the user; no independent human
scientific acceptance is claimed.

The question is whether changing useful optical response improves net AC yield
at the same 10 m² aperture, 30 m² installation envelope and 1600 W inverter. The
baseline is monofacial, fixed 30° tilt. The 12-design factorial crosses 15/30/45°
tilt, hypothetical angular/electrical optical response and powered cooling.
The optical arm changes STC efficiency .20→.208, absorptance .90→.94 and IAM b0
.05→.02, so it is an explicitly bundled hypothetical intervention, not an
isolated coating mechanism. Nominal capacity changes 2000→2080 W. Cooling adds
12 W/m²K heat transfer and 15 W parasitic demand; added mass is recorded.

The model uses documented legacy PVWatts DC equations, isotropic transposition
and an uncalibrated coupled steady heat balance. Independent reference cases
check both DC branches, geometric factors, clipping and energy accounting.
Agreement with these assumptions is implementation evidence, not physical model
accuracy. The [model card](../docs/references/model.md) defines every boundary,
unit, domain limit, exclusion and the unavailable-inverter thermal assumption.

Three invented weather profiles at 30/45/55°N produce complete hourly 2021–2023
years: nine generated site-years (78,840 unique nominal weather rows). Four
site-years are development; five are held out, including all maritime years.
The 2020 short-window pilot is disjoint. Hourly observations and deterministic
replays do not increase the independent sample. There are **zero empirical
independent validation units**. Three invented site clusters support only a
conditional bookkeeping demonstration, especially with unequal holdout years
per site. Coordinates identify hypothetical profile geometry, not stations.

The [protocol](../protocols/study.json), input recipe, code and design list were
hashed and committed before final outcomes. `protocols/freeze.json` binds code
revision `633cb1b27f0ed5ad2ef20fe51d1a480549e4a41b`; freeze commit `d60195c`
precedes the first main run. Only the development-selected contrast is primary;
other held-out factorial comparisons and stresses are descriptive. There was no
post-outcome search, stopping or refinement.

Development selects `tilt30-opt1-cool0`, retaining baseline tilt and omitting
powered cooling. In the invented holdout it increases equal-site-mean paired net
yield by **13.4873 kWh/m²/year**, with conditional site-bootstrap interval
**[9.9800, 17.2248]**. The secondary equal-site-year average relative change is
**5.2971%**. These different weighting conventions are explicit: the absolute
primary gives each site equal weight, while the secondary percentage averages
five site-year percentages. The 3% relevance threshold is exceeded in this
model, but H1 remains **empirically unresolved** because optical feasibility and
reference output are missing. A real superiority claim is not authorized by
this finding.

For H2 the coupled-minus-fixed-25°C contrast in the selected benefit is
**−0.3313 kWh/m²/year**, interval **[−0.5413, −0.0411]** under the same conditional
site bootstrap. Thus thermal feedback reduces this assumed optical benefit.
The interval describes variability across invented profiles; it is not a
calibrated parameter probability distribution. H2 is supported only as a
conditional model interaction. The synthetic H3 lower bound is positive, but
H3 is **empirically unresolved**: invented climates cannot demonstrate transfer.

Eight registered stresses cover hot/still and cold/windy conditions, heavy
soiling/shading, high/low albedo, irradiance extremes, known outages and a missing
week. Correlated epistemic corners change thermal transfer, wiring loss, angular
loss and absorptance together, identically for baseline and selected arm.
Their intervals/ranges are sensitivity assumptions, not draws from defensible
physical distributions. Interannual generated variability remains separate from
these epistemic corners. No uncertainty component has been fitted to measurements.

The selected primary delta ranges from 7.2812 kWh/m² under heavy soiling/shading
to 15.1213 under extreme irradiance; the two parameter corners yield 13.0167 and
13.8903 kWh/m². No annual estimate is reported for the missing-week stress.
Known inverter outages remain scoreable at zero exported AC with explicit
curtailment/auxiliary accounting. Neither missing observations nor unavailable
generation is silently discarded. All 254 scheduled rows are present: 36 pilot,
48 development, 60 held-out factorial, 10 optical-only, 80 weather/operation
stress and 20 parameter-corner computations. The 36 short pilot and 10 missing
week rows are incomplete for annual scoring; all other rows are valid. Injected
out-of-domain and infeasible inputs are retained/rejected in the test evidence.

The complete [comparison table](comparison.csv) includes annual aperture and
capacity-normalized energy, peak power, temperatures, clipping, auxiliary demand,
mass, missingness and statuses. The [figure](sensitivity.svg) shows every held-out
factorial contrast, including negative/null values. The ledger retains failures,
constraints and hashes. FND-01 exports provide portable artifact, dataset recipe,
experiment and result records, with no cyclic package dependency on EN-03.

Reproduction uses `PYTHONPATH=src:. python3.12 scripts/study.py replay` followed by
`PYTHONPATH=src:. python3.12 scripts/render_report.py --check`. The full verifier
also independently integrates 18 annual traces with Decimal arithmetic and checks
FND-01 semantics/payload hashes. Source-export verification uses a separate
gitless directory with network access denied and existing read-only dependencies;
it does not prove fresh installation, hosted CI or an independent software stack.
The original main run took about 35 seconds, with zero provider calls and zero
purchased spend; CPU/wall time are retained, physical energy was not measured.

The next scientific action is acquiring permitted weather and calibrated optical,
thermal and electrical reference measurements, then freezing empirical bias/RMSE
targets from instrumentation accuracy. Bifacial parameters, tracking mechanics,
spectral changes, array self-shading geometry, economics and field deployment
need separate evidence. This release performs no fabrication, grid connection,
actuation or aircraft extrapolation.
