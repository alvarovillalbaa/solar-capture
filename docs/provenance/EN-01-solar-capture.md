# EN-01 — Solar capture and useful photovoltaic yield

| Field | Specification |
|---|---|
| Proposed repository | `solar-capture` |
| Status | Research specification; proposed, unexecuted |
| Source intent | “Solar energy harnessing”: increase the absorption capability of solar panels |
| Primary output | Reproducible design-comparison toolkit, calibrated model cards, and thesis |
| Required portfolio contract | FND-01 `research-contracts` artifact, dataset, experiment, and result schemas |
| Independent user | PV designer or research team comparing optical and system design choices |

## 1. Research question and scientific boundary

Which changes to panel optical response, orientation, cooling, and system configuration increase **useful annual electrical energy** under a specified aperture, installation envelope, and operating environment? Separate three quantities: incident irradiation, absorbed optical energy, and exported electrical energy. A larger optical absorption fraction does not, by itself, establish a larger electrical yield. The study must carry optical gains through thermal and electrical models and explicitly account for inverter clipping, parasitic loads, shading, and unavailable hours.

The initial thesis is a model-based design and uncertainty study. It can identify promising parameter regions and measurement priorities. It cannot establish that an unmanufactured coating, texture, or cell architecture is achievable. Material-level claims require measured spectral and angular response with provenance; hypothetical response curves remain labelled hypothetical throughout the report.

Sandia's PV Performance Modeling Collaborative describes the modeling chain from weather and irradiance through module temperature, current–voltage response, and system output. Its plane-of-array guide distinguishes beam, diffuse, and reflected components and cautions against applying a reflective-loss correction twice to measurements that already include it. These sources motivate the separated model interfaces; they do not demonstrate a gain for any proposed design. [E-S01](https://pvpmc.sandia.gov/modeling-guide/) [E-S02](https://pvpmc.sandia.gov/modeling-guide/1-weather-design-inputs/plane-of-array-poa-irradiance/)

## 2. Hypotheses and estimands

- **H1, useful capture:** at fixed aperture and registered balance-of-system constraints, at least one feasible optical/orientation intervention produces a positive held-out annual AC-energy difference against the registered baseline. Record any change in rated capacity rather than forcing it to remain constant while optical/electrical response changes. A **3% relative increase** is the proposed practical relevance threshold, not a forecast or approved requirement.
- **H2, thermal interaction:** the estimated benefit changes when temperature feedback is enabled; an optical-only ranking is therefore not assumed to preserve the full-system ranking. Report the difference and its interval, including an interval containing zero.
- **H3, transfer:** the selected configuration preserves a positive lower confidence bound for the mean paired yield difference across the registered out-of-sample site-years. If this fails, identify the climate/operating envelope where the configuration remains useful instead of claiming general superiority.

The primary estimand is the paired annual difference in net AC energy per square metre of aperture. Secondary estimands are kWh per installed kWp, peak AC power, maximum modeled cell temperature, curtailment, added mass per area, and auxiliary energy. Report both aperture-normalized and capacity-normalized metrics because changing module efficiency changes their interpretation. Monetary comparisons are optional parameterized scenarios, not current price assertions.

## 3. Scope and experiments

The first release compares a fixed-tilt monofacial reference with registered alternatives: tilt optimization, bounded angular-loss changes, bifacial response where measured parameters exist, and a cooling strategy with explicit pumping/fan energy. Tracking is a separate intervention because it changes structure, moving parts, and parasitic demand. A design cannot silently obtain more land area or a larger inverter while appearing to be only an optical improvement.

Use a proposed minimum of three contrasting climate locations and three complete weather years per location, subject to data availability. Register actual coordinates, years, resolution, and the physical surface being normalized before execution. Start with public weather; add measured reference-system output only when its provenance and use rights are known. Synthetic weather is useful for boundary tests but must never be counted as an independent measured validation dataset.

Run a small factorial design separating optical response, mounting/cooling, and orientation. Hold panel area, electrical configuration, and inverter assumptions constant within each comparison. Use an explicit second comparison with reoptimized balance-of-system sizing when that is economically or physically meaningful. Compare constrained optima only under matching constraints.

The proposed experimental sequence is:

1. Reproduce a simple irradiance-to-power reference with hand-checkable cases.
2. Establish one documented PV model as the baseline and compare an independently implemented reference case.
3. Quantify one-factor changes to expose mechanism and interaction errors.
4. Optimize on development site-years only; retain the entire search history and budget.
5. Freeze configurations, then evaluate held-out years and at least one held-out climate location.
6. Stress irradiance extremes, soiling, albedo error, partial shading, wind uncertainty, clipping, and missing observations.

## 4. Data and interfaces

