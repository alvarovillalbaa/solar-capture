# Standby draw at the TalTech cutoff-grid capacity limits

This successor reuses the 100 archived export schedules verified at about
54.302 Wh of deliverable capacity. It imports the six newly closed Hakadi
cutoff settings through the same pinned JSON result from EN-03. The measured
TalTech generation path, export profiles, converter ratings and two 90%
efficiencies remain fixed for the primary calculation. A constant modeled
auxiliary draw subtracts energy from the deliverable-stock ledger in every
ten-second interval. The auxiliary uses a stock-side connection. Its demand
is additional to the power that crosses the AC converter.
[TalTech measured data](https://data.taltech.ee/records/6hayh-x0h25) ·
[Prior dispatch witness](../../docs/results/2026/12-03/pv-slew-grid-stock-findings.md)

A run must have nonnegative total stock addition before curtailment. The
largest prefix deficit imposes a minimum opening. The largest suffix deficit
imposes a minimum closing headroom. The largest deficit on any internal
interval requires that much capacity. The common opening uses the worst
prefix and suffix across all runs. Each deficit over `n` intervals increases
by exactly `n` times the standby energy per interval. Any violated constraint
therefore gives an exact smaller upper bound on standby. The search ends
with an attaining reserve and a tight constraint excluding larger draw.

For a bound that also applies to retuned exports, use the pointwise
converter-limited ramp envelope for each interval, but drop joint ramp
constraints and finite-stock constraints. At each interval, export first uses
generation above the effective charge limit, then displaces charge at the
round-trip efficiency, then draws energy from storage. Ordering those three
marginal costs gives the most stock gain possible while meeting the per-run
export floor in the relaxed problem. An independent audit minimizes the
separable support bound over the three marginal prices. This provides a
necessary limit for retuned operation. The measured input is PV generation.
The upgraded dispatch, cell pairing and auxiliary are modeled.
