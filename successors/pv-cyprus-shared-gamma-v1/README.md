# One thermal coefficient for the Cyprus clock-profile fit

The [samplewise relaxation](../pv-cyprus-clock-profile-v1/README.md)
admits a joint fit within the original residual allowance.
Here every reading must instead share one coefficient between
−0.006 and −0.002 per kelvin. Keep the same 48 episodes and
the same six-label profile with a ±60 W/m² cap.

A fixed coefficient gives a feasible primal witness and an
upper bound on the smallest possible residual. Over a closed
interval of coefficients, relax each reading to its whole
thermal-factor range. The resulting linear program contains
every common-coefficient fit in that interval. Its dual
certificate therefore lower-bounds the required residual
throughout the interval. A cover of all coefficient values
and an attained fixed-coefficient fit enclose the true
minimum over the entire continuous range.

The audit verifies every leaf interval's certificate and
each evaluated fixed coefficient without using the search
or LP solver. A leaf bound strictly above 20 W/m² excludes
the registered target on that interval. An interior or
endpoint common-coefficient witness at or below 20 proves
compatibility. Any remaining precision gap is retained.
[Cyprus archive](https://zenodo.org/records/15779578)

\`\`\`sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_shared.py replay --freeze-sha256 <pin>
python3.12 -B audit_shared.py --freeze-sha256 <pin> --study-sha256 <pin>
\`\`\`

This comparison assesses compatibility of one coefficient
under the declared model. Sensor calibration, causal clock
correction and alternative physical mechanisms remain open.
