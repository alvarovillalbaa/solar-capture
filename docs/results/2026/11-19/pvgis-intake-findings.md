# Public ERA5 weather resources acquired and audited

EN-01 now retains public PVGIS5.3/ERA5 resource bytes for Madrid,Hamburg and
Athens over2021-2023:three years per location,nine site-years and78,840hourly
windows. The corrected version1.0.2passes exact rational and independent
integer accounting. This adds external reanalysis-derived weather; it does not
establish measured photovoltaic accuracy,electrical yield or cooling feasibility.

The [original registered requests](../../../../successors/pvgis-weather-intake-v1/requests.json)
fix coordinates,years,API/database,horizontal plane and disabled horizon/PV
calculation. The [original protocol](../../../../successors/pvgis-weather-intake-v1/protocol.json)
and code were frozen before source-body acquisition. Version1.0.0's first
intake remains incomplete. The [successor deviation](../../../../successors/pvgis-weather-intake-v1.0.2/deviation.json)
and [corrected protocol](../../../../successors/pvgis-weather-intake-v1.0.2/protocol.json)
were frozen before the Madrid recovery and corrected complete intake. Two
source bodies were already exposed; this is a correction,not independent
confirmation or a protected empirical holdout.

## What the source contains

The [JRC API documentation](https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis/using-pvgis-5/api-non-interactive-service_en)
provides the versioned seriescalc service. The
[manual,section9.3](https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis/using-pvgis-5/pvgis-5-user-manual_en)
identifies ERA5 as reanalysis and its resource values as hourly means centred
atHH:30. UTC and field units follow the
[hourly output documentation](https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis/using-pvgis-5/pvgis-5-tools/hourly-radiation_en).
The raw response does not echo a time-unit variable; the corrected summaries
explicitly label UTC as documentation-derived,not returned metadata.

The retained columns are direct,diffuse and reflected horizontal irradiance
inW/m2,air temperature at2m inCelsius,wind speed at10m inm/s,reported sun
height and the Int reconstruction indicator. Each centre is converted to an
explicit one-hour half-open UTC window by subtracting30minutes. All three
calendars are complete and ordered,without gaps,duplicates,DST shifts or
imputation. All78,840Int values are numeric0.0 in the raw source and normalize
exactly to integer0; this flag value is not proof that reanalysis is measured
weather truth or a general quality guarantee.

There are108complete calendar months. The reflected component is zero on
the requested horizontal plane. Global horizontal irradiation below is the
exact sum/integral of reported components,not an independent radiation-closure
measurement. All periods contain8,760hours. The displayed enclosures are
outward decimal rounding of arithmetic totals,not physical uncertainty bounds.

| Location | Year | Hours | Horizontal resource irradiation kWh/m2 |
| --- | --- | --- | --- |
| madrid | 2021 | 8760 | [1756.527, 1756.528] |
| madrid | 2022 | 8760 | [1753.529, 1753.530] |
| madrid | 2023 | 8760 | [1804.201, 1804.202] |
| hamburg | 2021 | 8760 | [1022.294, 1022.295] |
| hamburg | 2022 | 8760 | [1097.294, 1097.295] |
| hamburg | 2023 | 8760 | [1055.949, 1055.950] |
| athens | 2021 | 8760 | [1799.067, 1799.068] |
| athens | 2022 | 8760 | [1811.454, 1811.455] |
| athens | 2023 | 8760 | [1775.200, 1775.201] |

The [annual](pvgis-intake-years.csv), [monthly](pvgis-intake-months.csv) and
[source](pvgis-intake-sources.csv) tables retain exact rational totals,weather
means/extrema,flags,UTC bounds and source/normalized digests. The
[analysis](pvgis-intake-analysis.json) binds the tables. Irradiation is incoming
resource energy per area,not module DC,net AC or an annual electrical-yield result.
Sites and years share ERA5/PVGIS lineage; they are not treated as independent
population trials or proof of climate transfer.

## Preserved first refusal and versioned correction

The first Python HEAD probe failed DNS. A separately frozen
[transport adapter](../../../../successors/pvgis-curl-transport-v1.0.1/README.md)
retains the original client/freeze. Its first direct curl attempt for Madrid
also failed DNS,while the managed command form acquired complete Hamburg and
Athens bodies. A preceding zsh command-expansion refusal occurred before curl
launched and is recorded separately; it is not counted as a data GET.

