# Measuring power with an incomplete laboratory matrix

The [preceding August comparison](../pv-lab-matrix-v1/README.md)
requires every corner used by a two-axis interpolation to be
measured. This study retains that interpolation on its existing
support. When a local rectangle has exactly three measured
corners, it also admits queries inside their triangle. It uses
the three barycentric weights and never assigns a value to the
missing corner. Queries on observed single axes or at exact
knots use the original rule. All comparisons retain the reported
matrix axes, 100–1,100 W/m² and 15–75 °C.

The analysis scores the same measured points for three DC maps.
The first multiplies the interpolated 25 °C power by the
published fixed temperature response. The second interpolates
watts. The third interpolates watts per unit irradiance and
multiplies by the query irradiance. With a sparse rectangle
the two matrix maps use the same local triangle. This comparison
uses contemporaneous plane-of-array irradiance and measured
module backside temperature, with the I-V maximum power as target.
The row ledger retains missing readings, negative power, support
exclusions and the distinction between rectangular and added
triangular support. It does not impose a preceding-link mask.

Each map has an unscaled comparison and a one-factor calibration.
The latter minimizes absolute error on only the July rectangular
cohort. For positive map values p and measured y, the loss equals
p times the absolute distance between the factor and y/p. The
lower weighted median of y/p, with p as weight, gives the fit.
These three factors are frozen for both August support classes.
The audit checks weighted median conditions and independently
calculates the prediction weights and residuals. Monthly and
daily scores preserve the sign of the power residuals.

The source is one module at one site. July and August were
previously used elsewhere in the workspace. The chronological
calibration here leaves August responses outside the gain fit.
Five-minute timestamps describe I-V observations, without
establishing an interval-energy boundary. Sensor alignment,
active cell temperature, seasonal transfer and AC energy
remain separate.
[IEA PVPS Task 13 source](https://pvpmc.sandia.gov/datasets/iea-pvps-task-13-module-validation-dataset/)
