# Joint hourly means leave a sharp steady-temperature ambiguity

The [successor](../../../../successors/joint-wind-envelope-v1/README.md)
retains all78,840accepted resource hours and derives sharp attained model means
when within-hour irradiance and wind may vary jointly. The separate
[Faiman reference](https://pvpmc.sandia.gov/modeling-guide/2-dc-module-iv/module-temperature/faiman-module-temperature-model/)
is `Tm=Ta+G/(25+6.84W)`. Its published coefficients came from other modules;
they are not calibrated to these sites or to the reported10mwind coordinate.
This does not modify or enclose the old coupled PV,finite-capacity or radiative
models. It supplies no physical temperature uncertainty interval.

The [derivation](../../../../successors/joint-wind-envelope-v1/reference.md)
allows every joint law on authored supports G0..2000W/m² and W0..60m/s,holding
both reported means fixed. It reduces irradiation to0/2000and allocates wind
inside/outside the active fraction. Exact reciprocal convexity gives both
extrema,with two or three positive atoms attaining them. Affine duals certify
the entire joint rectangle;the audit checks their quadratic gaps over the full
wind interval. No independence,rate,dwell,weather smoothness or thermal memory
is assumed. The finite profiles are hypothetical weather witnesses.

Every source hour lies inside the declared mean support. Of78,840hours,
39,183have zero mean irradiance and22more have positive irradiance with zero
mean wind. Their model mean is unique. The other39,635hours admit distinct
mean temperatures despite exactly the same hourly irradiance/wind/ambient means.
All source flags remain0as recorded;that is not a new metrology/quality audit.

The three authored tolerances around the constant-mean reference give:

| Tolerance | Every admitted profile within budget | Refuted by an attained profile |
| --- | ---: | ---: |
| 0K | 39,205 | 39,635 |
| 1K | 44,503 | 34,337 |
| 5K | 56,560 | 22,280 |

These236,520hour/budget roles are deterministic model statements,not independent
physical trials or observed model errors. A refutation constructs an allowed
joint profile whose temperature mean differs by more than the tolerance. It
does not establish that historical weather followed that profile.

Across all three sites and all hours,the sharp group-average lower and upper
temperatures have the following outward computational enclosures:

| Quantity | Lower | Upper |
| --- | ---: | ---: |
| Minimum group-average model temperature,°C | 17.595735 | 17.595736 |
| Constant-mean reference group average,°C | 19.725597 | 19.725598 |
| Maximum group-average model temperature,°C | 23.071174 | 23.071175 |
| Width between sharp group-average extrema,K | 5.475438 | 5.475439 |

Each121group mean accumulates exact per-hour floor/ceil integers at1e-9K,
avoiding huge rational sum denominators. These are rounding enclosures of model
quantities,not physical or measurement uncertainty. Independent hourly
extremizers can be concatenated in this memoryless class. No annual electricity
or cooling benefit follows from these temperature averages.

The widest hour is Athens,source midpoint2022-05-20T10:30UTC. Its means are
1000.35W/m²,8.83m/s and21.24°C. The model-temperature mean can range from
28.103364to61.254000°C(outward),while holding both means constant gives
[32.954084,32.954085]°C. The exact width is enclosed by[33.150635,33.150636]K.
For the lower extremum,the active irradiation fraction20007/40000has wind
353200/20007m/s and the remaining dark fraction has zero wind. For the upper,
the same active fraction has zero wind and the dark fraction has wind
353200/19993m/s. Both retain the same two means and support. The widest
constant-reference upper gap is[28.299915,28.299916]K;the widest lower gap is
[7.213453,7.213454]K at Madrid,2021-09-20T13:30UTC. These are model witnesses,
not reconstructed weather or observed panel-temperature excursions.

The [complete outward hourly table](../../../../successors/joint-wind-envelope-v1/results/hours.csv.gz)
retains78,840rows/709,560cells. The [121groups](joint-wind-groups.csv),
[363group/budget views](joint-wind-budgets.csv), [230critical cases](joint-wind-critical.csv)
and [920critical profile atoms](joint-wind-profiles.csv) add1,634rows/13,592cells.
All exact hourly primal/dual certificates are stream-hashed;critical cases
retain full rational proofs. No large duplicate certificate or source tree is
copied. Ties keep the first entry in the frozen site-then-UTC iteration.

The separate audit reconstructs every source number/calendar/lineage,157,680
global affine duals and157,680attaining profiles. It imports neither primary
model nor source parser. Strict I/O,manifests,Fraction,theory and integer summary
bookkeeping are shared explicitly;pure frozen reconstruction is memoized within
a process after the first full audit,with source hashes rechecked. This is not
an independent physics model or a formal proof checker.

A standalone reader imports neither solver nor summary class. It uses different
closed forms(maximum of two lower cards/minimum of two affine upper cards),
rebuilds month sums before merging other groups,and reconciles all80,474CSVrows/
723,152cells. Twenty-four analytic controls pass on each Python3.11/3.12runtime;
study and audit each replay exactly on both. Eight complete-report and four
whole-table corruptions are refused. Eight derived FNDartifacts have24generic
and three transitive source/table tamper refusals. The
[owner receipt](joint-wind-verification.json) records preservation and limits.

Native checks retain20unit fixtures per runtime,254scheduled rows,18independently
integrated annual traces and17old FNDenvelopes,with zero integration discrepancy.
The first native verifier invocation failed because the owner root was absent
from PYTHONPATH. Its failed receipt is preserved;a separately recorded corrected
invocation adds that path without changing old source files or rerunning already
passed standalone checks. Old incomplete weather slots and all scientific
outcomes/failures remain unchanged.

The [official measured-data index](https://pvpmc.sandia.gov/datasets/iea-pvps-task-13-module-validation-dataset/)
advertises a five-minute outdoor dataset with module temperature,irradiance,
ambient temperature and wind. The [source review](../../../../successors/joint-wind-envelope-v1/source-review.json)
records cache/DNSdownload failures;no CSVbody or measured values were acquired.
Rights,sensor/module/time mapping,compatible wind-height coefficients,metrology
and independent held-out measurements remain pending. The new model envelope
does not substitute for that unavailable empirical comparison.

All original resource bodies,protocols,failed versions,thermal chronology,
IECmatrix comparisons,legacy APIand cooling findings remain unchanged. Storage
Guard recorded6.3GiB free against34GiB required. New evidence is bounded below
8MiB;no dependencies,environments,large builds,hardware,publication or
recovered-laptop merge were made. Source export/fresh installation,physical
validation and EN03consumer admission remain pending. The portfolio stays active.

External scientific identities:

- Freeze: `e5739d7fd94c8fdb6ac38f16995453280e7c86017586d25dad11225d7d2df338`
- Study: `3cd1371bf1f994cf16d499f4199974b818480c0eed14fb56b812847e910b72b5`
- Audit: `d62fdc04ae0fecb0326f23a4ed1a195a9db1e1acbd93dff36ee5cb738d7a70e1`
- Canonical hourly CSV: `8446c7ddd2525f1b5014c34f150cd4dfd5143ab7d9faff53446be2ce5f7a7c5d`
