# How much point correction restores simultaneous PV separability?

The [frozen successor](../../../../successors/separable-error-v1/README.md)
certifies a global minimum relative point-correction threshold for each of the
20 already exposed laboratory matrices. All 360 printed powers constrain one
simultaneous pair of positive irradiance and temperature factors per module.
The threshold ranges from [0.211243645, 0.211243646]% for mSi0188 to
[5.999437003, 5.999437004]% for CIGS39017. These are numerical enclosures of
printed-data algebra, not instrument uncertainty or confidence intervals.

With a fixed 1% independent-point allowance, 16 of 20 matrices admit a joint
separable fit. The four fixed authored budgets have these complete outcomes:

| Relative allowance | Modules | Compatible | Incompatible |
| --- | ---: | ---: | ---: |
| 0 | 20 | 0 | 20 |
| 1/200 | 20 | 8 | 12 |
| 1/100 | 20 | 16 | 4 |
| 7/250 | 20 | 19 | 1 |

The condition is `(1-eta)P(G,T) <= A(G)B(T) <= (1+eta)P(G,T)` at every
published point. Relative error uses the printed power as denominator. Both
factors are arbitrary positive values at the observed axes: no linear
temperature law or prescribed irradiance curve is imposed. This larger class
contains the positive separable legacy point response, but compatibility here
does not qualify that response. No prediction is scored on a withheld point.
All-point diagnostic fitting does not become independent validation merely
because it has an exact optimum.

Each row below retains a globally infeasible lower allowance and a globally
feasible upper allowance, separated by at most 2^-60 in relative units. Percent
displays round outward to nine decimal places. The lower cycle supplies a
finite impossibility certificate; positive upper potentials provide one common
fit for every source point. The reference power P(1000,25) is only a unit
normalization: the fitted anchor can move within its box too.

| Source module | Minimum relative correction % | Lower-cycle edges | Individually feasible rectangles at lower |
| --- | --- | ---: | ---: |
| CIGS1-001 | [1.143248473, 1.143248474] | 4 | 22/23 |
| CIGS39013 | [1.013641521, 1.013641522] | 4 | 22/23 |
| CIGS39017 | [5.999437003, 5.999437004] | 4 | 22/23 |
| CIGS8-001 | [2.791765529, 2.791765530] | 4 | 22/23 |
| CdTe75638 | [0.463100494, 0.463100495] | 4 | 22/23 |
| CdTe75669 | [0.353982541, 0.353982542] | 6 | 23/23 |
| HIT05662 | [0.624713358, 0.624713359] | 4 | 22/23 |
| HIT05667 | [0.366412951, 0.366412952] | 4 | 22/23 |
| aSiTandem72-46 | [0.571589250, 0.571589251] | 4 | 22/23 |
| aSiTandem90-31 | [0.786128461, 0.786128462] | 4 | 22/23 |
| aSiTriple28324 | [0.875657036, 0.875657037] | 4 | 22/23 |
| aSiTriple28325 | [0.949071975, 0.949071976] | 4 | 22/23 |
| mSi0166 | [0.504302908, 0.504302909] | 4 | 22/23 |
| mSi0188 | [0.211243645, 0.211243646] | 4 | 22/23 |
| mSi0247 | [0.325879840, 0.325879841] | 4 | 22/23 |
| mSi0251 | [0.311833245, 0.311833246] | 4 | 22/23 |
| mSi460A8 | [0.687831583, 0.687831584] | 4 | 22/23 |
| mSi460BB | [0.379690830, 0.379690831] | 4 | 22/23 |
| xSi11246 | [0.697055086, 0.697055087] | 6 | 23/23 |
| xSi12922 | [0.352759426, 0.352759427] | 4 | 22/23 |

The last column is a **posthoc descriptive diagnostic** of all 23 complete
2x2 rectangles per matrix at its already frozen lower allowance. It changes
no fit, budget or registered outcome. For CdTe75669 and xSi11246, all 23
rectangles are individually feasible there while a six-edge cycle makes the
whole matrix infeasible. Consequently, checking all available rectangles
separately would miss these two joint obstructions. The other 18 lower witnesses
are four-edge cycles. All 460 rectangle checks remain in the table; no missing
Cartesian cell is filled as a measurement.

