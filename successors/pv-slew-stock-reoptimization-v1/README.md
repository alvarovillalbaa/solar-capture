# Reoptimize TalTech export for minimum common storage

The [fixed-schedule study](../pv-slew-lossy-stock-v1/README.md)
found the minimum common stock for its 100 retained export profiles.
Here each run may choose a new ten-second export profile, keeping its
PV input, 2.1 kW export cap, 420 W/min symmetric ramp, 1,015 W AC
charge and discharge ratings, 90% efficiency in each direction and
one common opening and closing stock. Each run must deliver at least
its retained export energy minus 1 mWh. Stock uses AC-deliverable Wh.

The proposal starts from the strongest inherited internal drawdown.
It minimizes capacity for the selected runs with a shared opening
stock and capacity. If the witness upper and dual lower bounds are
more than 0.02 Wh apart, it adds untouched runs that set the current
upper bound. At most four proposals are made. Failure and wide bounds
are recorded. The selected runs are used for a necessary bound, and
all 100 runs must satisfy the sufficient bound.

For each bin the stock increment is bounded above by
$\eta P_{\mathrm{charge}}$, $\eta(g_i-e_i)$, and $g_i-e_i$,
where $\eta$ is round-trip efficiency and $g_i,e_i$ are PV and export.
The three inequalities are necessary for physical dispatch. An exact
residual-corrected box bound from rounded nonnegative multipliers
therefore lower-bounds the required capacity. The proposal's 0.1 mWh
rounding reserve applies only when producing export and multiplier
suggestions. The exact certificate uses the full registered tolerance.

Round proposed export down and apply the ramp-compatible minorant.
Exact prefix, suffix and internal stock cuts give a shared opening
and sufficient capacity for the resulting schedules together with the
unmodified schedules. The auditor starts from the literal source,
recomputes the cuts, and builds a physical charge and discharge
schedule that returns to the common opening stock. Estimates are
conditional on these retrospective, ten-second paths and idealized
converter efficiencies.
