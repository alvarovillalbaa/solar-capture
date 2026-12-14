# Finite thermal chronology at fixed hourly means

This successor changes the instantaneous heat balance of
[mean-ambiguity-v1](../mean-ambiguity-v1/reference.md) to a one-node RC model.
The previous [thermal reference](../radiative-transient-pv-v1.0.1/reference.md)
already introduced finite storage; its hypothetical 4,000 J/(m² K) card supplies
the centre sensitivity here. We do not import its radiation equation or replace
the original effective heat-transfer coefficient with pure convection. The
values 400 and 40,000 are authored sensitivities, not measured materials.

For a constant hold, define b=eta*E above125 W/m² and eta*E²/125 below,
D=h-q*b, a=1+25*q, Q=alpha*E-b*a+h*Tair. Temperatures use Celsius;
temperature differences use kelvin. The equations per aperture area are

```
C dT/dt = Q-D*T,    Teq=Q/D,    k=D/C,
T(t)=Teq+(T0-Teq)*exp(-k*t),
pDC(t)=b*(a-q*T(t)).
```

Require D>0 and both T0 and Teq within[-60,120]°C. Each hold is monotone,
so its full temperature path stays in that interval. The positive extraction
factor and pDC<=alpha*E follow over this whole domain from the admitted card.
Temperature is continuous across irradiance, ambient, wind and calendar changes.
The 15 W fan and extra12 W/(m² K) both switch on only at E>0. At darkness
both arms use the same external coefficient. This illumination gate makes the
transient cooling assumption explicit; the old steady dark temperature remains
ambient either way. No thermal energy is silently reset between years.

For F=(1-exp(-k*d))/k, integrated DC is
b*(a-q*Teq)*d-q*b*(T0-Teq)*F. Integrated signed external heat exchange is
h*((Teq-Tair)*d+(T0-Teq)*F). Multiply both by aperture; stored heat is
A*C*(T1-T0). These terms close absorbed shortwave minus DC minus exchange
minus storage. Effective h is the inherited lumped heat loss, not an independently
identified pure-convection coefficient. No long-wave channel is asserted.

Gross AC is min(inverter,bus*pDC(t)). It is a monotone exponential within
the hold and has at most one interior clipping transition. Solve that crossing
analytically and integrate its capped and uncapped pieces. Fan imports are
subtracted without flooring net export. Wiring/inverter/clipping remain outside
the module thermal boundary; potential DC is extracted even when AC clips.

For a fixed forcing, two initial temperatures differ by their initial difference
times exp(-integral(D/C)). Thus state ordering is preserved through all changes;
DC and capped AC are nonincreasing in initial temperature. Full histories starting
at-60 and120 bound the electrical energy for any supported initial temperature.
Separate initial states in the two arms give a conservative paired-gain range.
The nominal start is the first ambient temperature. These initial-state ranges
are a property of this model, not physical uncertainty intervals. Report terminal
storage and monthly/yearly starts and ends; equal irradiation need not give equal
terminal heat. Endpoint ordering does not make arbitrary subhourly profiles or
the continuous optical interval covered by these three explicit profiles.

For each hour the exact upstream clipping-support bracket defines one shared
two-point mixture at the same mean as the constant profile. Put its high value
first or last. Those pulses and their exact rational durations are identical
between arms and capacities. The source's scalar relaxation fixes hourly ambient
and wind and does not recover actual component-resolved subhourly weather.

Primary binary64 analytic integration and an independently written Decimal45
integration reconstruct all histories. The audit reads numeric lexemes separately,
checks source calendars/lineage, proves the support bracket and exact dose, and
compares all monthly, annual and whole-history ledgers. Shared written equations,
manifests and I/O are explicit. This is numerical verification, not a formal
transcendental enclosure or empirical validation. The preregistered0.01 Wh arm
presentation guard is descriptive resolution, not a confidence/error interval.

All old inputs, code, first outcomes and failed numerical versions remain frozen.
No solar/weather data, physical parameter estimate or operating authority is added.