An independently checked authored 3x3 control makes the distinction explicit:
its nine rectangles all pass individually at eta=1/2, yet the joint matrix fails.
A six-cycle multiplier is `[(1+eta)/(4(1-eta))]^3`; a constant 4/5 fit at eta=3/5
proves its exact global threshold. This is a mathematical example, not one of
the 20 source modules or a physical observation.

## What the uncertainty comparison does and does not say

The source footnote specifies Pm uncertainty of ±2.8% **for crystalline silicon**.
The successor has not authenticated a confidence level, simultaneous
deterministic coverage or correlation model. The 2.8% row above is an authored
independent-point box for all 20 matrices; it does not extend the source
uncertainty claim to other technologies.

Eight source labels explicitly say Multi-crystalline silicon or
Single-crystalline silicon; all eight admit a separable fit within 1%, hence
within the authored 2.8% box. The two mixed amorphous/crystalline HIT labels
retain unresolved scope. The other ten labels receive no crystalline-footnote
admission. Source technology words are metadata, not verified material identity
or a basis for material ranking.

CIGS39017 is the only matrix incompatible with the authored 2.8% box. Its
unchanged source notes flag forward-only I–V sweeping at 15°C, possible
underestimation in high-capacitance modules, transient warming and prior
conditioning/deployment. The new threshold does not distinguish model error,
physical nonseparability, measurement/correction error or specimen history.
No point was removed or given a larger allowance after seeing the result.

Independent-point compatibility is existence of a correction vector; it does
not show that physically correlated errors could realize it. A common gain,
or gains depending only on irradiance or only on temperature, preserves cycle
ratios and cannot repair exact printed nonseparability by itself. The global
relative threshold is invariant to these positive axis scalings. None of this
identifies an actual instrument error. The original workbooks, raw I–V traces,
calibration correlations and independent physical review remain missing. The
SAND2020-3877 report link failed to open in this run and was not used as read
metrology evidence.

## Reproduction, evidence and next question

The standard difference-constraints theorem is documented in
[MIT 6.046J lecture 11, pages 5–6](https://ocw.mit.edu/courses/6-046j-design-and-analysis-of-algorithms-spring-2015/312f4a419009b58f8147b75975db4347_MIT6_046JS15_lec11.pdf).
The [local derivation](../../../../successors/separable-error-v1/reference.md)
reduces relative point boxes to exact rational multiplicative edges. Positive
potentials certify feasibility, while a cycle multiplier below one certifies
impossibility. No numerical logarithms or external optimizer are used.

New independent audit arithmetic checks 1,134 primal point inequalities and
238 cycle edges, all 20 global minimum brackets and all 80 budget certificates.
It reparses all 360 powers with the frozen parent's separate Decimal CSV parser
and imports no new optimizer/model. Source IO/provenance, written reduction and
certificate format are shared; prior numerical proofs are accepted and pinned,
not rerun or called newly independent. No formal proof assistant or independent
human scientific review is claimed.

Twenty authored controls pass on each runtime, including the exact global
counterexample, gain invariance, missing/disconnected graph support, threshold
equality and forged primal/cycle refusal. Four exact phase replays pass on
Python 3.11.16 and 3.12.14. Twelve whole-report corruptions are refused. Five
derived FND artifacts refuse 15 structured hash/producer/unit changes; those
identity checks do not authenticate scientific or physical claims. Native 20
unit tests pass on each runtime; the original synthetic study was not rerun.

The complete tables retain [20 module brackets](separable-error-modules.csv),
[80 budgets](separable-error-budgets.csv), [360 upper-fit points](separable-error-feasible-points.csv),
[238 cycle edges](separable-error-cycles.csv) and [460 rectangles](separable-error-rectangles.csv):
1,158 rows, including all negative outcomes. The
[analysis](separable-error-analysis.json) and [owner receipt](separable-error-verification.json)
bind exact values, outward displays, runtime observations and preservation.

All 23 original Git bodies, attribution to NREL/Sandia/CFV Solar and Anton
Driesse/PV Performance Labs, corrections, histories and unresolved dataset
redistribution rights retain the parent limits. No source body was acquired,
copied or externally redistributed. No environment, dependency or native DC API
was changed; source export and fresh installation remain storage-gated.
Recovered-laptop data remain unmerged pending provenance reconciliation.

The next useful question is whether a source-supported **correlated** error
model still permits these joint fits, followed by a separately registered
response-model comparison. Neither physical separability, module/material
superiority, annual yield nor operating authority follows from this diagnostic.
