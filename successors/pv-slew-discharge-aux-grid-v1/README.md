# Fixed exports and discharge auxiliary power at the cell capacity limits

This calculation narrows the fixed-export result of the
[discharge-only study](../pv-slew-discharge-aux-v1.1/README.md).
It uses the original deliverable capacity and the three stock lower bounds
associated with the six smaller Hakadi settings. For each archived profile,
the auxiliary is active exactly where the original increment is negative.
Those are the bins where the AC converter draws from the store for export.
An interval deficit grows by the auxiliary energy times the count of active
bins. Exact prefix, suffix and internal deficit cuts therefore identify the
largest acceptable draw at a given capacity. The limiting cut is tight at
the returned draw. A separate ledger replays both common opening endpoints
at every attained capacity threshold.
