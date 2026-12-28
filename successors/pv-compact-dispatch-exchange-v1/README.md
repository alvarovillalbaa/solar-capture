# Quarter-hour photovoltaic summaries for dispatch evidence

This export attaches source-clock date and quarter-hour order to the
[sealed EN-01 summary method](../pv-export-summary-bounds-v1/README.md).
Each of the 92 source dates has 95 positions. A null means that the
91 required ten-second tags were incomplete. The last quarter-hour
of each date remains outside the inherited coverage. Accepted positions
summarize 90 ten-second AC means with negative signed values floored
at zero. [TalTech source](https://data.taltech.ee/records/6hayh-x0h25)

Each accepted position is an array with the total of the 90 milliwatt
values, their attained minimum and maximum in mW, and the occupied
residual bands. A band entry is `[band_index, count, power_sum_mW]`.
Band index zero begins at 0 mW. The width is 256,000 mW and its
inclusive upper endpoint is one mW below the next band's start.
One occurrence of each attained extreme is reserved before forming
band counts. For a constant block the extrema already specify
all 90 positions and the band array is empty. The 4,620 W maximum
is the inherited modeled support. Energy in Wh is a sum of mW
values divided by 360,000 at ten-second cadence.

The export verifies the complete summer quarter count, total
recorded AC energy and occupied 256 W band records against the
sealed EN-01 study. A second reader reconstructs the date and slot
support from the literal projected CSV and checks every record.
The payload carries the producer study, receipt, projection hash,
units and schema version. It preserves counts and exact sums
without exposing the ordering of samples inside a quarter-hour.

This is a local derived artifact. External redistribution rights
and the use of completed quarter-hour summaries as live forecasts
remain unresolved. The EN-03 consumer binds the exact payload.
[FND-01 envelope](artifact-manifest.json) ·
[Producer verification](../../docs/results/2026/11-27/pv-compact-dispatch-exchange-verification.json)
