# Photovoltaic model ranking by matched daily DC energy

The fixed-coefficient map with its July point-power gain had the
lowest pooled August mean absolute daily energy error, 7.6614 Wh.
It led under every one-date deletion combination with the same
calibration objective. Fitting the July gains to daily energy gave
8.6792 Wh for the lowest pooled August error on the full calendar,
with the power-per-irradiance map in first place.

## Calendar and integration

The protocol pairs consecutive printed five-minute readings on the
same date. Both endpoints must admit all three maps. Linear power
interpolation provides a trapezoidal energy estimate over each admitted
interval. August contributes 2,722 intervals over 31 dates, or 226.8333 h
and 40.7215 kWh of reconstructed DC energy on the common support.
July contributes 1,943 intervals with two rectangular endpoints over
29 dates for the daily-energy calibration objective. Each July gain for
that objective minimizes summed absolute energy error on those dates.
The point-power gains come from the frozen predecessor.

## Full August calendar

Rows use the same August intervals and the full July fit for their
calibration objective. The signed column is modeled minus observed
matched-span energy summed across August.

| July gain objective | Map | Mean absolute daily energy error (Wh) | Signed August energy error (Wh) | Time-weighted power MAE (W) |
| --- | --- | ---: | ---: | ---: |
| Point power | Fixed coefficient | **7.6614** | +30.5534 | 5.639070 |
| Point power | Direct watts | 8.0413 | +61.9652 | 5.636943 |
| Point power | Power per irradiance | 8.0350 | +57.6412 | **5.636345** |
| Daily energy | Fixed coefficient | 8.8691 | −160.2046 | **5.955893** |
| Daily energy | Direct watts | 8.7085 | −161.1254 | 5.989647 |
| Daily energy | Power per irradiance | **8.6792** | −156.5726 | 5.978477 |

The time-weighted metric integrates the absolute linear power residual
before it can cancel within a day. The time-weighted and daily-energy
metrics select different leaders under each calibration objective.
The exact bounds on time-weighted MAE have width at most 0.00000012 W.
The table displays the midpoint of each bound rounded to six decimals.

## Date deletion and endpoint support

Each calibration objective has 30 July roles and 32 August roles,
including the full calendars and each single-date deletion. Counts
below identify the lowest mean absolute daily energy error in each
cohort. All tested cases had a single leader.

| August span cohort | Intervals | Point-power gain leader counts | Daily-energy gain leader counts |
| --- | ---: | --- | --- |
| Pooled | 2,722 | Fixed coefficient 960 | Fixed coefficient 864, power per irradiance 96 |
| Two rectangular endpoints | 2,348 | Fixed coefficient 960 | Fixed coefficient 867, power per irradiance 93 |
| Two added triangle endpoints | 191 | Direct watts 957, fixed coefficient 3 | Direct watts 960 |
| One endpoint of each support type | 183 | Power per irradiance 960 | Power per irradiance 960 |

In the pooled daily-energy fit, dropping one July date changed the
leader in 27 of 29 comparisons on the full August calendar. Dropping
one August date with the July fit unchanged preserved the leader in all
31 comparisons. The full-calendar energy-fit lead was 0.0293 Wh per
scored day over direct watt interpolation.

These errors apply to reconstructed DC energy over matched intervals
from this module and calendar. Missing and unsupported intervals have
no energy estimate here. Meter integration semantics, whole-day yield,
net AC yield and other seasons remain unverified.

The network-denied Gitless export replayed byte-for-byte on Python 3.11.
A separate Python 3.12 implementation audited 6,998 source rows, 180
gains, 7,680 cohort scores and 32,664 absolute residual integrals.
[Protocol](../../../../successors/pv-lab-daily-energy-v1/README.md) ·
[Frozen result](../../../../successors/pv-lab-daily-energy-v1/results/study.json) ·
[Verification](pv-lab-daily-energy-verification.json)
