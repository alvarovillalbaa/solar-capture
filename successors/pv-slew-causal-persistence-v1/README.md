# Causal persistence and the export ramp

The preceding benchmark gave the controller both the current ten-second
mean and exact future means. This successor starts each observed run at
zero export. Each decision receives just the last completed capped AC
mean from the same run and the last realized export. It shares the
2.1 kW export cap and 70 W step with the preceding no-storage study.

The first strategy calibrates persistence against the current
availability. The second calibrates against the largest current export
compatible with a feasible descent on the realized future sequence.
With capped availability `a[j]` and step `d`, that label is
`b[i] = min(a[j] + (j-i)*d for j >= i)` inside an observed run.
It is a retrospective label for fitting and scoring. The persistence
target in either arm is `max(0, a[i-1] - margin)`. Margin ranks are
fixed before evaluation using June residuals at positive lagged
availability. July and August use those margins without adaptation.

The ramp-constrained request is the projection of the target onto the
interval from the previous realized export minus `d` to that export
plus `d`, floored by zero. The available mean might be below the
request. The replay clips to availability, records the resulting
downward violation if it misses the ramp floor, and starts the next
decision from that realized export. Requested and realized export
have separate energy totals and are both covered by the path hash.

If every target stays at or below its retrospective descent label,
the request obeys the cap and both ramp directions. Successive descent
labels can drop by at most `d`, so the ramp floor is no higher than
the current label whenever the previous export was within its label.
A target above the descent label is an exposure, and only the
realized drop determines whether a violation occurred. A sum of local
ramp-floor deficits is a diagnostic conditional on the realized past,
without implying a buffer size or a feasible injection schedule.

Use paired monthly and pooled comparisons on the same interval
support. The nonzero-history denominator excludes zero-persistence
predictions from the calibration ranks. The evaluation reuses the
same archive as earlier work, across disjoint calibration and
evaluation dates. Exact replay alone provides no field qualification.

Run `run_persistence.py seal`, then `capture --freeze-sha256 HASH`.
Use `replay` and `audit` with that method hash and the external
`--study-sha256` hash. The audit reconstructs the source support,
labels, empirical ranks and dispatched paths independently.
