# EN-01 · How much does fixed tilt change useful yield?

**30° south was the best of five angles on the development grid.** The glass reference rose from 231.50 to 269.63 kWh/m² annually on average across Madrid and Hamburg in 2021–22. At 45° it produced 267.16. This narrow difference is a reason to compare more geometries and validate sky conditions before choosing an installation angle.

The same 30° setting was then applied to both optical designs and all four sky and horizon assumptions. The table shows mean relative net AC gain against the matched horizontal control over Athens 2021–23 and Madrid and Hamburg in 2023.

| Sky assumption | Direct-beam cutoff | Glass | Selective card |
| --- | ---: | ---: | ---: |
| Isotropic | 3° | 14.82% | 13.22% |
| Isotropic | 8° | 14.14% | 12.59% |
| Circumsolar sensitivity | 3° | 17.44% | 15.61% |
| Circumsolar sensitivity | 8° | 16.77% | 14.98% |

Every paired comparison increased net AC under the assumed geometry. The primary glass comparison ranged from 13.09% to 17.27%. In Madrid in 2023 its estimated net AC increased from 296.26 to 343.81 kWh/m² while inverter clipping rose from 0.04 to 1.99 kWh/m². These figures compare equal aperture. Row spacing and roof area could change that ranking.

## Model and evidence

This successor uses all 78,840 hourly records from the [parent PVGIS-ERA5 comparison](../README.md), sourced from the [European Commission Joint Research Centre](https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis_en). The same weather has already been inspected. This is a geometry sensitivity on reanalysis with hypothetical panels. It provides no independent evidence of a material gain or site performance.

The code first recovers 18 parent horizontal yields. It then projects direct and diffuse irradiance using [Sandia's plane-of-array decomposition](https://pvpmc.sandia.gov/modeling-guide/1-weather-design-inputs/plane-of-array-poa-irradiance/). The due-south component of the solar vector follows from latitude, archived altitude and an approximate sinusoidal declination by day of year. The inferred horizontal component is bounded by the available vector length. The isotropic sky term uses its unobstructed view factor. Reflected light uses the complementary ground view and assumed albedo of 0.2. The alternative sky places one quarter of original diffuse radiation near the sun when direct radiation is present and the sun is at least 10° high. This is an authored sensitivity.

Dividing horizontal beam by a small elevation sine is unstable. The two cutoff scenarios reassign low-sun beam and excess above a 1,100 W/m² normal-beam limit to the diffuse term, preserving global horizontal energy. Each case therefore has its own horizontal baseline. The parent incidence response, heat balance, soiling and inverter clipping are retained. The model checks normal incidence, tilted sky and ground components, horizontal energy closure and hourly electrical and thermal balances. It omits row shading, terrain, tracking and sub-hourly variability.

## Reproduction

Run `python3.12 -B run.py --verify` in this directory. It checks [frozen inputs](freeze.json), recomputes the [registered study](protocol.json) offline, runs the checks and requires byte-identical [results](result.json). The local freeze records identity without independent preregistration. A changed model or cohort needs a successor version.
