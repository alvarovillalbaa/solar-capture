# Stability of the laboratory PV map rankings outdoors

The [sparse-matrix study](../pv-sparse-lab-transfer-v1/README.md) found
less than 0.009 W between the three pooled August mean absolute
errors. This version keeps its July gains, August rows and predictions.
It also scores each of the measured support classes and six regimes
crossing 400 and 800 W/m² of plane-of-array irradiance with 50 °C of
back-of-module temperature. A row exactly at a boundary enters the
upper regime.
[IEA PVPS Task 13 source](https://pvpmc.sandia.gov/datasets/iea-pvps-task-13-module-validation-dataset/)

For two calibrations, let `u` and `v` be their respective power
residuals on one reading. Adding an offset `s` to the measured
reference changes the error difference to `abs(u-s)-abs(v-s)`.
It is monotone between `u` and `v` and constant outside them.
With independent bounded offsets, the endpoint of each row's
allowed interval that moves the initial ranking toward a tie
therefore gives the exact aggregate extreme. With a common
offset, sum the same differences with one shared `s`.

For each direction, the aggregate is linear between residual
knots. The solver walks those knots with exact slope changes to
find the first tie, including a tie at a knot. The audit evaluates
the corresponding sums of absolute distances at every necessary
boundary using sorted prefix sums. The observed sign and
attainment together determine the minimum radius. The allowed
offsets form connected sets, so an opposite sign implies an
earlier tie. An offset at the tie radius can leave the error
ordering tied without making the opposite ordering strict.

The perturbation applies to August reference power with the
predictions and membership held fixed. This is a retrospective
robustness threshold. The archive provides neither a calibrated
uncertainty bound for that perturbation nor a new site, module
or season. Five-minute timestamps label the individual I-V
measurements used here.
