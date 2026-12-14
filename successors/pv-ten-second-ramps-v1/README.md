# Ramps and energy missed by five-minute PV snapshots

This study uses June, July and August 2023 from the Tallinn University
of Technology public recording by Sayeed Hasan, Andrei Blinov, Andrii
Chub and Dmitri Vinnikov. The site is a 5 kW rooftop array connected to
a 4.2 kW three-phase inverter. Use the author's June–August PV logger
files that resample to ten seconds and leave missing values blank.
The projection keeps only time and signed aggregate inverter AC power.
[Dataset, version v1, CC BY 4.0](https://doi.org/10.48726/6hayh-x0h25) ·
[Data descriptor](https://doi.org/10.1038/s41597-025-04747-w).

Require all 30 ten-second means and a right-hand anchor for each native
five-minute grid block through 23:50. Missing phases make a bin missing.
Admit dates by source-clock labels. Count and exclude any trailing bin
outside the registered months.
Conversion to positive generation floors the sum of signed phase means
at zero. Summing the 30 ten-second means gives the reference energy
under the left-label convention of the publisher's resampling. Treat
the first and next five-minute tag as snapshots for the coarse model.
An interpolation across those two tags gives the coarse energy. For
power mismatch, compare the reference mean of each bin and the mean
of that same affine interpolation within the bin. The interpolation
uses the future endpoint, as a diagnostic with both endpoints supplied.

For each day define the modeled ramp as the largest observed five-minute
secant over its complete windows, floored at 1 W/min. Compare the largest
ten-second secant in every window with that ramp and twice that ramp.
Also compare the native tags with the pointwise cones joining the coarse
anchors. Envelope membership and a bound on adjacent fine secants are
separate measurements. The fine measurements are already ten-second mean
power. Adjacent observed secants of unsaturated time-averaged power are
lower bounds on any time-aligned physical Lipschitz rate of the underlying
power. The measured maxima leave sub-ten-second transients unresolved.

The June calibration multiplier is the smallest constant at least 1
that covers all complete June windows when multiplied by each day's
coarse ramp. Apply it unchanged in July and August. The coarse ramp
uses retrospective data from the tested day. Report the complete cohort
alongside the active subset, defined by at least one native bin mean of
210 W or more. Count 420 W exceedances for the absolute ten-second
mean mismatch. These thresholds are 5% and 10% of inverter rating.

A complete five-minute energy block uses 30 measured means, in the
author's resampled series. Aggregate power is rounded once to the nearest
mW for reproducible integer comparisons. No missing point is imputed.
The data support an AC array-level comparison on this site and season.
The earlier EN-01 and EN-03 schedules concerned another module and a
DC reference. This comparison quantifies their sampling concern on a
separate observed system. Hardware power limits, clipping transients,
continuity below ten seconds and use at other sites remain open.

## Replay

The source manifest pins the three ZIP members by publisher CRC, byte
count, SHA-256 and direct member URL. It also pins the two publisher
scripts examined for labeling, missing values and phase summation.
Only the gzip projection is needed for replay. Regenerate it from the
three named CSV files with `python3.12 -B intake.py DIRECTORY OUTPUT`.
Supply absent output paths to the extractor.

```sh
python3.12 -B run.py replay --freeze-sha256 <digest-from-verification>
```
