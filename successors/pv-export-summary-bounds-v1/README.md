# Sharp cap-energy bounds from compact PV summaries

Keep the 8,729 complete quarter-hours and 785,610 recorded
ten-second AC means of the [export-cap study](../pv-export-cap-bias-v1/README.md).
The source uses integer milliwatts. Impose the inherited modeled
4,620 W support from the causal band study. Every retained
sample must be within it. [TalTech measurements](https://data.taltech.ee/records/6hayh-x0h25)

Compare five descriptions of each quarter-hour. Keep only total
power summed over its samples, then add the attained minimum and
maximum, then add counts and power sums on uniform 1,024 W, 512 W
and 256 W bands. When the extrema differ, set aside one sample
at each extreme before forming the band counts and sums.
Each band uses its intersection with the recorded extrema and
has fixed boundaries independent of the export cap. Every level
keeps all information of the preceding level.

For an integer group with known support and sum, minimize capped
energy by concentrating power at its endpoints, with at most one
intermediate sample. Maximize capped energy by spreading power
among the nearest integers around the mean. Both vectors attain
their bounds by concavity of `min(power, cap)`, for every
nonnegative real cap. Fixing the attained extrema first imposes
their exact occurrence. Independent groups attain the pooled
bounds simultaneously under the declared summaries.

At the five inherited caps, report the exact retained energy
interval and its width in Wh. Sweep the finite set of power
knots to find the largest width over all caps. Keep the unrounded
native energy as a reference. Measure storage of the sparse
band descriptions by occupied records only. Each occupied band
needs an identifier, a sample count and an exact power sum.
Upper and lower profiles are mathematical witnesses to lost
information. They do not imply the existence of physical paths
with those speed or ramp characteristics.

The audit uses the separate quarter-hour reader from the export-cap
study. It reconstructs endpoint witnesses by selecting one sample
at a time from the remaining feasible sum, and checks every knot
by prefix-weighted clipping. This is one summer at one site,
with flat export ceilings applied to recorded AC generation.
Household load, storage, faster transients and observed export
controls remain outside the study.
