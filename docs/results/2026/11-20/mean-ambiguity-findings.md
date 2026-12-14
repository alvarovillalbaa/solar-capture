# What the same hourly effective mean does not identify

The [protocol](../../../../successors/mean-ambiguity-v1/protocol.json) and
[derivation](../../../../successors/mean-ambiguity-v1/reference.md) retain the
same78,840accepted POAhours,nine site-years and two equipment cards. In each
hour,air and wind remain fixed while the effective scalar signal varies within
its declared model domain and preserves its effective mean. This relaxed
moment class is not a component-resolved weather reconstruction or a physical
subhourly PV envelope. Thermal equilibrium is instantaneous and fan switching
has no startup or dwell cost.

## Constructive failure of mean-only sign identification

All **18 annual optical-endpoint comparisons** have a negative cooling gain
for the constant profile and a positive gain for a registered common pulse
profile with **the same effective mean in every hour**. Both arms receive
the same signal,with unchanged optics and equipment within each comparison.
Examples at the full-beam endpoint in2021,with bounds rounded outward:

| Site | Constant-profile gain lower,kWh | Upper | Same-mean pulse gain lower,kWh | Upper |
| --- | ---: | ---: | ---: | ---: |
| Madrid | -16.446329 | -16.446324 | 54.775818 | 54.775824 |
| Hamburg | -46.636014 | -46.636009 | 16.956781 | 16.956786 |
| Athens | -26.544913 | -26.544908 | 30.428046 | 30.428052 |

The constant controls reproduce every one of the parent's18annual endpoint
gain intervals exactly. Its six negative site-year mean-reconstruction bounds
and Madrid's three unresolved bounds remain valid in that original class.
The new witness expands the within-hour signal class;it does not correct or
invalidate the frozen arithmetic. It demonstrates that those means alone do
not identify the cooling sign in this memoryless response model.

The sign change is **not physical cooling-benefit evidence**. The pulse may
require unqualified thermal equilibration and fan switching,and the scalar
signal need not preserve all incident component moments or their correlations.
No new weather,measured module,real controller,transient trajectory,independent
holdout or operating authority is supplied.

## Moment-energy bounds with retained primal/dual gaps

All **157,680 arm/hour views** receive lower convex and upper concave
certificates with feasible mean-matching witnesses. Across18annual arm views,
every minimum/maximum bracket meets the registered1Whgap target;the largest
observed bracket gap is below **0.0048Wh/year**. These are numerical gaps,
not physical uncertainty. Gaps use the exact integer microWh bounds;further
outward rounding of printed kWh endpoints can widen their displayed separation.
One joint optics/forcing example is:

| Madrid2021 arm | Infimum lower,kWh | Infimum upper | Supremum lower,kWh | Supremum upper |
| --- | ---: | ---: | ---: | ---: |
| Baseline | 353.551291 | 353.551297 | 3599.659257 | 3599.659262 |
| Cooling | 287.509462 | 287.509468 | 3596.423176 | 3596.423181 |

This wide range includes both relaxed optical means and within-hour signals;
it is not attributed to aggregation alone. The paired sign witnesses above
hold each effective mean fixed and therefore isolate that distinct question.
Marginal-difference gain outer bounds are retained but are not sharp joint
gain optima. At a zero lower optical mean with positive upper mean,the cooled
infimum can be an unattained -15Wfan limit;forced zero hours remain exactly
zero. Signed imports and finite positive-epsilon witnesses are preserved.

The [energy table](mean-ambiguity-energy.csv) and
[paired-gain table](mean-ambiguity-gain.csv) retain all240period/arm rows and
240period/endpoint rows,including every month,year and site total. The
[analysis](mean-ambiguity-analysis.json) gives all18annual brackets and18sign
contrasts. The [first study](../../../../successors/mean-ambiguity-v1/results/study.json)
and [separate audit](../../../../successors/mean-ambiguity-v1/results/audit.json)
bind the exact source cards and streamed hourly certificate digests.

The [compact root payload](../../../../successors/mean-ambiguity-v1/results/roots.json.gz)
retains one entry per source hour:39,183forced-zero entries and39,657illuminated
entries,with79,314lower-contact brackets and39,657clipping supports. It occupies
3,686,681logical JSON bytes;container identity and logical replay are separate.
The independent checker verifies79,314convex minorants,79,314concave majorants,
158,628nonzero-hour mean-preserving arm profiles,1,692,534exact2x2balance
equations,551,880source numeric fields and394,200weather/time equalities.
Frozen manifests,written theory,Fraction primitives and the integer
accumulator/serializer are shared. No formal proof checker or independent
physical validation is claimed.

Thirty source-free controls pass per interpreter,followed by four exact new
phase replays and four parent phase replays. Twelve complete report/root
forgeries and18FNDtamper cases are rejected;six derived artifact envelopes
claim no new dataset. Native checks retain20unit controls per runtime,
254scheduled rows,18independently integrated annual traces,17FNDenvelopes and
exact CLI/table/figure reproduction. The
[owner receipt](mean-ambiguity-verification.json) and
[workspace receipt](../../../../../docs/results/2026/11-20/mean-ambiguity-verification.json)
bind all current checks and preservation of the earlier portfolio.

All old sources,failures,IECmatrix results,synthetic studies and transient
model findings remain. Actual subhourly electricity,weather errors,thermal
time constants,fan startup/dwell/power behavior,optical calibration and
physical component identification are still unverified. Those joint measured
observations are the next evidence boundary before a realizable cooling or
energy-orchestration claim. Source export/fresh installation stay storage-gated.
No source acquisition,hardware,publication,recovered-laptop merge or operating
authority occurred.
