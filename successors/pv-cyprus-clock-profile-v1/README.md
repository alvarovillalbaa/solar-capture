# Common irradiance profiles at the recorded Cyprus clock labels

The one-parameter [magnitude study](../pv-cyprus-irradiance-bias-v1/README.md)
leaves some August episodes incompatible. Give each selected
label its own additive correction b, shared across days and
bounded by a peak magnitude. Keep the same two electrical
channels, thermal boxes and continuity requirement. Each day
and each label also has an independent residual in ±r around
its adjusted irradiance. Find the smallest r.
[Cyprus archive](https://zenodo.org/records/15779578)

For a pair of channel nodes at labels i and j, the exact
graph constraint has the form

    a max(F, G_i + b_i - r) <= G_j + b_j + r

where a is positive and F is the inherited positive irradiance
floor. Impose both terms separately and keep upper irradiance
at least F. This produces a linear program with at most
seven variables. Write each supported correction as
x minus its cap so x is nonnegative. Write r as
140 minus t, with t nonnegative. The all-zero transformed
vector is feasible even when a supported bias is at its
negative cap. Maximizing t is equivalent to minimizing r.

Solve a bounded rational relaxation with only the box
constraints, then add a most violated episode constraint
until the primal solution satisfies all episodes. The
nonnegative dual multipliers from the final relaxation
certify the optimum for the entire system. The audit
reads the same source rows independently, builds graph
closure by path length, verifies every primal constraint
and checks the small dual certificate in exact arithmetic.

The original comparison uses 18 preselected August episodes
and 30 June calendar controls. A profile selected on August
is evaluated unchanged on June. A separate joint fit gives
the best mathematical compromise across both cohorts. The
result concerns common corrections in the specified families
and may leave other profiles at the same minimum.

\`\`\`sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_profile.py replay --freeze-sha256 <pin>
python3.12 -B audit_profile.py --freeze-sha256 <pin> --study-sha256 <pin>
\`\`\`

Clock calibration, irradiance bias, shading and electrical
controls are physical explanations that these fits leave open.
