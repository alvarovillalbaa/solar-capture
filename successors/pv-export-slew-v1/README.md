# Export energy under upward-only and symmetric slew limits

Replay the [TalTech ten-second inverter means](https://data.taltech.ee/records/6hayh-x0h25)
on the same summer support as the [static export-cap study](../pv-export-cap-bias-v1/README.md).
Cap generation at the native resolution, then average the capped data.
All resolutions retain the same cap-only energy. This isolates the
effect of averaging on the ramp constraint.

For a contiguous run with available generation `a[i]` and allowed
change `d` per bin, the greatest feasible export with a symmetric
limit is `min_j(a[j] + d*abs(i-j))`. Every feasible path lies below
each of these cones. Their lower envelope stays within availability,
is nonnegative, and satisfies the adjacent ramp limit. For the
upward-only case use the same envelope with `j <= i`. The first
case uses future values and captures the need to curtail ahead of
available-power drops. Both start and finish at freely chosen
levels on each admitted run.

The primary calculation propagates limits forward and backward.
The audit uses prefix and suffix minima of independently decoded
availability minus and plus the affine ramp. For coarse bins, store
integer sums over `k` native samples. The allowed change in those
sum units is `k*k` times the native-bin limit. All energy totals
can use the native conversion of 360,000 milliwatt bins per Wh.

Averaging any feasible fine path gives a feasible coarser one on
the same run. Thus coarser energy maxima can only rise. No power
is supplied for rejected quarters, and no ramp limit is imposed
across gaps or across source dates. These are retrospective bounds
on export means at one measured site, with household load and
sub-ten-second dynamics outside the model.

Use `python3 -B run_slew.py replay --freeze-sha256 SHA --study-sha256 SHA`
with the recorded pins. Use `audit_slew.py` with the same flags for
the independent source reader and cone calculation.
