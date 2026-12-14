# Public ERA5 resource intake and an explicit model boundary

The source specification calls for documented public weather and eventually
measured reference output. This stage acquires a declared public weather
resource without calling it a physical PV validation campaign. Its API requests,
locations,years,normalization and checks are frozen before any response body.
All acquired summaries are exposed intake; they are not a protected holdout.

## Version,rights and meaning of the source

The [JRC API documentation](https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis/using-pvgis-5/api-non-interactive-service_en)
documents the versioned5.3 endpoint and hourly `seriescalc` parameters. Explicit
PVGIS-ERA5 selection avoids a location-dependent default database. Radiation
components are requested on a horizontal fixed plane with no horizon; PV power
calculation and angle optimization are disabled. The HEAD204observation checks
function existence only; successful GET bodies are required for data intake.

The [JRC usage conditions](https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis/general-information/usage-conditions-data-protection_en)
permit free reuse and ask for publisher acknowledgment. This is recorded as
publisher-specific permission,not an inferred SPDX licence or public domain.
Attribution: Photovoltaic Geographic Information System (PVGIS) of the European
Commission Joint Research Centre. [PVGIS main source](https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis_en).

The [manual](https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis/using-pvgis-5/pvgis-5-user-manual_en)
identifies ERA5 as reanalysis and documents2005-2023coverage. This source is
derived environmental information,not an invented T2 fixture and not a local
irradiance,module-output or cooling measurement. Sites/years share source/model
lineage; neither hourly samples nor nine site-years are assumed independent
statistical replication. No uncertainty calibration or general-climate inference
is supplied by source acquisition.

## Time and arithmetic

Manual section9.3 describes ERA5 hourly means at HH:30,unlike the instantaneous
satellite-image times in some SARAH products. UTC field semantics come from
the [hourly output documentation](https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis/using-pvgis-5/pvgis-5-tools/hourly-radiation_en).
Each accepted centre c becomes the explicit half-open interval
[c-30minutes,c+30minutes). No timezone guessing,daylight-saving shift,minute
flooring,missing-hour filling or TMY relabeling is performed. All26280hours per
site must match the2021-2023UTC calendar in order.

The retained radiation fields are direct,diffuse and reflected power per area.
For slope0 the reflected contribution must be zero. Global horizontal radiation
is defined here as the sum of those reported components. It is not an independent
measurement of radiation closure. For each3600second interval,

```
component_Wh_per_m2 = component_W_per_m2 * 3600 / 3600.
```

All raw decimal literals are read exactly. Monthly and annual totals therefore
sum exact decimal power values,without floating accumulation. Mean temperature
and wind are duration-weighted means because all admitted intervals have equal
duration. Extrema and Int reconstruction flags are retained; flags are not
silently converted into missingness or a quality certification.

The primary uses rational numbers. The independent parser keeps numeric lexemes
distinct from quoted strings,accumulates power-of-ten integer numerators and
independently parses calendar positions. Both reconstruct normalized UTC-window
digests and every summary. They share publisher semantics and the written
normalization rule,not a physical weather truth. Raw source bytes are stored
once,with URL,API/database echo,response metadata and raw hash. Full normalized
hourly copies are deliberately omitted; normalization is reproduced offline.

## Why direct legacy simulation is refused

The legacy SolarScenario requires DNI,DHI,GHI and solar geometry. Reported
horizontal mean beam is not DNI. Dividing it by the sine of one reported sun
height silently replaces an interval-average radiative relationship with
point geometry,particularly near sunrise/sunset,and azimuth is absent here.
The reported sun height and flags remain source fields; no DNI or azimuth is
invented. A tilted-POA correction must not be applied twice either.

This intake therefore produces resource summaries only and explicitly refuses
legacy-simulator admission. A future versioned bridge must specify interval
geometry,optical conventions and domain handling before model execution. No
PV,DC,AC,net energy,coating,cooling or design comparison is run on these bytes.
Annual irradiation is resource energy per area,not annual electrical yield.

Original synthetic weather,designs,freezes,ledgers and negative numerical
history remain unchanged. The acquisition adds no calibrated module parameters,
measured reference output,untouched empirical holdout,human scientific review,
grid authority or hardware result. Source-export/fresh-install proofs remain
separate storage-gated operations.
