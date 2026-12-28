# Retuning August 29 at the minimum TalTech charge rating

The [charger-threshold study](../pv-hakadi-charge-threshold-v1/README.md)
certifies the exact minimum to meet the June 22 export floor. At that
charger, a contiguous interval on August 29 forces 54.338408 Wh when
its export path is fixed. This successor allows an exact redistribution
of August 29 export and keeps the June 22 witness and other 98 profiles.

The reference waveform is reconstructed from the archived stock path.
Stock loss specifies export exactly in discharging bins. Below the
charging limit, the stock gain also specifies export. In clipped charging
bins, it gives an upper limit on export. The greatest ramp-feasible
minorant of those ceilings is a reference waveform with exactly the same
stock increments. The code checks that equivalence against every bin.

Lower the maximum export inside the critical cut, and allow additional
export only during positive-stock bins elsewhere, up to contemporaneous
generation. The largest ramp-feasible minorant is found by applying both
directional limits. For each receiver increase, larger decrements of the
donor ceiling can only lower total export. The milliwatt search can thus
bracket the floor and interpolate between the last two waveforms. The
exact stock check on each candidate incorporates any curtailment.

The independent audit reconstructs source bins through the literal
reader, computes the ramp envelope using prefix and suffix cones,
recomputes stock from explicit power gaps and verifies terminal stock
at both opening endpoints. The 98 retained runs also establish a
capacity lower bound valid for any choice of the other two profiles.

```sh
python3.12 -B successors/pv-hakadi-august-retune-v1/run_august_retune.py seal
python3.12 -B successors/pv-hakadi-august-retune-v1/run_august_retune.py capture --freeze-sha256 FREEZE_PIN
python3.12 -B successors/pv-hakadi-august-retune-v1/verify_export.py --freeze-sha256 FREEZE_PIN --study-sha256 STUDY_PIN --replay-python PYTHON_311 --audit-python PYTHON_312
```

Seal and capture are exclusive writes. Replay and audit take the
existing pins and use only already-bound source and prior evidence.
