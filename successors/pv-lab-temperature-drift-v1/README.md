# Relative August back-of-module temperature offset

How far can a common hypothetical August temperature offset move the paired
photovoltaic map ranking while every scored observation stays inside measured
laboratory support? The [protocol](protocol.json) fixes the offset interval and
the evidence inherited from the verified [date gain study](../pv-lab-day-gain-v1/README.md).

Add the same offset to every August `Tbom` input. Retain the July gains and
printed August irradiance, observed power, timestamps and nominal admission.
The stable subset comprises only nominally admitted points supported at every
offset, including both boundaries. This excludes newly admitted points.
At fixed irradiance, support and interpolation can change only at a published
temperature knot or where the vertical trajectory meets a triangle edge.
Within each supported piece the three predictions are affine in the offset.

The study scores pooled instantaneous MAE in W and mean absolute daily matched
energy error in Wh under both July gain fits. Integrate only original adjacent
five-minute points within each printed date, using trapezoids with two stable
endpoints. Take the absolute daily residual after summing each date's signed
span residuals. Trace all pairwise ties exactly, including boundary ties and
coincident intervals. The nominal full-support scores show how the fixed
subset changes the zero-offset comparison.

This is a deterministic stress test of an existing transfer comparison on one
archived module and month. The ±2 °C envelope is a study assumption. Independent
sensor measurements would be necessary to estimate actual bias or uncertainty.
The daily figures refer to the matched intervals within each date.

[Findings](../../docs/results/2026/12-04/pv-lab-temperature-drift-findings.md) ·
[Verification](../../docs/results/2026/12-04/pv-lab-temperature-drift-verification.json)
