# A ramp-scaled lower DC forecast covers 29 of 31 August days

On the Cyprus test-bed archive, a July-calibrated margin that grows with
the recent irradiance change covered **29 of 31 August days**. The fixed
daily margin covered 28. The ramp-scaled forecast raised the mean lower
forecast from **358.15 to 407.77 W**, a gain of **49.62 W** across the
1,246 admitted fifteen-minute links. Both use the same frozen June-trained
irradiance and point-power forecast.
[University of Cyprus archive](https://zenodo.org/records/15779578) ·
[Frozen protocol](../../../../successors/pv-cyprus-dc-floor-v1/protocol.json)

| Calibration unit and forecast | August days covered | August links covered | Mean lower forecast (W) | Largest shortfall (W) | Zero lower forecasts |
| --- | ---: | ---: | ---: | ---: | ---: |
| Individual links, common margin | 4/31 | 1,169/1,246 | 687.70 | 552.87 | 0 |
| Daily maxima, common margin | 28/31 | 1,243/1,246 | 358.15 | 213.52 | 148 |
| Daily maxima, ramp-scaled margin | 29/31 | 1,244/1,246 | 407.77 | 73.87 | 156 |
| Daily maxima, measured-origin DC persistence | 28/31 | 1,243/1,246 | 333.56 | 228.10 | 208 |

A day is covered when each evaluated DC point meets its lower forecast.
The ramp-scaled and fixed daily margins both covered 27 days. Only the
ramp-scaled rule covered August 6 and 24. Only the fixed rule covered
August 5. Both missed August 28. The ramp-scaled margin gave eight more
zero lower forecasts and reduced the largest shortfall from 213.52 to
73.87 W. Its higher average therefore coexists with a lower forecast at
some origins.
[All August day results](../../../../successors/pv-cyprus-dc-floor-v1/results/study.json)

## What was calibrated

The July archive provides 1,306 links over 31 days. The fixed daily
margin is 412.72 W at rank 29 of the daily maximum overestimates. The
scaled arm divides each overestimate by one plus the previous 15-minute
irradiance change in units of 100 W/m² before taking daily maxima. It
uses the magnitude of that change and the same rank. At issue time the
normalized margin is multiplied by the scale calculated from the two
available irradiance readings. This changes the margin while keeping the
point forecast fixed. The July calibration was saved before August
evaluation, and the study reproduces the complete inherited irradiance
tape and ending-calibrated DC error metrics.
[Frozen July calibration](../../../../successors/pv-cyprus-dc-floor-v1/results/calibration.json) ·
[Verification](pv-cyprus-dc-floor-verification.json)

These are retrospective results for admitted point-label DC values at
one installation. Complete-case screening and an origin irradiance
threshold of 200 W/m² define the scored links. Calibration days may be
time-dependent, and neither the timestamp-window semantics nor sensor
arrival latency has been confirmed. Coverage in other seasons, at other
sites, and for delivered AC energy remains open.
