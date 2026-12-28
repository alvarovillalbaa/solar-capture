# TalTech dispatch at integer-string stock thresholds

The [EN-03 integer sizing study](../../../energy-orchestration/successors/solar-hakadi-string-count-v1/README.md)
gives conservative AC-deliverable stock thresholds below the
[70 Wh TalTech witness](../pv-slew-stock-reoptimization-v1.1/README.md).
Test the thresholds for 55 reconstructed 2C strings and 105 reconstructed
1C strings, in increasing capacity order. Round each threshold down to
the nearest 0.001 Wh and set common opening and closing stock to half
the trial capacity. The 100 runs, 1,015 W converter, 90% efficiencies,
ramp constraints and 1 mWh per-run shortfall allowance stay fixed.

Try separate feasibility proposals only for runs whose current witness
violates a stock cut at the trial capacity and opening. Accept only paths
that pass exact energy, power, ramp and reserve checks. A successful
smaller witness also serves a larger capacity threshold. Archive each
numerical attempt. A failed trial with one common opening gives
no impossibility result over other openings or export profiles.

The independent audit reconstructs the stock ledger for every run at
both ends of the final common opening interval. This stock result is
for archival retrospective export and supplies no hardware validation
of the EN-03 string model.
