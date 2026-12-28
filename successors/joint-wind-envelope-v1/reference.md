# Joint irradiance and wind means do not identify a steady temperature mean

Use the separate [PVPMC Faiman reference](https://pvpmc.sandia.gov/modeling-guide/2-dc-module-iv/module-temperature/faiman-module-temperature-model/)
`Tm=Ta+G/(a+bW)` with a=25,b=6.84. Those published reference coefficients
come from other modules. Applying them to the inherited10mwind coordinate is
an explicit uncalibrated reference,without a wind-height transformation or
physical temperature coverage claim. The legacy coupled PV model and every
finite-capacity/radiative result remain unchanged. The
[source review](source-review.json) separates source discovery from failed
measured-data acquisition. No newly measured temperatures were inspected.

Let 0<=G<=M,0<=W<=V and mean(G)=g,mean(W)=w. Ambient enters additively,so
its mean simply shifts the temperature rise. For any joint law,replace each
interior irradiance Gby a randomized0/Mwith probability G/M,conditional on W.
This preserves both means and the objective,which is linear in irradiance.
Put p=g/M. The active-irradiance conditional wind mean t must satisfy

```text
max(0,(w-(1-p)V)/p) <= t <= min(V,w/p).
```

For p>0,the reciprocal1/(a+bW)is decreasing and convex. Its minimum at fixed
conditional mean is the constant-wind value;its maximum is the0/Vchord.
Choosing the largest/smallest permitted active wind mean therefore gives

```text
L = g/(a+b*min(V,w/p)),
H = g*((1-tmin/V)/a+(tmin/V)/(a+bV)),
tmin = max(0,(w-(1-p)V)/p).
```

Both values are attained. For L,use active mass p at(M,tmax)and remaining
mass at zero irradiance carrying the complementary wind mean. For H,use
active wind0/Vand the complementary zero-irradiance wind. At most three
positive-weight atoms suffice. They give hypothetical finite held profiles
with exactly the two source means,not recovered weather. At g=0,nonnegative
irradiance is forced to zero almost everywhere and L=H=0. The p=1and wind
endpoint cases are handled without dividing by a vanishing inactive mass.

## Whole-rectangle dual certificates

Write f(x,v)=x/(a+bv). An affine dual has coefficients A,B,Cand value
`A*x+B*v+C`. Since f is linear in x,it suffices to check both x=0and x=M
for all v in[0,V]. Multiplication by positive a+bv makes each gap quadratic.
The independent audit checks its global minimum using endpoints and the
stationary point,not a sampled wind grid.

For the lower bound,if w<=pV,put t=w/p,D=a+bt and use
`A=(a+2bt)/D²,B=-M*b/D²,C=0`. At x=Mthe gap numerator is
`M*b²*(v-t)²/D²`;at x=0the affine minorant is nonpositive. Its expectation
equals L. If w>pV,the minorant x/(a+bV)attains L.

For the upper bound,if w<=(1-p)V,the majorant x/aattains H. Otherwise put
`c=b/[a(a+bV)]` and use `A=1/(a+bV),B=-cM,C=cMV`. At x=Mthis is the
reciprocal chord;at x=0it is cM(V-v)>=0. Its expectation equals H. Exact
primal moments and objective equality with the dual certify sharp attainment.
This proof covers every joint distribution,not only the retained atoms.

The constant profile gives R=g/(a+bw),with L<=R<=H. Either attaining extreme
can demonstrate a failure of any declared universal error budget around R.
Jensen convexity at fixed irradiance does not determine the direction of error
when irradiance and wind may covary. Assuming independent marginals would
change the problem and is not supported by the hourly resource.

## Complete resource scope and arithmetic

Use total incident beam+diffuse+ground POAwithout optical adjustment or a second
transposition. All78,840accepted UTC hourly resources,including source flags,
are retained in place. The bounds have an authored rectangular support M=2000
W/m²,V=60m/s,no rate/dwell limits and instantaneous equilibrium. The reference
does not impose the old120Cthermal limit or qualify extreme subhourly profiles.
Out-of-support means remain explicit;whole-group bounds then stay unavailable.
For supported groups,independent hourly extremizers concatenate,so exact
group-average extrema remain attained in this memoryless model class.

To avoid enormous rational sum denominators,each exact hourly quantity is
floored/ceiled at1e-9Kbefore integer accumulation. Dividing each sum by the
number of hours gives a certified computational enclosure of the sharp group
mean. This rounding is not physical or meter uncertainty. Hourly display uses
outward six-decimal bounds,including negative temperatures. Exact certificates
are stream-hashed and critical profiles retained;source bodies are not copied.
Primary/audit share strict I/O,Fraction,manifests,theory and integer summary
bookkeeping,with separate source parsing and global dual/primal checking.

No actual module temperature,thermal time constant,cooling benefit,annual
electricity,material improvement or EN03consumer admission follows. Source
authentication/metrology,compatible sensor/height mappings,measured coefficients,
dynamic thermal response and independent held-out observations remain open.
