# EN01 steady temperature shape limits

The exact minimum maximum residual for the constant Faiman class is
**21.202383369 K** on the admitted July 2018 data. A nonnegative steady rise
that can depend arbitrarily on irradiance and wind, while increasing with
irradiance and decreasing with wind, still requires **16.73898514 K**.
Changing just the parametric form does not make a 10 K uniform bound feasible
for that joint order. All 3,372 source rows remain, with 3,146 eligible and
226 refused under the original mask. [Exact study](../../../../successors/pv-shape-v1.0.2/results/study.json)

The table rounds the exact optima to six decimals. A shared input means
exact equality of the printed input values after rational parsing.

| Steady prediction family | Smallest maximum error (K) | Lower certificate rows |
| --- | ---: | --- |
| Irradiance times a constant | 21.202383 | 3343, 1257 |
| Irradiance times any shared wind coefficient | 10.781717 | 2851, 1819 |
| Irradiance times a nonincreasing wind coefficient | 21.202383 | 3343, 1257 |
| Any nonnegative static rise at each irradiance and wind | 2.649117 | 2992 |
| Rise nondecreasing in irradiance at each identical wind | 6.339602 | 2343, 1257 |
| Rise nonincreasing in wind at each identical irradiance | 2.649117 | 2992 |
| Rise ordered jointly by more irradiance and less wind | 16.738985 | 3343, 650 |

For the joint order, row 3343 has 671.4386726 W/m² and wind 1.406956522 m/s,
with an observed rise of 46.849814 K. Row 650 has more irradiance at
786.4748343 W/m² and less wind at 1.272 m/s, with a rise of 13.37184372 K.
A joint-order prediction requires the second rise to be at least the first.
Half the observed gap is 16.73898514 K. That pair proves the lower bound,
and the constructed assignments attain it on the complete cohort.
[Proof and order definitions](../../../../successors/pv-shape-v1.0.2/reference.md)

The exact Faiman error is `8978716685511827263/423476763400000000` K. A
nonincreasing wind coefficient gives a lower bound for that class. The
constant with `U0=84695352680/3235169899` and `U1=0` attains it. The same
active pair, 3343 and 1257, forces both coefficient values to coincide at
two distinct winds. Equal positive reciprocals of `U0+U1*w` there imply
`U1=0`; the shared coefficient fixes `U0`. This proves uniqueness of the
sample minimax Faiman pair. The result uses the recorded conditions and
does not identify physical convection coefficients.

The 2.649117 K bound for the unconstrained positive rise comes from a
literal negative rise at row 2992. No two admitted rows share exact
irradiance, so the conditional wind-order family imposes zero nonself
comparisons. It provides no independent constraint on wind response here.
There were also no admitted zero-irradiance rows. Repeated wind values
still constrain the proportional family even with no wind order, giving
its 10.781717 K lower bound. These are properties of the exposed sample and
the comparison classes. Sensor placement, timing, quality and transients
remain open explanations for the incompatibilities.

The numerical audit independently reconciles 13,488 literal thermal slots
with the accepted rows and verifies all 22,022 predictions and seven lower
certificates. A separate ordered-prefix computation recovers 16,797,041
directed pair roles across the seven families. Counts can include the same
observations in different families. The two preliminary source-admission
failures and their freezes remain. Version 1.0.2 passes nine controls per
interpreter, exact study and audit replays, seven altered-record refusals,
four portable envelopes and fifteen envelope refusals. Native regression
retains the 254 original scheduled rows and 18 independent annual trace
integrations. Fresh installation and independent physical validation remain
unverified. [Deviation](../../../../successors/pv-shape-v1.0.2/deviation.md) ·
[Audit](../../../../successors/pv-shape-v1.0.2/results/audit.json) ·
[Verification](pv-shape-verification.json)
