# Charge power for the TalTech export service

This calculation joins the [TalTech export witness](../../docs/results/2026/12-03/pv-slew-grid-stock-findings.md)
to the hash-pinned EN-02 Hakadi recharge envelope. The charge-power
limit may vary independently of the 1,015 W discharge rating. Both
conversion efficiencies remain 90%. The fixed export paths and the
retuned relaxation preserve the original per-run energy floor and
require a return to the opening reserve.

For fixed exports, the sum of clipped charge increments has to replace
the required discharge energy. Invert that sum to find the least charge
rating for every run. Unlimited stock and individual opening reserves
give a necessary bound for the fixed paths.

For retuned export, the original ramp and discharge rating imply a
pointwise export ceiling. Allocate export up to that ceiling from PV
before drawing on storage. If the required export exceeds PV delivery
at the ceiling, the excess is mandatory discharge. The PV above the
ceiling can recharge at most the proposed input rating in any bin.
Allocating less PV directly to export saves a fraction of a unit of
stock and adds a full unit of discharge, so it cannot improve this
relaxed cyclic energy balance. Invert the clipped surplus sum to
obtain the necessary rating. The audit derives an independent shadow
price at the export floor and checks the cap marginal conditions.

Each battery string has two cells. To avoid excluding a design because
two published traces happened at different times, sum their best bounds
before multiplying by the number of strings. A necessary count that
exceeds a proposed count rules out that design within the observation
envelope. A count that passes the inequality still needs a compatible
charge schedule and pack validation.
