# What the July temperatures require of a steady response

Let `G` be the recorded plane-of-array irradiance, `w` the recorded wind and
`d=Tbom-Ta` the observed backside rise. Retain the existing July 2018 cohort,
its 226 refusals, and the source's conditional units. The new question is
the least common bound on `|predicted rise-d|` under several steady shapes.

The proportional models predict `G*f(w)`. We compare a constant coefficient,
a coefficient that can depend arbitrarily on exact recorded wind, and a
nonincreasing coefficient. All coefficients are nonnegative. The general
static models predict `h(G,w)>=0`, with `h(0,w)=0`. We compare no order
constraint, irradiance order at each identical wind, wind order at each
identical irradiance, and simultaneous irradiance increase/wind decrease.
Identical full inputs always require identical output. Conditional one-axis
families only compare exact equal values of the other coordinate.

## Exact optimum from pairs and elementary bounds

Write `z_i` for the coefficient or the rise assigned to the input of row `i`.
Let its positive weight `a_i` be `G_i` in the proportional models and one in
the general rise models. At uniform allowance `e`, the row requires

```
max(0,(d_i-e)/a_i) <= z_i <= (d_i+e)/a_i.
```

Zero irradiance fixes the prediction at zero in all seven models, so its
error is `|d_i|`. Nonnegativity in a positive-irradiance row gives `e>=-d_i`.
For an ordered pair `i<=j`, where `z_i<=z_j`, compatibility of the two row
intervals additionally requires

```
e >= (a_j*d_i-a_i*d_j)/(a_i+a_j).
```

Equality of model inputs gives both orders. These inequalities are also
sufficient. Assign each coordinate the maximum of zero and all lower row
bounds at predecessor coordinates, including its own. Every row's upper
bound dominates that maximum by the pair inequalities and nonnegativity.
The assignment has the required order as the predecessor set only grows.
Rows with zero irradiance stay at zero. This is weighted uniform isotonic
regression on a finite order, with an explicit bound at zero.
[Stout's weighted uniform isotonic regression](https://web.eecs.umich.edu/~qstout/abs/LinfinityIsoReg.html)

The primary enumerates each distinct pair using exact scaled integers. It
retains a maximizing pair or elementary bound and constructs the pointwise
least nonnegative assignment. The audit reopens the raw CSV, verifies the
same row admissions and compares each prediction with its exact source value.
It validates every required order through per-group prefix maxima, with a
wind-rank tree for the product order, and checks the cited lower certificate.
Together the upper assignment and matching lower bound certify the optimum
without an optimizer tolerance. No numerical pair selection is trusted.

For the joint rule, the predecessor maximum defines a function for any
`G>0,w>=0` by the same coordinate test with zero default. It gives zero at
`G=0`. This is a step extension. The study does not require continuity,
smoothness or representative behavior outside the empirical input points.
Other fitted families likewise allow arbitrary extensions consistent with
their respective order and exact equality constraints.

## An exact test for the old constant Faiman infimum

For finite `U0>0,U1>=0`, the Faiman coefficient `1/(U0+U1*w)` belongs to
the nonnegative nonincreasing family. Its best possible error is therefore
at least the monotone optimum. A positive constant fitted coefficient `s`
is an admissible Faiman model with `U0=1/s` and `U1=0`. If these two bounds
meet, the result is the exact attained optimum for the entire old class.
The old protocol and bisection outcomes remain historical evidence.
[Sandia's Faiman model reference](https://pvpmc.sandia.gov/modeling-guide/2-dc-module-iv/module-temperature/faiman-module-temperature-model/)

A small error in a flexible family can reflect fitting the exposed data
at nearly unique input pairs. A large error rules out the stated shape on
those literal inputs at that allowance. Neither outcome establishes the
physical cause of any residual. Sensor comparability, timestamps, radiative
terms, transient effects, ambient response, calibration and independent
electric yield require separate evidence.
