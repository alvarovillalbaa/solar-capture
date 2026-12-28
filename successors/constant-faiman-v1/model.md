# Uniform compatibility of a constant Faiman reference

For each unchanged eligible source row define d=Tbom-Ta,G>=0,w>=0. Under the
parent's conditional C,W/m²,m/s interpretation, the reference rise is

    r=G/(u0+u1*w), u0>0, u1>=0.

The new exploratory objective is inf over that entire parameter domain of
max_i |r_i-d_i|. This is descriptive compatibility of an exposed sample and
reference family,not identification of physical module parameters. It is not
the parent's RMSE criterion. All3372source rows remain,including226refusals;
no daylight filter,outlier removal,clock adjustment or new quality assumption.

At a fixed nonnegative allowance delta, set L=d-delta,U=d+delta. For G>0,
the inequalities |r-d|<=delta are equivalent to

    U>0,
    u0+w*u1 >= G/U,
    u0+w*u1 <= G/L  if L>0.

If U<=0,strictly positive r immediately refutes finite positive parameters.
When G=0,require |d|<=delta. That case must not be divided by G or U.
Consequently each sublevel is an intersection of rational half-planes and
the strict positive-u0 half-plane. A closed polygon is solved first;it is
admissible only if at least one of its vertices has u0>0. A dual proving
u0<=0 refutes the strict domain even if its closed relaxation is nonempty.

No finite coefficient box is invented. The smaller exact max residual of the
two old fixed cards supplies a finite positive witness delta_hi. One source
row with G>0,w>0,d>delta_hi implies,for every admissible pair below that error,

    u0+w*u1 <= B=G/(d-delta_hi),
    0<=u0<=B, 0<=u1<=B/w.

These derived axis bounds are necessary,not parameter priors. If such a row
is absent,the registered implementation refuses to claim a global finite-box
search. It does not substitute arbitrary physical limits. Its provenance is
checked again in the independent certificate reader.

The exact clipper preserves closed boundary cases and active source constraints.
An empty polygon yields up to three nonnegative rational weights lambda_j on
its constraints a_j*u0+b_j*u1<=c_j such that

    sum lambda_j*a_j = sum lambda_j*b_j = 0,
    sum lambda_j*c_j < 0.

Multiplying any feasible inequalities would then give 0<0. This is a direct
Farkas certificate,not reliance on a solver status. Derived search-box bounds
are legitimate certificate terms because their source implication above is
proved for every tested delta<=delta_hi. A boundary-only dual instead has
weighted normal (1,0) and rhs<=0,contradicting strict u0>0.

Bisection starts at0and delta_hi. Every rejected lower value has a checked
row/dual certificate;every upper value has a finite positive pair checked
against ALL3146eligible source rows. Stop at width<=1e-9K,with64iterations
maximum. The result brackets the global infimum. It does not assert attainment
or a unique best pair. If zero error has a finite witness,the infimum is0by
nonnegativity. Registered0/1/3/5/10Kscreens are authored diagnostics,not
instrument tolerances,confidence levels or empirical acceptance gates.

The numerical auditor imports no primary source parser,clipper or search.
It independently parses every raw numeric slot via Decimal-to-integer ratios,
rebuilds source admission,checks every scalar primal residual and reconstructs
each dual coefficient from its cited source row. It also checks all bisection
updates and exact final-row output. Fraction arithmetic and the written theory
are shared;this is not a proof assistant or independent physical replication.

The source backside readout remains separate from active-cell temperature.
Conventional units,nearby-tower wind,clock/window semantics,serial mapping,
sensor quality,joint metrology and independent rights/source review remain
unresolved. A model-class mismatch cannot distinguish transient physics,
sensor/synchronization defects,conditional-unit errors or an inadequate
steady formula. An optimized pair receives no native/EN03admission.
