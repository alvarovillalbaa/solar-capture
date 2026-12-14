# Measured-source sample diagnostics

The exact primary bodies are linked from the
[official dataset index](https://pvpmc.sandia.gov/datasets/iea-pvps-task-13-module-validation-dataset/).
The complete [report](raw/climatic-rating-report.pdf), Annex1 printed pages
164–165, describes one standard crystalline-silicon module measured by SUPSI
PVLab. It links module characterization and a year of outdoor I-V sampling.
The same assessor read both complete Annex pages as text and rendered images.
Characterization temperatures/wind/irradiance were monitored at five seconds
on an open rack with MPPT. Outdoor I-V curves are recorded every five minutes,
with module temperature and irradiance. A nearby meteo tower separately
monitors wind, ambient temperature and humidity. The Annex names a calibrated
CMP21 pyranometer and EKO MS-710/712 spectroradiometer for irradiance.

The source index identifies back-of-module temperature; neither it nor the
inspected Annex establishes the exact CSV timezone, averaging windows, wind
height, module serial number, complete per-reading calibration/quality flags or
joint uncertainty bounds. The CSV has no unit row. C, W/m² and m/s are explicit
conditional conventions in this diagnostic, rather than newly authenticated
sensor facts. No cell-temperature readout or interval energy is inferred.

The workbook identifies mono-crystalline silicon and directly stores U0=29.84
at U9, U1=3.44 at V9 with their unit labels in U8/V8. Those published coefficients
are used unchanged alongside the older generic 25/6.84 Faiman reference. The
[official model page](https://pvpmc.sandia.gov/modeling-guide/2-dc-module-iv/module-temperature/faiman-module-temperature-model/)
defines Tm=Ta+G/(U0+U1w). No coefficient is fitted here. These bodies concern one
module, not the20NREL labels in the older IEC-matrix successor. The source
index calls the dataset open; independent redistribution-rights review and
human source audit remain pending. No external publication is authorized.

For one observed clock-hour sample group, let D=U0+U1w, with positive D.
The difference between mean point predictions and prediction at sample means is

delta = mean(G/D) - mean(G)/mean(D).

It decomposes exactly into

delta = mean(G) [mean(1/D) - 1/mean(D)] + cov(G,1/D).

The first bracket equals mean((D-mean(D))²/D)/mean(D)² and is nonnegative.
The covariance can have either sign. Thus no sign can be inferred from
temperature-model convexity alone when irradiance and wind vary jointly.
These are finite sample identities. Without sampling/window semantics they
are not measured temporal-mean errors or bounds over all within-hour profiles.

Per-row and per-group arithmetic is rational. Cohort bias/MAE/MSE use exact
outward dyadic rounding at80bits before accumulation, avoiding huge common
denominators. RMSE receives an outward nine-decimal square-root bracket. These
are arithmetic enclosures, with no measurement-confidence interpretation.
The independent auditor uses Decimal96 directed arithmetic for cohort means
and a separate covariance/Jensen expression for each group.
