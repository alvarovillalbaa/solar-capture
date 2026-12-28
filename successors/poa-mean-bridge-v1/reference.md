# Direct mean-POA input and a shared-optics cooling enclosure

The [resource intake](../pvgis-weather-intake-v1.0.2/README.md) preserves
horizontal hourly radiation without inventing DNI or solar azimuth. This
successor requests components already transposed by PVGIS to the registered
30degree,south-facing plane. It does not apply a second transposition or
recalculate the ground contribution. PVGISaspect0 and the legacy north-clockwise
surface azimuth180both denote south;neither is a reconstructed solar azimuth.

The [JRC hourly output](https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis/using-pvgis-5/pvgis-5-tools/hourly-radiation_en)
identifies beam,sky-diffuse and ground-reflected in-plane components. Their sum
is treated as incident POAwithin the declared reconstruction. The separate
[Sandia POAguide](https://pvpmc.sandia.gov/modeling-guide/1-weather-design-inputs/plane-of-array-poa-irradiance/)
distinguishes incident irradiation from module response and cautions against
duplicating reflective losses already present in some sensor products. Here
there is no module-matched sensor or measured optical calibration. The source
input convention and subsequent optical assumptions remain explicit.

## A conditional hourly reconstruction

Each reported radiation,air-temperature and10mwind mean is held constant for
its documented UTC hour. This is a zero-order-held mean-forcing model,not a
recovery of subhourly irradiance,temperature dynamics or covariance. Nonlinear
electrical response evaluated at a mean generally differs from the mean of
responses;the T2averaging control retains that distinction. Thus the annual
enclosures below do not enclose actual subhourly generation or weather error.

Let B,D,R be the reported mean beam,sky-diffuse and ground-reflected POA.
The original common diffuse factor f=0.95is applied once,and beam response is
left as an unknown shared lambda:

```
E = lambda*B + f*(D+R),       0 <= lambda <= 1.
```

This interval relaxes all angular information. It is not a probability law or
an assertion that independently chosen hourly extrema are realizable by a
single fixed physical module. No midpoint IAM,DNI or solar azimuth is invented.
Additional shading/soiling are zero and availability is always true by authored
assumption. Source10mwind is used in the old coefficient law without claiming
module-height wind calibration. All equipment coefficients remain invented.

The two exact-decimal source cards have the same10m2aperture,30m2land,
2000Wnominal rating,1600Winverter and optics. Cooling adds12W/m2/K,
a15Wfan and0.5kg/m2. The source reference is a steady one-node heat balance;
this is not a replacement for the frozen radiative/two-node studies.

## Exact scalar response and interval signs

Put q=-gamma>0,C=1-q*(Tair-25),and alpha=absorptance. The
[documented legacy two-branch PVWatts expression](https://pvpmc.sandia.gov/modeling-guide/2-dc-module-iv/point-value-models/pvwatts/)
is retained as a source model,not a current PVWatts service or calibrated module:

```
beta(E) = eta*E             for E>125,
beta(E) = eta*E²/125        for E<=125,
p(E)    = beta*(h*C-q*alpha*E)/(h-q*beta),
T(E)    = Tair + (alpha*E-p(E))/h.
```

p is potential DCper aperture area;h=h0+hwind*wind+cooling. Both arms
retain the source potential-DC-extraction thermal convention even if the
inverter later clips. Positive denominator,temperature bounds[-60,120]C,
nonnegative electrical factor andp<=alpha*Eare checked,not repaired by clipping.
The native legacy rawDNI/DHI/GHIentrypoint remains unchanged.

For beta=c*E^k,the sign ofp' is the sign of

```
N_k(E) = k*h²*C-(k+1)*h*q*alpha*E+q²*alpha*c*E^(k+1).
```

On the stable domain,N'_1=-2*q*alpha*(h-q*eta*E)<0and
N'_2=-3*q*alpha*(h-q*c*E²)<0. Exact positivity at the high
endpoint of each relevant branch therefore certifies increasing p throughout.
T' is positive under the stronger checked condition alpha>2*eta*C:
the high-branch numerator ish*(alpha-eta*C);the low-branch numerator is
h*alpha-2*c*h*C*E+c*q*alpha*E². The branch values agree at125.
Endpoint response bounds consequently cover the whole relaxed optical interval.

DCwiring/inverter efficiency and aperture give a common multiplier kappa.
Gross ACismin(Pcap,kappa*p);signed net ACsubtracts the15Wfan whenE>0.
AtE=0the fan is off. If an interval includes zero and positive E,its
cooled net lower bound includes the -15Wright-limit infimum. Negative imports
are preserved;they are not floored to zero.

## Paired gain and the interior clipping maximum

Both arms share the same E,not independent favorable optical values. For a
cooling increment d>0the exact potential DCdifference is

```
delta_p = q*beta*d*(alpha*E-beta*C)
          /((h-q*beta)*(h+d-q*beta)).
```

Under the checked signs alpha>2*eta*C and3*alpha>4*eta*C,this
increases with E. For the low branch,the variable numerator is proportional
toE³*(alpha-c*C*E),whose derivative has sign3*alpha-4*c*C*E>0;
the positive denominators decrease. The high-branch numerator is proportional
toE²*(alpha-eta*C). Values join continuously.

Equal inverter caps change the shape:the gross ACdifference increases while
both arms are unclipped,decreases once the cooled arm clips,and becomes zero
once both clip. Its minimum over an Einterval is at an endpoint;its maximum
also considers the first cooled clipping transition. The fan subtraction and
its zero-input jump are then included. Subtracting independent annual marginal
envelopes would lose this shared-optics structure.

The high-branch transition solvesp_c(E)=t=Pcap/kappa,or

```
eta*q*alpha*E²-eta*((h+d)*C+q*t)*E+t*(h+d)=0.
```

The primary integer discriminant square root and independent integer polynomial
bisection bracket its lower root on the2^-24W/m2grid. Both certify polynomial
signs and the decreasing branch. Evaluating baseline power at the bracket's
lower endpoint gives an outward upper bound on the continuous paired peak.
The registered cap lies above low-branch power;unsupported low-branch clipping
is refused rather than applying this root formula outside its scope.

## Arithmetic,source evidence and limitations

Primary calculations use exact rational decimal coefficients. The independent
implementation solves the2x2system

```
h*T + p            = alpha*E+h*Tair,
q*beta*T + p       = beta*(1+25*q),
```

with integer rational pairs,then checks both exact residuals. It reconstructs
the interval signs,clipping roots,hourly certificate hashes and summaries without
importing the primary model/source/study. Both share the written model and source
semantics;this is neither a formal proof assistant nor independent physics.

Response and gain bounds are rounded outward to integer microW/microCbefore
summation. One-hour durations make energy sums integer microWh. Per-point
rounding is below1micro-unit on each side;this prevents denominator growth
without hiding signed energy. Arithmetic rounding error is distinct from the
much larger unknown optics and unmodeled physical errors. Full hourly normalized
trace copies are not stored;source bytes and streamed certificate digests remain.

All source failures and unsupported/model-domain hours remain. Incomplete groups
receive no annual enclosure. No site/year becomes a new empirical holdout;the
horizontal parent and tilted resource share ERA5lineage. No measured PVvalidation,
physical cooling fit,annual superiority,population transfer,hardware action or
operating authority is established by these conditional model enclosures.
