# Mean and maximum error for beginning-weather PV forecasts

This study reuses the accepted July chronological forecasts. It
applies one constant output weight to the beginning-weather memory
trajectory and the remaining weight to the beginning-weather steady
trajectory. Both trajectories are already recursive and retain the
same observed temperature at each segment start. The blend runs
both forecasts in parallel. A changing output weight does not
alter either forecast's carried state.
[Accepted chronological experiment](../pv-memory-transfer-v1/README.md) ·
[Protocol](protocol.json) ·
[Physical context for transient PV models](https://doi.org/10.1109/JPHOTOV.2020.2992351)

## Exact limits on the fixed trajectories

The signed error on link i is a_i + b_i w for a weight w between
zero and one. Absolute-error slope changes occur only at roots
of those lines. The maximum absolute error is the upper envelope
of the positive and negative signed error lines. Both error
scores are convex and piecewise affine in w.

For a maximum-error cap t, intersect every constraint
|a_i + b_i w| ≤ t with [0,1]. This gives an interval of admissible
weights. Project an unconstrained mean-error minimizer onto
that interval to obtain the smallest compatible mean error.
The interval is empty below the minimum possible maximum error.
For separate block weights, the joint cap applies to every
block and the minimum pooled mean is the link-count-weighted
average of the block minima at that cap.

The audit independently recomputes those intervals, the weighted
median of the signed-error roots and the observed scores. It
checks every proposed cap breakpoint and a strict interior
point between neighboring breakpoints. Convexity of the minimum
mean error as a function of the cap follows from partial
minimization of a convex objective under joint linear inequalities.
Endpoint and interior equality with a chord certify the full
segment. The minimum possible cap and the constant tail are
checked separately.

## Time order

Recompute the two fitted trajectories over each earlier training
prefix. One weight minimizes its maximum error while respecting
the steady forecast's mean error. A second weight minimizes its
mean error while respecting the steady forecast's maximum error.
The weights chosen from those earlier observations are carried into
the next block. The diagnostic frontiers use later observations
to measure what would have been possible in hindsight. They
refer to these fixed predictors and the exposed module-month.

Replay with `run.py replay --freeze-sha256 HASH` using the
[verification receipt](../../docs/results/2026/11-25/pv-blend-frontier-verification.json).