The [first acquisition](../../../../successors/pvgis-weather-intake-v1/results/acquisition.json)
retains all three slots and the empty failed-body hash. The
[first intake](../../../../successors/pvgis-weather-intake-v1/results/study.json)
retains three refusals:the unacquired Madrid body and the absent time-variable
metadata in both acquired bodies. It has zero accepted site-years and remains
INCOMPLETE. Schema inspection also identified numeric0.0flag serialization,
which the original integer-token-only rule did not support.

Version1.0.2creates an explicit in-memory publisher-schema view:known documented
UTC for the pinned ERA5 hourly means,and only exact numeric0or1flags. It rejects
contrary timezone declarations,booleans,quoted numbers,fractional flags and
other databases. Raw source values and bytes are never rewritten. The independent
projection parses numeric lexemes separately and uses its own token serializer.

One separately registered Madrid recovery succeeds. Cumulative data requests
are four GETattempts,three successful and one retained DNSfailure,with zero
automatic retries. Successful Hamburg/Athens sources are referenced without
refetching or copying. The
[corrected acquisition](../../../../successors/pvgis-weather-intake-v1.0.2/results/acquisition.json)
binds8,717,565unique successful source bytes. Adapter timestamps mark receipt
recording;they are not precision request-timing measurements. Both task-owned
transfer directories and temporary response headers,including cookies,were
removed after terminal transfer recording.

## Numerical and contract evidence

The [corrected intake](../../../../successors/pvgis-weather-intake-v1.0.2/results/study.json)
retains all nine site-years and the
[independent audit](../../../../successors/pvgis-weather-intake-v1.0.2/results/audit.json)
checks78,840UTCwindows,473,040exact numeric weather/radiation fields,
78,840numeric reconstruction flags,18source unit dimensions and120summary
groups/normalized digests. Primary arithmetic uses exact rational decimals;
the audit independently accumulates scaled integers and parses calendar positions.
Both share the publisher semantics and declared normalization rule,not an
independent physical weather model. No response is requested during replay.

Thirty-two original development controls and twelve corrective controls pass
per Python3.11/3.12runtime. The first development fixture syntax refusal remains
recorded. Four complete corrected phase replays are byte-exact. Twelve specific
complete-report corruptions are refused. Nine FND artifact envelopes and three
dataset manifests validate;their78,840hour identifiers retain explicit exposed
year groups. Thirty-six payload/path/schema/rights corruptions are refused.

Native verification preserves20unit controls per runtime and reproduces all
254old scheduled rows,including36incomplete pilot and10missing-week rows.
Eighteen original annual traces have independent integration discrepancy0;
seventeen old FND envelopes,CLI and table/figure checks pass. None of these
synthetic results is reclassified as external-weather or measured validation.
The [owner receipt](pvgis-intake-verification.json) and
[workspace receipt](../../../../../docs/results/2026/11-19/pvgis-intake-verification.json)
bind preservation,runtime and presentation checks across24repositories.

## Rights,boundary and remaining work

The [PVGIS usage conditions](https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis/general-information/usage-conditions-data-protection_en)
permit reuse and request source acknowledgment. Attribution:Photovoltaic
Geographic Information System (PVGIS) of the European Commission Joint Research
Centre. [PVGIS main source](https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis_en).
The manifests record publisher-specific permission,not inferred SPDX licensing
or public-domain status. No external publication or Git change is performed.

Direct legacy simulation remains refused. Mean horizontal beam is not DNI,
and solar azimuth/interval radiative geometry are not supplied here. The legacy
model has different input/optical conventions;no point-altitude division or
second POA correction is silently introduced. A versioned bridge must establish
those semantics and audit applicability before any model evaluation.

Storage Guard fails at start (11.7GiB free versus34.0GiB required). This work
uses only bounded source bytes and compact evidence within16MiB,with no new
environment,dependency,database,large build,source-tree copy or hardware.
The explicit one-request recovery amends only the data-GET budget from3to4;
the source-byte/storage cap stays fixed. Fresh gitless export/installation
remains pending and is not inferred from current-source replay.

Measured module/reference output,physical optical/thermal/electrical parameters,
cooling cost and sensor mapping remain unvalidated. No new primary measurement,
PV-model run on these bytes,annual electrical gain,protected empirical holdout,
human scientific acceptance or operating authority is established. Original
failures,negative results and recovered-laptop merge status remain unchanged.
The broader research objective stays active.
