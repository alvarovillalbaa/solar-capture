# Hardware limits and residual PV export loss

The [above-cap study](../pv-slew-free-dispatch-v1/README.md) leaves 11
positive losses across four runs and three round-trip efficiencies.
These cases are recomputed with the converter limit removed, the
finite stock limits removed, and both removed. The other cases
carry forward their complete exports. Every run retains the same
generation input, capped energy target and symmetric slew limit.
[TalTech inverter observations](https://data.taltech.ee/records/6hayh-x0h25)

For the converter ablation, its replacement rating is the larger
of the export cap and the maximum generation bin. Every discharge
is at most export and every charge is at most generation. For the
stock ablation, the replacement opening and closing reserve equals
the sum of generated bin powers and the capacity is twice that
sum, in stock units of milliwatt bins. On a closing path total
charge and discharge are each at most that energy, so these
bounds admit every feasible cyclic schedule. An original
stock-constrained witness can be translated to the new reserve.

The same linear program supplies proposals, and the original
directed rounding rule certifies closing export. After a hardware
limit is relaxed, discard the parent's upper bound on export.
Its feasible witness still gives a lower bound. For relaxed
stock, a second dual proposal gives each bin the same total
increment multiplier. The resulting stock terms telescope to
zero, avoiding amplification of a small rounding residual by
the large artificial stock box. For every bin, the rounded
charge-limit and charging multipliers are scaled downward and
the nonnegative discharge multiplier supplies the remainder.
The box-residual bound remains exact for the resulting weights.

The audit reads the sealed raw projection independently and
reconstructs both the rational upper bounds and feasible stock
paths. It checks all 33 revised cases and seasonal totals.
Only the measured bin means and declared model enter this
comparison. Physical storage, metering and prospective control
remain open.
