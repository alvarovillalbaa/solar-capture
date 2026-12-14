# Causal five-minute bands for ten-second PV output

Forecast sequences of ten-second mean AC power on the same Estonian
residential inverter as the [sampling study](../pv-ten-second-ramps-v1/README.md).
This successor binds that study's approved projection. The signal is the
nonnegative part of aggregate inverter AC power and retains missing phase
readings. The archive records a 4.2 kW inverter. June 1–15 develop the
deviation templates, June 16–30 calibrate their scale, and July and August
evaluate frozen choices. The preceding study has already used this archive
for a different comparison.
[TalTech dataset, CC BY 4.0](https://doi.org/10.48726/6hayh-x0h25) ·
[Data descriptor](https://doi.org/10.1038/s41597-025-04747-w).

Issue a forecast at each five-minute origin from 00:05 through 23:55 in
the source clock. The last completed ten-second mean is the persistence
center. None of the future means, including the mean tagged at the
origin, appears among the inputs. A full previous five minutes of
history is required for all arms. Missing future means leave the forecast
unscored and visible in the denominators.

Compare three templates:

- A symmetric cone widening at a constant rate.
- One pooled template with separate upward and downward widths at each
  horizon. The widths are the development nearest-rank 90th percentiles
  of the corresponding nonnegative deviations from persistence, with a
  10 W floor and a cumulative maximum across horizons.
- The same template construction fitted separately for variable, quiet
  low and quiet generating history. Variable means at least 210 W
  peak-to-peak range in the previous 30 means. A quiet history with
  last mean below 210 W is low. An absent development class uses the
  pooled template.

For each template use the maximum normalized directional deviation across
all thirty target means and all complete forecasts on each calibration day.
Select one scale by the rank ceiling of 0.90 times one plus the number of
calibration days. A day counts as covered when every complete target
sequence in that day stays within its band. Missing data are counted
separately. These data supply chronological holdout evidence at one site.

Intersect the resulting bands with nonnegative power, then evaluate no
upper cap, the 4,200 W nameplate and an authored 4,620 W cap separately.
The anchor must fit within a capped case to issue its band. A target
above the tested cap counts as a miss. This separates the cap assumption
from estimation of temporal deviations. Band width at horizon 15
represents the mean available after 150 seconds. Integrating both band
endpoints over the 30 bins gives a conservative outer interval for
five-minute energy. The active evaluation subset has at least one target
mean at or above 210 W. Active status is used in reporting.

The primary comparison uses the 4,620 W case. The conditioned arm has
to narrow the active median width and cover at least as many held-out
days as the constant-rate arm. The output retains days and window
starts for every miss or cap refusal. The tested caps are model
assumptions. The study concerns ten-second mean AC power at one site.

```sh
python3.12 -B run.py replay --freeze-sha256 <digest-from-verification>
```
