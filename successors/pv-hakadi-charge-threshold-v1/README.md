# Minimum TalTech charge rating at the first modeled Hakadi count

The [count study](../pv-hakadi-retuned-count-v1/README.md)
excludes 78 strings and supplies a 79-string witness at the 1,015 W
AC charge ceiling. Here the charge rating varies while the symmetric
export ramp, export cap, discharge rating, export floors and conversion
efficiencies are fixed. The June 22 run can retune. Every other run
keeps its archived export schedule.

The best cyclic export is monotone and concave in the charge rating.
A blend of any two feasible export profiles and their charge ceilings
preserves the affine ramp and export constraints. Available stock
increment is the minimum of three affine functions of export and charge,
so its sum on the blend is at least the blended sum. This proves
concavity without assuming that a change in charger rating scales the
export waveform. If an exact support attains the floor at one ceiling
and strictly exceeds it at a higher ceiling, any smaller feasible
ceiling would, by concavity, force a strict surplus at the claimed root.

Start with the separately proved exclusion and witness and locate adjacent
integer-milliwatt boundaries. Test the point where their objective chord
intersects the floor. When necessary, refine to an adjacent microwatt pair.
For each retained support, scale the power coordinates to an integer grid
that exactly represents the tested rational charge rating. The independent
audit uses the literal source bins and local supergradient and ramp-normal
certificates for the weighted objective. It then verifies the blended
cyclic profiles and finite stock endpoints.

The required terminal power per string uses the inherited 90% charging
efficiency. Comparing it to the measured envelope gives a uniform
power-reduction sensitivity under this availability model. The observed
envelope is an upper bound from two independently charged cells.

```sh
python3.12 -B successors/pv-hakadi-charge-threshold-v1/run_charge_threshold.py seal
python3.12 -B successors/pv-hakadi-charge-threshold-v1/run_charge_threshold.py capture --freeze-sha256 FREEZE_PIN
python3.12 -B successors/pv-hakadi-charge-threshold-v1/verify_export.py --freeze-sha256 FREEZE_PIN --study-sha256 STUDY_PIN --replay-python PYTHON_311 --audit-python PYTHON_312
```

Seal and capture are exclusive writes. Use the existing pins to
replay or audit the first capture.
