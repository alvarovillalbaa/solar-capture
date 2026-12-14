# Fixed convection allocation at steady equilibrium

This is an authored mathematical extension of the
[two-node equations](../two-node-pv-v1.0.2/reference.md), using the same source
card, radiative geometry and electrical convention. The historical two-branch
electrical law was rechecked against [Sandia PVPMC](https://pvpmc.sandia.gov/modeling-guide/2-dc-module-iv/point-value-models/pvwatts/)
on 2026-11-19. That source supports the electrical expression only; it does not
validate these coupled proxy nodes or the allocation result.

Per aperture area, let x=Tf, y=Tr, a=Tair, h=hf, hr=H-h and K>0.
Radiative baths Bf=w*Tsky^4+(1-w)*Tground^4 and
Br=(1-w)*Tsky^4+w*Tground^4 retain the source tilt30 view factor.
Set ef=sigma*epsilon_front, er=sigma*epsilon_rear,
p(x)=beta*(1+gamma*(x-Tref)), S(x)=alpha*G-p(x), b=S'=-beta*gamma>=0.
No clipping/floor is crossed in the registered temperature domain.

```
Ff = S(x)-h*(x-a)-ef*(x^4-Bf)-K*(x-y) = 0
Fr = K*(x-y)-(H-h)*(y-a)-er*(y^4-Br) = 0.
```

All fluxes are W/m2; temperatures are K; H,h,K are W/m2/K. Internal exchange
cancels when adding equations. Combined convection is fixed; convection is not
fan energy or a calibrated mounting budget. Potential DC extraction remains
inside the thermal balance even when a downstream inverter would clip.

## Existence, uniqueness and root enclosures

For every registered forcing, the audit certifies exact signs on the full
source domain [L,U]^2. Since both residual cross derivatives are +K, the
low/low-positive and high/high-negative corner signs imply inward signs on
all four faces. Checking h=0,H suffices for every h by affinity.

Define A=h+4*ef*x^3+K-b and C=H-h+4*er*y^3+K. Uniform checks give
4*ef*L^3-b>0 and 4*er*L^3>0, hence A>K,C>K,D=A*C-K^2>0.
The vector -F is the gradient of a potential with Hessian [[A,-K],[-K,C]].
For a nonzero vector z its quadratic form is
K*(zf-zr)^2+(h+4*ef*x^3-b)*zf^2+(H-h+4*er*y^3)*zr^2>0.
The strictly convex potential has a minimizer on the compact rectangle;
inward face signs put it in the interior. Its gradient vanishes there, and
strict convexity makes that equilibrium unique. The same face argument on a
small accepted rational box contains that unique root. A floating residual
alone is not the certificate.

## Why the continuous minimum lies at an endpoint

Implicit differentiation gives

```
A*x' - K*y' = -(x-a)
-K*x' + C*y' = y-a
x' = N/D, N = -C*(x-a)+K*(y-a).
```

The rear bath is strictly colder than air in every registered case, so
er*(a^4-Br)>0. At an interior stationary point x'=0, N=0 implies
y-a=(C/K)*(x-a). If x>=a, then y>=x>=a, contradicting Fr=0: transfer
cannot supply the strictly positive rear radiative loss. Thus x<a and y<x<a.
At that point y'=(y-a)/C<0, and differentiating N yields

```
N' = (x-a) + (K-12*er*y^2*(x-a))*y' < 0.
```

Both terms are strictly negative. Since D>0, x''=N'/D<0. Every interior
stationary point is a strict maximum. A differentiable function on [0,H]
with these properties cannot have an interior minimum: the global minimum
is min(x(0),x(H)). This covers the continuous interval, not just five sampled
splits. The argument is conditional on all checked hypotheses and the written
equations. It is not a formal proof assistant or a physical optimality theorem.

For G>0 and gamma<0, maximizing pDC is equivalent to minimizing x. At G=0,
pDC=0 for every split, even when temperatures differ. Endpoint ties or
overlapping boxes remain unresolved. A lower x under an authored convection
allocation does not establish higher net AC after real cooling costs.

## Arithmetic and applicability

[Inputs](inputs.json) interpret each primitive source binary64 literal and the
fixed source view factor as an exact rational. Products use exact algebra;
old binary64 intermediate rounding is not redefined retroactively. This is
an equilibrium study, not another trajectory replay or new source validation.
Rational boxes certify only the declared equations and finite coefficients,
not uncertainty in materials, wind, sky temperature or the electrical law.

An illustrative calculation: if a stationary point had x-a=-1K,C=25W/m2/K
and K=20W/m2/K, N=0 would require y-a=-1.25K. Then y'=-0.05K per
W/m2/K and the positive factor K-12*er*y^2*(x-a) makes N'<0.
These values explain the sign argument; they are not a registered solved case.

No measured module, physical cell/rear mapping, material conductance, cooling
hardware, annual yield, transient optimum, new holdout or operating authority
is established. Earlier failed numerical studies remain unchanged.
