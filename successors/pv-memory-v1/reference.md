# Constant first-order memory at five-minute labels

The exposed July 2018 module month and its original
[admissions](../pv-shape-v1.0.2/reference.md) supply temperatures `Y_i`
and forcings `(A_i,G_i,w_i)`. Keep a transition only if its two endpoints
are adjacent in the literal source, both pass the inherited mask and their
labels are exactly 300 seconds apart. Each retained run of links has one
initial temperature. A temporal or missingness break ends the run. Both
sides of a retained link are compared as possible forcing assignments. No
claim about actual sensor clock offsets or averaging windows is needed.

Forcing at endpoint `j` in the link from `i-1` to `i` gives the model

```text
Z_i = a Z_(i-1) + (1-a) [A_j + h(G_j,w_j)],  0 <= a < 1.
```

The two families both require a shared nonnegative rise `h` at equal
inputs. The ordered family additionally imposes higher rise at higher
irradiance and lower wind in the product order. This is a finite-sample
function fit with no continuity requirement. The earlier eligible source
has positive irradiance, so a zero-irradiance anchor can be added with
zero height without changing the fit. The left and right assumptions use
the same links. Exponential relaxation in PV temperature models has
precedent in [Barry et al.](https://doi.org/10.5194/asr-17-165-2020).
The stated recurrence and comparison here are separate from their
finite-memory filter and other terms.

## Exact conditional envelopes

Put `C=Y_i-A_j` and `P=Y_(i-1)-A_j`. With the previous measurement as
a known regressor, the one-step error is the mismatch between the
innovation `d_i(a)=C-aP` and the scaled equilibrium rise
`s_i=(1-a)h_i`. For fixed `a<1`, `s_i` may have any allowed shape.
A uniform error allowance `E` therefore needs `E>=0`, `E>=-d_i` and
`E>=(d_i-d_k)/2` for every ordered pair `i<=k`. Equal forcing
coordinates imply both orders. These conditions are sufficient because
`s_k=max(0,max_(i<=k) d_i-E)` satisfies both row bounds and the shape.

The error at any coefficient is the maximum of finitely many affine
lines. The primary adds one violated line at a time to a small finite
lower envelope, solves that relaxation at its endpoints and pairwise
intersections, and reconstructs the exact full maximum and assignment.
An active line with slope zero, active slopes of both signs, or a
supporting slope at a domain endpoint certifies the minimum. The audit
recomputes the lines at the certificate and validates all row errors and
the assigned shape. The upper assignment and supporting lines do not
depend on trusting the search sequence or a numerical tolerance.

The closed interval is used to compute the infimum over `a<1`.
At `a=1`, positive heating actually vanishes. The closed shape envelope
is only a limit there. If the leftmost optimum is at one, the finite
memory fit has an unattained infimum. Approximating coefficients can
approach it with unbounded equilibrium rises. A row at the excluded
endpoint is never used to construct a trajectory.

## A necessary bound for coherent trace error

If all modeled temperatures in a run are within `epsilon` of the
observations, the mismatch in each innovation is at most
`(1+a)*epsilon`. This follows from
`Y_i-aY_(i-1) - (Z_i-aZ_(i-1))`. Set `x=a/(1+a)`, so `0<=x<1/2`.
After division by `1+a`, the target and scaled shape become

```text
d_i(x) = (1-x) C - x P
s_i(x) = (1-2x) h_i.
```

The same affine proof minimizes this relaxation over `0<=x<=1/2`.
It gives a rigorous lower bound on the coherent trajectory optimum
for all finite memory coefficients and arbitrary segment-start states.
The necessary constraints do not enforce that errors on shared
observations agree across links.

For an upper certificate, initialize each segment at its first measured
`Y` and run the exact recurrence for the fitted shape and chosen
coefficient. The measured-minus-predicted error then obeys
`e_i=a*e_(i-1)+C-aP-(1-a)h_i`. The primary encloses this error with
outward dyadic rounding; the audit propagates the errors as exact
fractions without rounding. Consider the zero-memory fit and the
admitted minimizers of both envelopes, retaining their complete
assignments. These are genuine coherent traces conditional on the
segment initial values, not rolling restarts inside a segment. Use the
smallest of their upper endpoints to pair with the trace lower bound.

Unknown sampling semantics, gap dynamics, uncaptured radiation,
sensor comparability and fitted physical parameters remain outside
this proof. The fits concern backside temperature and include the
source anomalies; there is no electrical energy inference.
