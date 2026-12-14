# Irradiance adjustment required at the Cyprus 17:00 label

The [preceding alignment study](../pv-cyprus-channel-delay-v1/README.md)
keeps 18 August episodes with no common irradiance lag when samples
share their adjustments. Here keep the printed labels fixed and
ask which irradiance magnitude perturbations can recover the same
two-channel scale continuity. Compare the six observed labels
16:15–17:30. A second set uses all 30 June days at the same clock
labels, retaining any support refusal. August alone selects each
candidate to apply to the June controls.
[Cyprus archive](https://zenodo.org/records/15779578)

Use Pdc and the recorded Vdc × Idc product with independent ±10 W
readout shifts. Both channels at each label share a single adjusted
irradiance and temperature factor. Each channel's effective scale
can change by at most ±5% between labels. Retain ±1 K temperature
adjustment and evaluate the fixed coefficient and the wider
per-sample coefficient from the parent. The wider arm lets each
label choose its own coefficient. Adjusted irradiance is at least
1 W/m², including when uncertainty reaches zero light.

The free arm finds the smallest symmetric irradiance halfwidth R
around the recorded value, independently realized at each label.
The other arms retain ±20 W/m² residual adjustment and add a clock
profile that is the same across days. A pulse changes only 17:00.
A step changes 17:00 and the next two labels. The additive
correction is in W/m², with unrestricted sign. The relative
correction multiplies each affected irradiance by 1 + r with
r ≥ −1. These are one-parameter correction families.

For fixed electrical boxes, the inherited scale-ratio graph gives
exact shortest path products d(i,j). The denominator B of each
label is irradiance times the temperature factor. Its upper bound
uses the upper light and temperature endpoints. Its lower bound
uses the larger of the fixed irradiance floor and the lower light
endpoint, times the lower temperature factor. The tight interval
for B is continuous with positive endpoints. The two-channel and
chronological scale inequalities are feasible exactly when

    (p_j − dp) B_i,min ≤ d(i,j) (p_i + dp) B_j,max

for all ordered channel nodes and the graph has no cycle below
one. The lower denominator uses a maximum, so impose the inequality
for both terms. For each fixed family, every condition is affine
in the one parameter. This gives a closed interval or an
incompatibility, with exact active constraints. Common feasibility
uses the intersection across all discovery episodes. Count maximum
simultaneous August compatibility even if that intersection is empty
and evaluate that candidate on admitted June controls.

The runtime exports the assignments at the minimum halfwidth and
at the candidate common corrections. These verify both electrical
channels using one adjusted denominator per label. The separate
audit recomputes path products by path length, intersects signed
inequalities independently, and checks all saved assignments.

    python3 -B -m unittest discover -s tests
    python3 -B run.py seal
    python3 -B run.py capture --freeze-sha256 FREEZE
    python3 -B run.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
    python3 -B audit.py --freeze-sha256 FREEZE --study-sha256 STUDY

Seal and capture apply to a fresh version only. Replay and audit
are read-only. The widest coefficient arm is a relaxation of one
shared coefficient. Compatibility quantifies adjustments that can
explain the recorded scale; simultaneous true irradiance, sensor
calibration, and shading remain unmeasured.
