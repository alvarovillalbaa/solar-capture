# Full-profile PV export bounds with a finite lossy buffer

The [corrected loss study](../pv-slew-losses-v1-0-1/README.md) leaves some
above-cap export cases open and bounds the loss in others. Keep its
TalTech power, 10-second clock, 2.1 kW export cap, 420 W/min ramp,
1,015 W converter, 113.79 Wh deliverable stock and 57.207 Wh fixed
opening and closing reserve. Revisit every above-cap run with
nonzero witnessed loss at 81%, 90% and 95% round-trip efficiency.
Runs with exact cap-only recovery already have native witnesses.

## Linear model

At bin i let e be export, g measured input and P the converter power.
Export has a lower bound of zero and an upper bound of min(cap,g+P).
Use both adjacent ramp inequalities. The maximum permitted stock
increment is the smallest of

    eta P
    eta (g−e)
    g−e.

Use one inequality for each expression and bound stock at every
boundary, with the two endpoints fixed to the same reserve. In the
linear program a stock increment may fall below the real minimum.
This preserves the set of export profiles. Every physical increment
satisfies the three inequalities. Conversely, a linear-program stock
path is bounded above by the maximum physical stock reachable from
the registered reserve. If it stays nonnegative and ends at the
required reserve, the maximum-charge forward check and the
minimum-required-stock backward construction give an exact
physical realization with selectable curtailment.

Maximize the sum of e before truncating it to the cap-only energy
target. A floating solver proposes a path and nonnegative row
weights. The archived proof evaluates these with integers and
rationals. Replay requires only Python's standard library.
[SciPy HiGHS interface](https://docs.scipy.org/doc/scipy/reference/optimize.linprog-highs.html)

## Certificates

Round the proposed export down to a microwatt grid and take its
greatest ramp-compatible minorant after clipping it to allowed
export. If it exceeds the cap-only energy, interpolate with the
ramp-compatible unbuffered profile to hit the exact target.
Exact forward stock propagation verifies the selected path.
The independent audit reconstructs a closing charge, discharge
and spill schedule from that path.

For the upper export bound, let A z ≤ b be the exact constraint
rows and let z lie in the declared coordinate bounds. Let c select
the export sum. For any nonnegative row multiplier y,

    c·z ≤ y·b + max over the box of (c − Aᵀy)·z.

The second term uses the upper bound of a coordinate for a positive
residual and its lower bound for a negative residual. Keeping the
residual lets rounded multipliers certify an upper bound without
treating them as exactly dual feasible. The prior universal
loss bound and the prior witnessed schedule remain available
when they improve an endpoint.

These certificates concern finite, retrospective, above-cap
export schedules on measured inverter means. Meter export,
power below the sampling interval, standing losses and field
controller behavior remain open.
