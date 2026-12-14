# Auxiliary power only while the TalTech buffer discharges

The first frozen attempt stopped while interpreting the ramp envelope.
This version sums the symmetric export curve before its energy comparison.
The first attempt and original calculation remain archived.
[Failure receipt](../pv-slew-discharge-aux-v1/results/capture-failure.json)

This study keeps the [TalTech export service floor and equipment envelope](../../docs/results/2026/12-03/pv-slew-standby-grid-findings.md).
The stock-side auxiliary consumes a fixed power in each ten-second interval
when AC export exceeds measured generation and zero in other intervals.
It uses instantaneous switching at interval boundaries. Measurements come
from the [TalTech residential dataset](https://data.taltech.ee/records/6hayh-x0h25).

For a constructive retune, invert each archived maximum stock increment
to the largest compatible export. In discharging intervals, reduce that
export ceiling by the candidate auxiliary power down to the generation
level. Apply the greatest ramp-compatible export below these ceilings.
Where discharge continues, the saved AC discharge pays the auxiliary
bill. The resulting maximum stock increment is at least the archived
increment in every interval. At the same capacity and opening, a schedule
can therefore meet the previous reserve and export service if it passes
the per-run energy floor. Search an integer microwatt grid for this
construction's highest passing value.

For a necessary bound on any retune, compute the pointwise export ceiling
under both ramps and the AC converter. If making an interval inactive
would reduce maximum export below the service floor, that interval must
discharge. Inverting its ramp cone also gives a minimum discharge energy.
To bound the count of other active intervals, project any export schedule
down to a no-storage ramp profile. The reduction from this projection is
at most the sum of individual cone effects over the active intervals.
The sum must meet the shortfall of the no-storage envelope. Those two
bounds limit auxiliary energy using generation, export and conversion
loss alone. Attainment of the necessary upper bound needs a feasible
dispatch. No battery end-use or sleep-system behavior was measured.
