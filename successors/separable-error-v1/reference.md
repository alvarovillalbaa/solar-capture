# A global separability threshold for relative point boxes

This is an all-point algebraic diagnostic on the20already exposed laboratory
matrices, not a new calibration/qualification split. The earlier
[comparison](../iec-matrix-v1/reference.md), its360published rows and its failures
remain unchanged. We seek positive factors `A_G B_T` within relative eta of
every printed power P, simultaneously. No shape of either factor is imposed;
compatibility in this larger class does not admit the legacy DC model.

Divide all P by the printed P(1000,25) to keep graph quantities dimensionless.
This is a unit normalization, not an exact anchor constraint: the fitted anchor
can move by eta just like every other point. For0<=eta<1 put

```
l_GT=(1-eta)P_GT, u_GT=(1+eta)P_GT, Z_T=1/B_T.
A_G <= u_GT Z_T
Z_T <= A_G/l_GT.
```

Use one vertex per observed G and T, with upper edge T→G multiplier u and
lower edge G→T multiplier1/l. Taking logarithms converts these inequalities
to standard difference constraints. The feasibility/cycle theorem is described
in [MIT6.046J lecture11, pages5–6](https://ocw.mit.edu/courses/6-046j-design-and-analysis-of-algorithms-spring-2015/312f4a419009b58f8147b75975db4347_MIT6_046JS15_lec11.pdf).
This application is derived locally without a novelty claim. No logarithm or
floating-point optimization is needed in the implementation.

A directed cycle multiplies its inequalities into `1<=product multipliers`.
A product below1 is therefore a finite exact impossibility certificate.
Conversely, if no such cycle exists, adjoin a root with unit-multiplier edges
to all vertices. A minimum-product root path can be chosen simple, since
removing a cycle of product>=1 cannot worsen it. Positive shortest-path
potentials satisfy every edge. Multiplicative Bellman-Ford either constructs
those potentials or extracts a contradictory cycle using rational products.
The audit runs no optimizer: it checks supplied positive potentials against
every raw point, or checks the closed directed cycle and its exact product.

Box feasibility is monotone in eta. We start with infeasibility at0and a
registered feasible upper bound1/2and bisect60times; a zero-feasible case is
reported as exactly zero. The retained lower cycle and upper primal fit certify
the global minimum in the stored interval of width<=2^-60. At eta<=1/2all
point bounds stay strictly positive and finite. Gauge-fixing one node per
connected component bounds the others along source edges, so compactness and
continuity establish attainment of a minimum in this finite model. No individual
cycle or rectangle is presumed to be the global maximizer. The small numerical
bracket is arithmetic precision, not measurement uncertainty.

The relative denominator is the printed P, so these are boxes
`[(1-eta)P,(1+eta)P]`;they are not symmetric log-error boxes or errors relative
to the fitted value. The20matrices and all360points receive the same fixed
0/0.5/1/2.8percent authored sensitivity budgets. All reported coordinate gaps
remain missing; positive factors merely define an unconstrained mathematical
completion, not imputed measurements, supported extrapolation or annual yield.

## Why checking each rectangle separately is insufficient

At eta, one positive2x2rectangle with cross ratio R is feasible iff
`((1-eta)/(1+eta))² <= R <= ((1+eta)/(1-eta))²`. But the fits that attain
different rectangle allowances need not share factors.

Take the authored3x3power matrix

```
1    2    1/2
1/2  1    2
2    1/2  1
```

All nine2x2cross ratios lie between1/8and8, inside[1/9,9]at eta=1/2.
Nevertheless the six-edge cycle using three upper bounds onP=1/2and three
lower bounds onP=2has multiplier `[(1+eta)/(4(1-eta))]^3`. It is below1
for every eta<3/5. At3/5the constant fitted power4/5lies in every point box,
proving the exact global minimum3/5. The example is authored, not a source
module. It explains why the new proof checks all points jointly.

## Source uncertainty, correlations and interpretation

Every pinned source body repeats a footnote specifying Pm uncertainty±2.8%
for crystalline-silicon modules. The source supplies no inspected confidence
level, per-point deterministic coverage or correlation model here. Its presence
in a CIGS/CdTe/amorphous body does not extend that scope. Only the exact source
metadata labels Multi-crystalline silicon and Single-crystalline silicon enter
an unambiguous-note-scope view. The mixed HIT label remains unresolved. All
20budget tests remain authored boxes; none authenticates source uncertainty.
The original workbook, raw instrument trace and SAND2020-3877report have not
been independently reviewed in this successor. The report link failed to open
in this run; no inaccessible source was treated as read.

A feasible independent-point box establishes existence of corrections in that
box, not that the true errors have those values or satisfy physically correlated
constraints. Common multiplicative gain cancels every cycle ratio; so do
separate gains depending only on G or only on T. Such corrections alone cannot
repair an exactly nonseparable printed matrix. Positive row/column scaling also
leaves the minimum relative allowance invariant. These algebraic facts identify
neither physical instrument error nor a material mechanism.

All data were already exposed. Source attribution, module histories, corrected
coordinates, sweep/temperature caveats and unresolved dataset redistribution
rights retain the [parent limits](../iec-matrix-v1/README.md). The two frozen
parent source parsers differ; source IO,provenance,written graph reduction and
certificate schema are shared. Prior numerical proofs are accepted and pinned,
not rerun or called newly independent. No formal proof assistant or independent
physical/human scientific review is claimed. Native DC, weather/thermal/optical
APIs, physical separability, metrology coverage and annual yield remain unqualified.
