# Two-node PV numerical correction 1.0.1

This successor separates an active/front proxy node from a rear node under the
same32exposed source histories. It preserves total heat capacity,combined
convection,emissivities,geometry,irradiance and electrical limits. Three authored
internal conductances give96logical variants and288runs over three step sizes.
The32source isothermal comparators are explicitly inherited,not new simulations.

The [protocol](protocol.json) fixes equations,partitions,supports and all slots
before the first new source matrix. The [derivation](reference.md) distinguishes
actual DC extraction at the active node from a rear-temperature electrical
readout diagnostic. Inter-node transfer cancels from the total energy balance.
Accepted-grid extrema remain sampled;they are not continuous temperature bounds.

Run from the owner repository with existing standard-library Python3.11/3.12:

```sh
python3.12 -B -m unittest discover -s successors/two-node-pv-v1.0.1/tests/unit
python3.12 -B successors/two-node-pv-v1.0.1/study.py seal
python3.12 -B successors/two-node-pv-v1.0.1/study.py capture --freeze-sha256 FREEZE
python3.12 -B successors/two-node-pv-v1.0.1/study.py audit --freeze-sha256 FREEZE --study-sha256 STUDY
python3.12 -B successors/two-node-pv-v1.0.1/study.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3.12 -B successors/two-node-pv-v1.0.1/study.py audit-replay --freeze-sha256 FREEZE --study-sha256 STUDY --audit-sha256 AUDIT
```

First artifacts are exclusive and externally hash-bound. Independent controls
cannot erase primary numerical failures. Frozen corrections require a successor
retaining the first outcome. No new observation,layer-stack calibration,measured
sensor mapping,material qualification,annual yield or operating authority is
introduced. Source export and fresh installation remain storage-gated.


This version preserves the [first two-node outcome](../two-node-pv-v1/results/study.json)
with its seven failed rear-temperature refinements and two independent failures.
All primary and reference steps are divided by four with unchanged physical
inputs and support gates. Actual steps are checked under explicit 150,000/250,000
primary/reference CPU-step budgets; no installation or storage reserve is overridden.

