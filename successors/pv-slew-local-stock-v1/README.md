# Local smoothing at the minimum common PV converter power

Use the primary ten-second, 2.1 kW, 420 W/min case of the
[converter study](../pv-slew-converter-v1/README.md). Fix the shared
converter at its exact minimum rating and find a smaller usable
capacity witness. Compare it with two necessary capacity bounds.

For each observed run define a local guide as the average of the two
30-bin moving means centered one-half bin before and after the
current bin. Extend each end by reflection, repeating the edge
sample once. The guide weights are one at lags ±15 and two at the
29 intervening lags, normalized by 60. Each component mean can
change by at most 2,100/30 = 70 W per bin even on the reflected
support. Each within-run generation value contributes the same
total weight because the kernel is symmetric under reflection.

Let L and U be the converter envelopes at the common minimum
rating. Shift the guide by one constant and clamp it between L
and U. A pointwise clamp between ramp-constrained paths preserves
the same ramp limit. The sum of the clamped guide rises continuously
from sum(L) to sum(U) as the constant increases. Solve at the
integer breakpoints of this piecewise-linear sum to preserve the
observed cap-only energy exactly. All stock quantities are computed
at ten-second boundaries.

The first lower bound follows from contiguous signed runs of
a−U or L−a, as in the converter study. The second uses paired
adjacent windows of k bins. Their export totals can differ by
at most d k² because matched export values are k bins apart.
If their generation totals differ in magnitude by D, the
storage stock must span at least max(0, D−d k²)/2 in power-bin
units. All window lengths below c/d are enumerated, since larger
lengths give a nonpositive lower bound. The audit reconstructs
the actual certificate intervals and every feasible stock path.

The maximum of the run lower bounds applies to any common
capacity. The stock range over all run witnesses gives one
sufficient common capacity with the same initial and terminal
stock on each run. The lower and upper numbers bracket the
ideal usable capacity required at the fixed converter rating.
They apply to sampled means and a lossless buffer with complete
foreknowledge of each run. Measured meter export, storage losses,
between-sample trajectories and gap operation remain open.