PVGIS is a candidate source for location-specific irradiance and PV-related weather. Its documented API has explicit versioned entry points, and the JRC describes PVGIS 6 as a beta at the access date. Pin the chosen API and data release; do not mix releases in a single claimed comparison. Data availability is verified at study execution rather than assumed here. [E-S03](https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis/using-pvgis-5/api-non-interactive-service_en) [E-S04](https://photovoltaic-geographic-information-system.ec.europa.eu/en/about-pvgis-6)

| Artifact | Required content and units |
|---|---|
| `SolarScenario` | UTC timestamps; location; interval duration in s; GHI/DNI/DHI or explicitly identified POA irradiance in W/m²; air temperature in °C; wind in m/s; source and quality flags |
| `PanelDesign` | Aperture m²; nominal W; optical-response source; angular/spectral domains; mounting geometry; temperature-model parameters; inverter and loss assumptions |
| `SolarTrace` | Incident and effective irradiance W/m²; cell temperature °C; DC/AC power W; parasitic power W; clipping/availability flags; accumulated energy Wh |
| `DesignComparison` | Frozen baseline; paired scenario IDs; primary/secondary effects; intervals; constraint violations; sensitivity and provenance references |

Intervals represent averages over stated windows; a timestamp alone must not imply instantaneous versus averaged power. Reject overlapping intervals and unspecified timezones. Preserve missingness and distinguish imputed from observed weather. Never interpolate across a long unavailable interval without reporting its impact. Optical-response curves must declare whether reflectance, transmittance, or absorptance is represented, their wavelength units, and whether the input is broadband or spectral.

The local API should support `simulate(scenario, design)` and `compare(scenario_set, designs, protocol)` as pure, deterministic interfaces for deterministic configurations. CLI commands should validate inputs, run a named frozen experiment, and reproduce a result table. A mock dataset bundled with the repository allows offline use without any portfolio service.

## 5. Validation, uncertainty, and acceptance

Validate geometry and energy bookkeeping separately from empirical model accuracy. Analytic cases cover zero irradiance, uniform fixed illumination, zero auxiliary power, and inverter limiting. Conservation checks must operate at defined boundaries; an electrical conversion model is not required to turn every absorbed optical watt into electricity.

Proposed numerical gate: normalized annual integration discrepancy below **0.1%** between the independent energy accumulator and the simulator's reported total, using `max(1 Wh, absolute integrated energy)` as the denominator. This is an implementation gate, not an empirical accuracy claim. Reference-model agreement must be explained by matching model choices and parameters; agreement between two implementations of the same assumptions is not physical validation.

Where measured electrical output exists, preregister acceptable normalized bias and RMSE from the instrumentation accuracy and intended use. Do not insert a universal accuracy target after observing the residuals. Hold out entire site-years; adjacent hourly samples are not independent replication. Use paired block bootstrap or hierarchical estimates over site-years, retaining within-year temporal structure. With very few independent sites, report the weak support for population-wide conclusions rather than relying on narrow intervals from thousands of hourly rows.

Propagate uncertainty in weather, optical parameters, thermal parameters, and losses with declared correlations. Report epistemic uncertainty separately from interannual weather variation when possible. Keep sensitivity analyses distinct from probabilistic uncertainty when parameter ranges lack a defensible distribution. Freeze the primary outcome and multiplicity approach before testing many configurations.

**Completion gate:** the reproducible benchmark, model cards, complete comparison table, and thesis pass review even if no intervention achieves the proposed 3% threshold. A superiority claim additionally requires physical feasibility, held-out evidence, uncertainty reporting, and no hidden relaxation of area, mass, or operating constraints. A simulation-only finding must say so in every exported summary.

## 6. Reuse and independent usefulness

The repository is useful independently as a local PV design screening tool with example datasets and exportable traces. Required inter-repository coupling is schema compatibility with FND-01; it does not require an always-running central service.

Optional artifact consumers are EN-03 `energy-orchestration` for generation scenarios, EN-02 `storage-density` for battery charging duty cycles, and AE-01 `sensing-aircraft` for an explicitly separate mass-constrained solar-assisted aircraft scenario. Aircraft conclusions require their own geometry and flight validation and cannot be inferred from a stationary array result. AI-01 `evaluation-lab` can analyze experiment outcomes, AI-03 `data-feedback` can curate source records, and AI-02 `factuality-uncertainty` can audit technical claims and uncertainty statements. These exchanges must not create package-import cycles.

## 7. Repository contents and execution backlog

Proposed layout: `src/solar_capture/{irradiance,optics,thermal,electrical,comparison}/`, `schemas/`, `configs/`, `data/manifests/`, `tests/reference_cases/`, `experiments/`, `reports/`, and `thesis/`. Large/raw datasets remain external with hashes and retrieval instructions. Include environment lockfiles, a source/license register, and a small executable example.

| Task | Deliverable | Acceptance evidence |
|---|---|---|
| EN-01-T01 | Scope and measurement-boundary decision record | Aperture, land, capacity, thermal, and electrical boundaries unambiguous |
| EN-01-T02 | Weather and parameter manifests | Retrieval versions, units, licenses, gaps, and split IDs recorded |
| EN-01-T03 | Baseline model and analytic fixtures | Energy integration, zero-input, clipping, and unit checks pass |
| EN-01-T04 | Optical/thermal ablation suite | Each intervention's changed parameters and physical support listed |
| EN-01-T05 | Frozen comparison protocol | Search budget, primary outcome, uncertainty method, and holdout hashed |
| EN-01-T06 | Held-out analysis and thesis | All runs, failures, null findings, limits, and reproduction command included |

The milestones are baseline validity, data sufficiency, frozen experiments, and reviewed findings. No calendar commitment is inferred from the source. If measured optical parameters or reference output cannot be obtained, release a sensitivity-study artifact and explicitly narrow the claim. Fabrication, grid connection, and field deployment are future work requiring their own engineering plans; this specification authorizes none of those activities.

## 8. Evidence register

Source intent: [Notion eng-research](https://app.notion.com/p/402a1ee8bd068049accae3dcf68095ae), accessed 2026-10-28. Technical sources E-S01–E-S04 were opened on 2026-10-28 and support method selection or data discovery only. No experiments, repository creation, measured gains, or material feasibility have been established by this specification.
