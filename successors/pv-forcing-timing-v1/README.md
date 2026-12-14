# Weather timing with photovoltaic calibration held fixed

The earlier comparison fit and evaluated a separate response for each
weather alignment. Here every beginning-calibrated and ending-calibrated
model receives both beginning and ending weather, for steady and memory
responses. Each model retains its coefficient, optimal training strip,
cap and midpoint response. The three chronological evaluation blocks
retain their original observations and segment starts.
[Earlier comparison](../pv-memory-transfer-v1/reference.md) ·
[Source module and five-minute data](https://pvpmc.sandia.gov/datasets/iea-pvps-task-13-module-validation-dataset/)

## Effective weight within an interval

For one fixed calibration, the two recursions have the same memory
coefficient and the same starting temperature. Their weighted mean,
before numerical enclosure, is exactly the recursion driven by the
weighted mean of the two scaled equilibrium inputs at every link. This
interpolates the input **after the calibrated response is evaluated**.
The response can be nonlinear in irradiance and wind.

The reported finite-trace score uses the arithmetic mean of the four
directed ticks for each endpoint prediction. Interpolating those rational
values gives an exact affine error function of the ending-weather
weight. Separate arithmetic checks the unrounded trajectories inside the
tick intervals. The weight describes effective forcing for this model.
It provides no timestamp calibration. Weights above zero use the
ending weather and are retrospective.

## Mean and worst error

The mean and maximum absolute errors are convex piecewise-linear in
the weight. The two smallest minimizing weights are reported for each
block and for one weight common to all three blocks. The audit proves
their optimality and tie rule from the one-sided slopes of the original
absolute errors, with no sampled weight grid.

For the endpoint factorial, the matched beginning-to-ending gain can
be computed by changing forcing first or by changing calibration first.
Averaging these paths gives an exact descriptive timing contribution
and calibration contribution. The difference between the two timing
gains records their interaction. This decomposition applies separately
to each metric, using the original error units.
[Protocol](protocol.json)

Replay `run.py replay --freeze-sha256 HASH` using the pin in the
[verification receipt](../../docs/results/2026/11-25/pv-forcing-timing-verification.json).
