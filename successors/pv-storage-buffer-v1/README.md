# Energy buffers for rolling PV schedules

This study binds the [August matrix comparison](../pv-lab-matrix-v1/README.md)
and reuses its common support. At each five-minute origin all four
forecasts have the same measured maximum-power point and use their
own estimate of the next point. Planned interval energy is the
trapezoid through those points. The reference uses both observed
points. The schedule represents a sequence of refreshed five-minute
forecasts. Gaps and excluded observations end the previous run.

## Exact capacity at the sampled knots

Write `P0` and `P1` for the two observed powers and `T` for elapsed
seconds. Under the sensitivity assumption that power is nonnegative
and its absolute ramp never exceeds `R` watts per second, the
pointwise maximum is the lesser of `P0+Rt` and `P1+R(T-t)`.
The minimum is the greater of zero, `P0-Rt` and `P1-R(T-t)`.
Both curves themselves obey the endpoint and ramp constraints.
Their integrals bound the interval energy exactly. Joining the
extremal paths at the shared measured endpoints preserves feasibility
across an admitted run.

Subtract each scheduled interval's Wh from the two endpoint-integral
bounds. At each sampled knot, summing these quantities gives lower
and upper cumulative net energy. Let `m` be the minimum lower
prefix and `M` the maximum upper prefix, including the initial zero.
Every schedule can be served on the stated idealized buffer at the
sampled knots with initial stock `-m` and capacity `M-m`. The two
extremal paths bind both bounds, which proves any common initial
stock and capacity must meet those limits. The same formula with
equal lower and upper energies yields the sample-linear capacity.

The two ramp scenarios use the largest observed secant in a run
with a floor of 1 W/min, then twice that rate. These scenarios
bound the model conditional on the assigned ramp. The underlying
measurements in the [IEA PVPS Task 13 dataset](https://pvpmc.sandia.gov/datasets/iea-pvps-task-13-module-validation-dataset/)
are maximum-power estimates from I-V sweeps, so between-sweep energy
and ramp validity require separate measurement. The reported Wh
apply to the measured module and a lossless buffer at the sampled
knots. Inverter losses, power limits, real delivery and stock carry
across gaps require a different model.

## Replay

Use the freeze digest from the
[owner receipt](../../docs/results/2026/11-25/pv-storage-buffer-verification.json).

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 <recorded-freeze-sha256>
```
