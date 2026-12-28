# Reserve sufficient closing headroom at the smaller string-count threshold

The [first threshold study](../pv-slew-hakadi-threshold-v1/README.md)
retains the failed centered-opening proposal for June 22. Its other
revised proposals establish sufficient capacity for 105 strings at
1C. The 55-string 2C threshold is still above the previous necessary
bound and below the sufficient witness.

At the same 2C trial capacity, subtract the exact retained June 22
headroom cut and round the remainder down to 0.001 Wh. Use that result
as the common opening for the next trial. Reuse the current dispatch
for every run that fits the resulting stock boundaries. Apply the
same per-run export floor, converter ratings and ramp to each new
proposal, with a separate solver attempt for each run. Preserve both
trials and certify closure in exact arithmetic across all 100 runs.
