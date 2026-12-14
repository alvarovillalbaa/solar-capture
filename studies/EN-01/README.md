# EN-01 · Does a darker panel export more electricity?

**Extra absorption alone reduced output** in this model. In Madrid in 2023 the assumed dark surface absorbed another 133.75 kWh/m² compared with the reference glass. Under the same electrical response it reached a higher temperature and exported 2.11 kWh/m² less. A different hypothetical surface that rejected more non-converting energy while retaining better electrical and angular response delivered the highest mean development yield.

| Madrid 2023, nominal | Absorbed kWh/m² | Maximum °C | Net AC kWh/m² |
| --- | ---: | ---: | ---: |
| Reference glass | 1,504.72 | 65.59 | 296.23 |
| Dark surface | 1,638.48 | 69.02 | 294.11 |
| Lower reflection | 1,625.65 | 67.32 | 317.40 |
| Selective surface | 1,348.95 | 60.37 | 321.60 |
| Lower reflection with fan | 1,625.65 | 57.72 | 315.64 |
| Reference with passive cooling | 1,504.72 | 56.52 | 300.82 |

The selective card increased modeled net AC by **8.17–9.51%** over glass in the five transfer site-years, including all three Athens years. All five cleared the registered 3% threshold. The range narrowed to 6.64–9.07% with heavier soiling and a tighter inverter limit. None of the fifteen transfer comparisons across three constraint settings gave the same winner for absorption and net AC.

The selective and low-reflection cards assume 20.8% electrical efficiency at reference conditions, versus 20% for glass. Their difference at equal rating isolates modeled heat rejection. In Madrid that difference accounts for only 4.20 of the 25.37 kWh/m² gain over glass. A spectral coating with those properties has yet to be demonstrated. Measuring angular spectral transmission, electrical response and temperature simultaneously is the next experiment.

## Inputs and comparison

The weather comes from the [European Commission Joint Research Centre's Photovoltaic Geographic Information System](https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis_en), API 5.3, PVGIS-ERA5, hourly 2021–23. The three horizontal free-standing locations are Athens (37.984, 23.728), Hamburg (53.551, 9.994) and Madrid (40.417, −3.704). The archive represents reanalysis. It has been used in earlier work. The development years were 2021–22 in Madrid and Hamburg. The remaining five site-years test transfer for this design choice without providing independent measurements.

The [projector](prepare.py) verifies the archived source hashes, timestamps and zero ground terms. Each of the 78,840 rows in `weather.csv.gz` carries a site-year, horizontal beam and diffuse W/m², solar altitude in degrees, air °C and wind m/s in hourly UTC order. When the original EN-01 archives are present, run `python3.12 -B prepare.py` to recheck the projection. See [PVGIS hourly documentation](https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis/using-pvgis-5/pvgis-5-tools/hourly-radiation_en).

The model follows the existing [EN-01 yield boundary](../../docs/references/model.md). An [angular modifier](https://pvpmc.sandia.gov/modeling-guide/1-weather-design-inputs/shading-soiling-and-reflection-losses/incident-angle-reflection-losses/) uses the hourly solar altitude as a proxy on a horizontal aperture. Intensity and temperature within each hour are approximated as constant. The electrical response uses the legacy 125 W/m² breakpoint. A steady heat balance couples generation to temperature. Wiring, conversion, clipping and cooling draw reduce net export. An independent fixed-point calculation checks the temperature solution, and a reconstructed energy ledger checks every hourly case.

No measured optical spectrum, tilt optimization, degradation, thermal inertia, availability losses or independent panel validation is included. The selective surface is a sensitivity test of an assumed optical and electrical combination.

## Reproduction

Run `python3.12 -B run.py --verify` in this directory. It checks [frozen inputs](freeze.json), recomputes the [registered study](protocol.json) offline, runs the checks and requires byte-identical [results](result.json). The local freeze records identity without independent preregistration. A changed model or cohort needs a successor version.
