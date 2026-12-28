# Daily energy error on matched five-minute PV spans

The [day-deletion study](../pv-lab-calendar-stability-v1/README.md)
compares pointwise power errors. This successor also compares
DC energy reconstructed between consecutive admitted readings.
A span must join consecutive source rows at the original 300 s
spacing, within a single printed date, with predictions for all
three maps at both ends. The pooled cohort contains the rectangular,
added triangle and mixed-support spans. Rejected rows break spans.

Use the trapezoidal integral of power between the endpoints. This is
a linear reconstruction of power over the matched periods. The sum
over an August date gives matched-span energy for that date. Score
the mean of the absolute daily energy errors, the signed accumulated
error, and the total observed matched-span energy. On the full
calibration and evaluation calendars, also integrate the absolute
linearly interpolated power residual. For opposite endpoint signs,
split at its exact zero. Round each absolute integral outward to
one hundred-millionth of a Wh before accumulation.

The fixed point-power gains come from the verified day-deletion study.
The energy-calibrated gains minimize the sum of absolute daily
energy errors on July spans with two rectangular endpoints.
Both methods freeze a separate gain per map for all July dates and
each one-date deletion. No August readings enter calibration.
August scores use the full evaluation calendar and each one-date
deletion. An empty support or date has no ranked energy score.
The audit independently reads timestamps and matrix values, checks
the July gains and reconstructs every August score.

These are reconstructed interval and daily DC errors on matched
parts of one measured module's record. Full-day yield, actual meter
interval semantics, net AC performance and seasonal transfer remain
separate questions.
