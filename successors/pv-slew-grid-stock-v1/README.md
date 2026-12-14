# Reoptimizing the TalTech dispatch at discrete cutoff stock limits

This study uses the [EN-03 cutoff-grid resource join](../../../energy-orchestration/successors/solar-hakadi-grid-stock-v1/README.md)
to select three lower storage targets for the same 100 TalTech
runs. The starting dispatch is the verified 54.744 Wh witness.
Only the EN-03 result and verification JSON enter from the
other repository.
[TalTech measured data](https://data.taltech.ee/records/6hayh-x0h25) ·
[Prior solar witness](../pv-slew-hakadi-threshold-v1.1/README.md)

Each target uses the lower endpoint of the cell stock enclosure,
rounded down to 1 mWh. The common opening leaves the previously
certified June 22 headroom and the same reserve at the end of
each run. A numerical optimizer proposes updated export only for
runs that exceed a stock bound. An accepted path meets the
original 1,015 W converter rating, 2.1 kW export cap, 420 W/min
symmetric ramp, 90% efficiency each way and 1 mWh per-run export
tolerance. The first capture retains solver statuses and proposed
export paths. Replay and the separate stock audit use standard
library arithmetic and replay the proposals under the original
constraints.

The resulting capacity upper bound can admit registered grid
combinations whose stock lower bound is large enough. The prior
necessary capacity remains in force. These are retrospective
full-preview schedules. Causal realization and hardware behavior
require separate validation.
