# Mean-forcing ambiguity in the fixed algebraic PV model

Keep the [parent response](../poa-mean-bridge-v1/reference.md), accepted source
bytes and exact two equipment cards. This successor asks what the hourly
effective mean alone identifies, conditional on the same instantaneous steady
model. It adds no empirical evidence, thermal dynamics or novelty claim.

## The scalar moment class

For one hour put L=0.95*(D+R), H=L+B. Air temperature and wind stay constant.
The effective signal E(t) has support between zero and U and a mean m between
L and H, with the parent relaxed hourly optics. The common support cap is

    U=min(2000,hbase*(120-air)/(alpha-eta*(1-95*q))).

It follows by solving the high-branch baseline heat balance at the existing
120C model boundary. The checked domain has U>125, H<=U, positive heat
denominators, nonnegative extraction and monotone temperature. Cooling has
the larger h and lower temperature at the same E. U is a mathematical model
boundary, not an instrument or physical operating rating.

This is a relaxed effective-signal class. A finite mixture gives a hypothetical
piecewise-constant E(t) with the required mean; it need not reproduce all
incident component means, solar geometry or their correlations. It therefore
does not recover actual weather or enclose actual subhourly PV. Instantaneous
thermal equilibrium and fan switching are retained assumptions, with no finite
heat capacity, startup cost or dwell constraint. Timing order has no effect in
this memoryless model, which is not a physical claim about modules or fans.

## Shape and lower moment bounds

Write q=-gamma, C=1-q*(air-25), c=eta/125. Gross AC is the inverter-capped
response g(E)=min(cap,bus*p(E)). Before clipping the low branch is

    p(E)=N(E)/D(E),
    N=c*h*C*E^2-c*q*alpha*E^3, D=h-q*c*E^2.

Its second derivative has positive factor 2*c*h/D^3 and cubic numerator

    h^2*C-3*h*q*alpha*E+3*h*q*c*C*E^2-q^2*c*alpha*E^3.

Positive Bernstein coefficients certify strict convexity on the entire low
branch. The cap lies above the join output in every supported case. The
unclipped high branch can be written
p=alpha*E-h*(alpha-eta*C)*E/(h-q*eta*E), so
p''=-2*h^2*q*eta*(alpha-eta*C)/(h-q*eta*E)^3<0.
Clipping preserves concavity on the high branch. Values join at125 with a
downward derivative jump. Monotonicity up to the source upper mean H is checked.

There is one low contact a with
psi(a)=g'(a)*(U-a)+g(a)-g(U)=0. Indeed psi'=g''*(U-a)>0 on the low branch;
psi(0)<0 and psi(125)>=0 by high concavity and the derivative drop. Let a0,a1
bracket this root. The tangent at a0 supports the low convex branch and also
satisfies tangent(U)<=g(U). It supports the whole high concave branch because
the difference between that branch and a line has its minimum at an endpoint.
Thus it is a global affine minorant. At means below a0, the tangent at the
mean supplies the exact lower value. Above a0, the a0/U mixture is a feasible
primal and the tangent supplies a lower bound on the infimum. As the bracket
shrinks these bounds meet; the finite-grid gap remains explicit.

For positive E the cooled net response is g(E)-fan, while at E=0 it is zero.
The lower profiles have strictly positive support, so subtracting the full fan
is exact at positive mean. If L=0<H, the infimum over allowed means is -fan:
constant positive epsilon approaches it without attaining it at mean zero.
A finite epsilon witness is retained. If H=0, nonnegativity forces E=0 and all
outputs are exactly zero. This jump is never floored or relabelled as generation.

## Upper moment bounds

For the unclipped high net response F(E)=bus*p(E)-fan,

    E*F'(E)-F(E)
      =fan-bus*h*q*eta*(alpha-eta*C)*E^2/(h-q*eta*E)^2.

Its sign decreases on the high branch. If it is already nonpositive at125,
the ray through zero and the join dominates the whole curve. Otherwise bracket
its unique root when that root lies below U. A right-root tangent has a
nonnegative intercept and dominates the full high branch, the zero point and
the low convex branch. If the stationary point lies beyond U, the ray based
on the UNCLIPPED value at U is an upper majorant. A root bracket that crosses
U uses the tangent at U instead. The inverter ceiling is another valid upper
majorant, so the tighter upper bound can be used. The feasible0/contact mixture
or constant mean gives the corresponding primal lower bound on the supremum.
Clipping can widen this bracket; such a gap is retained rather than promoted
to an exact hull result. Past the contact, a constant upper mean H is optimal
under the checked concavity/monotonicity conditions.

The lower convex bound increases with mean. The upper bound increases up to
H under the accepted source derivative checks. Consequently L and H suffice
for the outer optical mean range. Per-hour infimum/supremum bounds sum because
the declared relaxed class imposes no cross-hour coupling. Optics and signals
need not be realizable by one physical module or control policy.

## Shared-profile comparison and certificates

Two arms must receive the same signal when comparing cooling. For each fixed
mean L and H, the registered constant profile is compared with a common profile
supported at zero and the cooled clipping peak, or at that peak and U when the
mean exceeds it. If no clipping transition exists, U is the support. Exact
rational weights preserve the same mean. These are constructive paired
witnesses, not an optimization of shared gain. Subtracting separate marginal
energy bounds gives only a valid outer gain interval, not a sharp paired one.

Roots use a2^-24irradiance grid. The compact payload retains all78840hour
certificates, with empty entries only for forced-zero means. The audit checks
root signs, model domain, Bernstein curvature, tangent inequalities and exact
mean/primal energies using a separate2x2balance solution. It rebuilds every
hourly certificate hash and annual/monthly total. Source manifests, written
theory, Fraction arithmetic and integer aggregation/serialization are shared;
this is not a formal proof checker or independent physical validation.

Outward integer microW bounds become microWh for one-hour windows before
summation. A1Wh/year optimum-gap target is numerical, not a physical error
tolerance. Neither a conditional energy interval nor a sign-changing paired
witness identifies actual subhourly yield, equipment performance, a realizable
cooling strategy or operating authority.
