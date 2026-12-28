# Forward-block evaluation of PV thermal memory

The [July PV memory study](../pv-memory-v1/reference.md) fitted each
forcing alignment to the same module-month. To check whether the gains
carry forward in time, fit with links ending before July 8, 15 and 22,
and evaluate the next nonoverlapping block. The final block ends on
July 31. Dates use the original source time labels and link admissions.
Each evaluation run needs a starting measured backside temperature,
available at its first left row. Subsequent predictions carry the
modeled state without intermediate temperature measurements within
that run. The left-forcing results use starting-row weather. The
separate right-forcing results use future weather relative to that
prediction origin, permitting a matched retrospective comparison.
Transient filters using previous weather are established for backside
temperature in other datasets. [Prilliman et al.](https://www.osti.gov/pages/servlets/purl/1634788)

## Fit past observations and extend to new forcing coordinates

Use the parent's exact minimax one-step criterion. At the chosen
memory coefficient (a), write the recurrence as

```text
Z_i = a Z_(i-1) + (1-a) A_j + s(x_j),
x_j = (G_j,-wind_j),  s >= 0 and nondecreasing in both coordinates.
```

The scaled equilibrium rise is (s=(1-a)h). The steady arm uses
(a=0). The memory arm optimizes over the closed interval
([0,15/16]), an authored limit that keeps (h) finite for finite
(s). These fits use only training links. The finite optimum follows
from support inequalities for the signed one-step forcing innovation
(d_i=Y_i-aY_{i-1}-(1-a)A_j), as in the parent study.

At this fixed (a), let (E) be the exact training optimum and use
the order (preceq) on irradiance and negative wind. For a new
query (q), construct

```text
L(q) = max(0, max_(x_i <= q) (d_i-E)),
U(q) = min_(q <= x_i) (d_i+E),
C = max_(training x_i) U(x_i),
Uc(q) = min(C,U(q)).
```

With no training successor the uncapped upper bound is infinite.
The cap (C) is derived only from training. It extends the upper
response as a finite nondecreasing function and retains every possible
optimal training response on the training inputs. It bounds
extrapolation over new inputs. For each (q), (L(q)le U_c(q))
because every predecessor of (q) precedes every successor and the
training strips intersect under the order. Also (L(q)le C) because
its active lower anchor, if any, is bounded by (U) at that training
input. Both functions are feasible ordered extensions. Their mean is
the predeclared point predictor and uses no test temperatures.

With identical segment starts the recurrence is monotone in all
the scaled rises. Recursing with (L) and (U_c) therefore gives
exact per-step extrema over the capped, training-optimal class at
the fitted (a). Each endpoint remains attainable by one global
extension. The midpoint trajectory is the recursion with their mean
because the equation is affine. Range membership is a statement about
this fitted class. The cap, prior model exposure, conditional time
labels, and the shared module site limit extrapolation. The intervals
do not estimate sensor uncertainty or coverage at new sites.

## Retain the comparison at each link

The report retains the inherited link mask, fit support, train/test
source identities and interval endpoints with directed dyadic
rounding. Each fit uses the same training and evaluation link roles
under both forcing assumptions. Score the midpoint trajectory and a
segment-start persistence baseline on the observed temperatures.
The audit checks training supports, rebuilds every ordered envelope
with an independent dominance search, and evaluates both recurrence
extremes using exact fractions. Test-block evaluation on this exposed
month leaves genuine independent validation, sensor synchronization
and electrical-yield transfer open.
