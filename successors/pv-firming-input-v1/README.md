# Five-minute DC schedule input for EN-03

This export materializes the matched link tape from the frozen
[EN-01 storage buffer study](../pv-storage-buffer-v1/README.md). Both of its
independent readers reproduce the 2,163 links. The full tape must match the
accepted digest before export. The export preserves its 144 disjoint runs
and four forecast arms. [IEA PVPS Task 13 source data](https://pvpmc.sandia.gov/datasets/iea-pvps-task-13-module-validation-dataset/).

Each link is a row of edge ID, observed start and end DC power, then
forecast end DC power in the declared arm order. Power is W per measured
module. Exact rationals are JSON strings. All links last 300 seconds.
Run boundaries retain the original, timezone-unspecified clock labels,
and modeled ramp rates are W/s. The schedule is affine from the observed
start to the forecast end within each link. The next link starts a new
schedule from its own observed start. Observed endpoints are maximum-power
estimates extracted from I-V sweeps. The intervening generation and
ramp cases are modeled. A support gap ends a run.

The export also carries the accepted lossless knot-level capacities in Wh
as reference checks. EN-03 consumes the versioned JSON and its digest
without loading EN-01 code. Reproduce it with
`python3.12 -B export.py /tmp/pv-firming-input-v1.json`. The destination
must be absent.
