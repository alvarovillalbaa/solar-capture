# Direct POAmean bridge and paired cooling bounds

The new [frozen boundary](../../../../successors/poa-mean-bridge-v1/README.md)
accepts already-transposed30degree-south PVGIS/ERA5components for a declared
hourly-mean reconstruction. It preserves the original rawDNI/DHI/GHIAPI and
does not invent DNI,solar azimuth or subhourly illumination. Read the
[derivation](../../../../successors/poa-mean-bridge-v1/reference.md),
[corrected analysis](poa-bridge-analysis-v1.0.1.json) and
[verification receipt](poa-bridge-verification.json).

## Conditional result

All78,840source hours produce paired optical envelopes with zero domain
exclusions. Six site-years are strictly negative for cooled-minus-reference
net ACover the entire declared shared optical set. Madrid's three years
remain unresolved. No year establishes a positive annual cooling advantage.
These statements concern the authored model,not physical production.

The following kWhbounds are rounded outward to0.001kWh. Each year has8760hours.
Each arm uses the same10m2aperture,2000Wnominal rating and1600Winverter.
Cooling adds12W/m2/Kand15Wfan demand by assumption.

| Site | Year | Baseline net kWh | Cooled net kWh | Paired cooling gain kWh |
| --- | --- | --- | --- | --- |
| madrid | 2021 | [834.018, 3565.251] | [771.285, 3548.805] | [-63.062, 1.067] |
| madrid | 2022 | [816.940, 3500.000] | [754.015, 3482.834] | [-63.249, 0.735] |
| madrid | 2023 | [806.810, 3670.385] | [743.737, 3654.935] | [-63.445, 4.375] |
| hamburg | 2021 | [792.026, 2158.853] | [728.302, 2112.217] | [-63.769, -44.962] |
| hamburg | 2022 | [782.658, 2369.418] | [718.841, 2325.166] | [-63.891, -41.411] |
| hamburg | 2023 | [751.079, 2209.339] | [687.126, 2163.734] | [-64.022, -43.180] |
| athens | 2021 | [870.245, 3598.079] | [806.661, 3571.534] | [-63.784, -18.626] |
| athens | 2022 | [854.852, 3639.454] | [791.090, 3611.560] | [-63.957, -19.827] |
| athens | 2023 | [885.991, 3599.886] | [822.545, 3575.259] | [-63.586, -18.387] |

The paired column is computed using the same unknown hourly beam response
in both arms. It is not the difference of independently favorable arm bounds.
Both constant-lambda0andlambda1annual controls are negative in every year,
yet those two controls alone would not justify a negative Madrid conclusion.
The continuous optical envelope preserves interior gains created by clipping.
The unknown response is not a probability law,calibrated IAMor claim that
hourly extrema are jointly realizable by one physical module.

## Worked clipping and fan examples

For invented beam2000W/m2,diffuse/ground0,air25C,wind0,the effective input
is[0,2000]W/m2. At its endpoints,the paired gain is0and-15W. The
continuous paired certificate is[-15,76.513356]W:the maximum occurs near
the cooled arm's first clipping transition. Its exact input bracket is
[15735847197,15735847198]/2^24W/m2. The independent integer bisection
finds the same bracket as the primary integer discriminant construction.

At effective1000W/m2with the same air/wind,baseline temperature is1475/24C,
potential DC5125/3Wand gross/net AC1590.8W. Cooling gives1850/39C,
potential DC71000/39Wand clipped gross1600W,but its15Wfan leaves1585Wnet.
The resulting-5.8Wpaired gain retains the electrical cost despite lower
temperature and higher potential DC. At arbitrarily small positive light,
fan imports approach-15W;at zero light the fan is off. Neither effect is
floored away. The steady thermal law uses potential DCextraction even when
ACis clipped,as the source model does;it is not a calibrated clipping heat model.

## Source lineage and independent checks

The three registered queries acquired8,784,814raw bytes with three successful
GETs,no redirects,retries or replacement sources. Source files remain once,
unchanged. All UTCcentres,T2m,10mwind,sun height and reconstruction flags match
the exposed horizontal parent exactly. Reflected tilted POAis retained from
the source. There is no second transposition,ground reconstruction or module
optical correction hidden in the input boundary. Time-window meaning remains
explicitly documentation-derived where the source omits a time-variable entry.

The independent integer-pair implementation reconstructs all120summary/digest
groups,551,880numeric source fields,394,200lineage equalities and18unit
dimensions. It solves321,152equilibria and checks642,304exact linear residuals,
including2,896interior clipping brackets and97,818integer bisection steps.
It imports no primary model,source or study. It shares the written equations
and source semantics;this is not independent physics or a formal proof assistant.

There are32pre-outcome controls per runtime and four exact phase replays across
Python3.11/3.12. Twelve complete-report corruptions are refused. Nine artifact
and three dataset FNDenvelopes bind78,840exposed hour IDswith36tamper refusals.
The old native20units per runtime,254scheduled rows,18annual traces and17FND
envelopes pass;36incomplete pilot rows and10missing-week rows remain incomplete.
No old synthetic,thermal or resource outcome is overwritten.

## Retained failures and proof limits

The first display formatter mishandled negative thousandths. Its exact study,
audit and integer CSVs were unaffected. The original analysis/formatter and
[24failed display enclosures](poa-bridge-display-first-refusal.json) remain.
The versioned1.0.1postprocessor checks all45shown bounds against exact integers
and retains the scientific freeze unchanged. This correction is presentation
repair,not new scientific confirmation. The initial default-runtime FNDimport
also remains [recorded](poa-bridge-fnd-runtime-first-refusal.json);the existing
validator runtime succeeds without installation.

Hourly radiation,temperature and wind means are held constant by authored
reconstruction. The nonlinear averaging counterexample in the controls shows
why these bounds do not enclose actual subhourly electricity. They exclude
weather error,physical optical/thermal/electrical parameter uncertainty and
measured module/reference output. Three sites by three years are exposed
reanalysis projections,not nine independent climate replicates or a protected
empirical holdout. The source coefficients and cooling card remain invented.

Storage Guard still fails its reserve. No installation,source archive,large
build,database or fresh-install claim is made. Bounded source/evidence writes
stay within the registered16MiBcap. No recovered-laptop merge,hardware,
paid-provider call,publication or operating authority follows.

Next:identify the optical response and actual cooling/fan law against measured
module/reference data,and test within-hour variability before interpreting
these conditional annual enclosures as physical production. The broader
research goal remains active.
