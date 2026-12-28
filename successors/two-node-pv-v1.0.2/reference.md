# Active/front and rear thermal nodes

The [isothermal predecessor](../radiative-transient-pv-v1.0.1/reference.md)
assigns module and cell one temperature. The
[Sandia cell-temperature guide](https://pvpmc.sandia.gov/modeling-guide/2-dc-module-iv/cell-temperature/sandia-cell-temperature-model/),
read on 2026-11-18, distinguishes module and cell temperature with an
irradiance-dependent offset. That supports treating the two quantities
separately; no offset parameter or calibration data is imported here.
Our coupled proxy-node equations are an authored extension,not that Sandia model.

## Equations per aperture

Let C be the unchanged source heat capacity per area,f=1/4,h its unchanged
combined pure-convection coefficient,and K an authored internal conductance.
Active/front and rear capacities are Cf=f*C,Cb=(1-f)*C. Both initially equal
the source initial temperature. All shortwave absorption and actual potential
DC extraction attach to the active/front proxy node. This is not a resolved
glass/encapsulant/cell/backsheet stack or an identified physical cell sensor.

For source tilt b,set F=(1+cos(b))/2. With outward radiation positive:

```
Rf = sigma*epsilon_front*(Tf^4-F*Tsky^4-(1-F)*Tground^4)
Rb = sigma*epsilon_back *(Tb^4-(1-F)*Tsky^4-F*Tground^4)
Q  = K*(Tf-Tb)
Cf*Tf' = alpha*G-pDC(Tf)-h/2*(Tf-Tair)-Rf-Q
Cb*Tb' = Q-h/2*(Tb-Tair)-Rb.
```

Q is signed: heat can flow from rear to front. Adding equations cancels Q
exactly. At equal node temperatures,the external heat terms sum to the old
isothermal equation. Capacities sum to C and convection coefficients sum to h;
there is no extra external cooling. Gross radiative emission and absorption
are retained separately for each face. The source finite Stefan-Boltzmann
literal and electrical response are unchanged assumptions.

Potential DC is evaluated at Tf,including during AC clipping. The rear-temperature
electrical readout uses pDC(Tb) and the same wiring/inverter/fan terms,but it
never feeds back into heat. Its energy bias is a diagnostic of substituting a
temperature proxy on this same trajectory,not a second energy-conserving plant.

## Energy and numerics

Both state derivatives and all energy channels use the same four RK4 stages.
For each hold and the complete case,storage is A*Cf*(Tf1-Tf0) and
A*Cb*(Tb1-Tb0). Front and rear balances include -A*Q and +A*Q; the global
balance excludes internal exchange. Wiring loss,inverter loss,AC clipping and
export close the actual DC electrical ledger outside the thermal boundary.

The global gross scale contains absorbed power,actual DC,absolute instantaneous
convection of each face,and gross incoming/outgoing radiation. Internal exchange
is excluded from that global scale so arbitrarily large recycling cannot hide
a global defect. Each node's own scale includes its internal flux magnitude.
No net-flux cancellation is used as the energy normalization.

The old scalar monotonicity proof does not apply to two coupled node histories.
We therefore use registered fixed steps and compare refinements,including
sampled extrema and electrical kinks. Each forcing change is an exact split.
There is no assumption of one convection/clipping crossing per hold,no state
snapping and no post-outcome step tuning. The coupled stage-domain check uses
a conservative absolute Jacobian row bound before integration. It is numerical
support,not a full proof of global dynamics or a physical stability criterion.

The independent implementation writes the face equations separately in whole-
aperture watts and uses Heun integration and blockwise fsum accumulation.
It imports no project physics code. Decimal50 reconstructs stored float energy
balances independently,and node storage is checked against capacity and state
change. Agreement remains verification of shared equations and assumptions;
neither implementation is a physical reference or a formal proof checker.

The three K values and capacity/convection partitions are authored sensitivities.
They identify neither real interlayer conductance nor a material improvement.
The32source histories are exposed and repeated;their96parameter variants are
not independent physical modules. Differences include terminal stored heat;
equal irradiation does not imply equal terminal thermal state. No annual yield,
coating feasibility,measured cell/back mapping or operating authority follows.


## Version 1.0.1 numerical correction

The [first result](../two-node-pv-v1/results/study.json) completed all288runs and
closed all balances,but seven sampled rear extrema missed refinement and two
independent controls failed. This successor divides all primary and reference
steps by four without changing physical inputs,temperature metrics or gates.
The source card/forcing validator is reused through its steady branch to avoid
conflating its scalar100000-step convenience cap with the new coupled solver.
Actual coupled steps have explicit150000/250000primary/reference limits and
the same rate/domain guard. A one-hour finest primary run takes115200steps;
its reference takes230400steps. These are bounded CPU budgets,not exemptions
from Storage Guard or new copied source-export proof. Failedv1 stays failed.


## Version1.0.2 numerical correction

The [1.0.1 first result](../two-node-pv-v1.0.1/results/study.json) retains two
0.125sprimary rear-extrema failures,while all96independent cases pass. Halve
only the primary steps;keep the independent0.015625sreference and all physical
inputs,metrics and supports. Both CPU budgets are250000steps per case;the
finest primary and reference each take230400steps over one hour. Their equations
and methods remain separately written RK4/Heun controls,not independent physical
evidence. The earlier100000/150000-step caps and earlier failed outcomes remain
unchanged in their own versions. No criterion is relaxed or failed row removed.

