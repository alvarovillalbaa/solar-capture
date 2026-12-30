# solar-capture

<!-- project-family:start -->
> **Project family:** [Engineering Research](https://github.com/alvarovillalbaa#engineering-research) · **Area:** Energy
<!-- project-family:end -->

Use the [source register](SOURCES.md) for new work. Run `python3 -B successors/source-layout-v2/study.py replay` to check the [version 2 study](successors/source-layout-v2/README.md). Before running historical commands below, [stage the published layout](docs/runbooks/frozen-replay.md). Commands that need Git use the pinned revision in the guide.

## Field studies

- [EN-01 · Does a darker panel export more electricity?](studies/EN-01/README.md)

Last updated: 2026-12-04

On fixed August support, a common +0.19795 °C back-of-module
temperature input offset ties the instantaneous MAE leaders.
The first daily energy tie is +0.66404 °C with July point-power
gains and −0.13955 °C with July daily-energy gains.
[Findings](docs/results/2026/12-04/pv-lab-temperature-drift-findings.md) ·
[Verification](docs/results/2026/12-04/pv-lab-temperature-drift-verification.json)

The pooled August instantaneous power lead can disappear with
±0.03230% reference gain drift when dates can vary independently.
The pooled matched daily-energy leader using July point-power
calibration needs ±0.25650% under the same date-wise drift model.
[Findings](docs/results/2026/12-04/pv-lab-day-gain-findings.md) ·
[Verification](docs/results/2026/12-04/pv-lab-day-gain-verification.json)

The July point-power fixed-coefficient map requires 21.57 Wh of
ideal DC storage in the most demanding August block or 37.93 Wh with
one opening stock for all blocks. Using 95% efficiency in both
directions leaves all 122 energy-matched blocks with stock drift.
[Findings](docs/results/2026/12-03/pv-lab-balancing-findings.md) ·
[Verification](docs/results/2026/12-03/pv-lab-balancing-verification.json)

On 2,722 matched five-minute August intervals, the fixed-coefficient
map with July point-power calibration gives 7.6614 Wh mean absolute
daily energy error and leads in all 960 calendar comparisons.
The best full-calendar August score with July energy calibration is
8.6792 Wh, from the power-per-irradiance map.
[Findings](docs/results/2026/12-03/pv-lab-daily-energy-findings.md) ·
[Verification](docs/results/2026/12-03/pv-lab-daily-energy-verification.json)

Across 960 combinations of the original calendars and one-date
deletions, the pooled August map leader changes 41 times.
Direct watt interpolation stays first on the added triangle
support in every case.
[Findings](docs/results/2026/12-03/pv-lab-calendar-stability-findings.md) ·
[Verification](docs/results/2026/12-03/pv-lab-calendar-stability-verification.json)

The refined Hakadi recharge bound permits at most 1,013.379595 W AC
at 79 strings, below the exact 1,014.148331 W dispatch requirement.
The measured-trace power screen now requires at least 80 strings.
[Voltage-conditioned recharge result](https://github.com/alvarovillalbaa/storage-density/blob/932ccd72635caec05f2bead04072f6fd01666c75/docs/results/2026/12-03/hakadi-charge-voltage-ceiling-findings.md)

With equal ten-second charge across the archived series pair,
80 strings are excluded at 4.0650 V per cell. The crossover
is bracketed at 4.0701–4.0704 V in this trace model.
[Equal-charge recharge result](https://github.com/alvarovillalbaa/storage-density/blob/932ccd72635caec05f2bead04072f6fd01666c75/docs/results/2026/12-03/hakadi-charge-matched-mean-findings.md)

Matching each five-second half excludes 80 strings at 4.0704 V
in the interpolated traces. A higher-cap witness meets the same
power floor with both halves matched.
[Half-window recharge result](https://github.com/alvarovillalbaa/storage-density/blob/932ccd72635caec05f2bead04072f6fd01666c75/docs/results/2026/12-03/hakadi-charge-half-window-findings.md)

Under the earlier charge envelope, six replacement export profiles attain
the exact minimum of about 1,014.148331 W AC charge with 54.302 Wh
of deliverable stock. Each of the six original profiles fails
independently at that combined target. The remaining 94 profiles
already require the full capacity.
[Findings](docs/results/2026/12-03/pv-hakadi-minimum-replacements-findings.md) ·
[Verification](docs/results/2026/12-03/pv-hakadi-minimum-replacements-verification.json)

With only June 22 retuned, the TalTech export floors first close at
1,014.148331 W of AC charge with 54.338408 Wh of deliverable stock.
Keeping the previous 54.302 Wh capacity in that restricted roster
raises the minimum charge rating to within 10.1 µW of 1,015 W.
[Findings](docs/results/2026/12-03/pv-hakadi-charge-threshold-findings.md) ·
[Threshold verification](docs/results/2026/12-03/pv-hakadi-charge-threshold-verification.json) ·
[Stock-cut verification](docs/results/2026/12-03/pv-hakadi-charge-stock-cut-verification.json)

Under the earlier charge envelope, retuning at 79 strings meets the
TalTech service at 54.302 Wh.
Even with unlimited stock, 78 strings fall 12.968 mWh below the
June 22 export floor in that model.
[Findings](docs/results/2026/12-03/pv-hakadi-retuned-count-findings.md) ·
[Verification](docs/results/2026/12-03/pv-hakadi-retuned-count-verification.json)

The 54.302 Wh TalTech schedules require 1,014.994187 W of AC charge
to restore stock. Observed Hakadi charge envelopes cap 55 strings at
about 709 W AC and imply at least 79 strings for those fixed exports.
[Findings](docs/results/2026/12-03/pv-hakadi-charge-join-findings.md) ·
[Verification](docs/results/2026/12-03/pv-hakadi-charge-join-verification.json)

Running the auxiliary only during discharge admits 58 µW after
retuning at 54.302 Wh. The six Hakadi cutoff settings have
enough extra capacity to retain the original exports at about
61.145455 µW. Both cases keep the same export tolerance.
[Findings](docs/results/2026/12-03/pv-slew-discharge-aux-findings.md)

The 54.302 Wh TalTech exports leave zero continuous standby allowance
in the six newly feasible Hakadi cutoff settings. With retuned exports
and the same service tolerance, the August 19 energy limit still caps
continuous standby at about 34.1053 µW.
[Findings](docs/results/2026/12-03/pv-slew-standby-grid-findings.md) ·
[Verification](docs/results/2026/12-03/pv-slew-standby-grid-verification.json)

All 100 TalTech runs close with 54.302 Wh of deliverable capacity
at 1,015 W, down from 54.744 Wh at the same export tolerance.
The new witness proves minimum Hakadi string counts in six
more cutoff-grid settings.
[Findings](docs/results/2026/12-03/pv-slew-grid-stock-findings.md) ·
[Verification](docs/results/2026/12-03/pv-slew-grid-stock-first-verification.json)

Each of the three July-calibrated PV power maps leads in at least
one August irradiance and temperature regime. A common shift of
+0.066 W in measured power ties the two leading pooled maps. On the
338 added triangle points, tying the leading maps takes +1.603 W.
[Study](successors/pv-lab-ranking-uncertainty-v1/README.md) ·
[Findings](docs/results/2026/12-02/pv-lab-ranking-uncertainty-findings.md) ·
[Verification](docs/results/2026/12-02/pv-lab-ranking-uncertainty-verification.json)

Measured local triangles add 338 August DC points to the
2,519 inside the rectangular laboratory support. After
one-factor July calibration, the three maps have mean
absolute errors within 0.009 W on the expanded August cohort.
[Findings](docs/results/2026/12-02/pv-sparse-lab-transfer-findings.md) ·
[Verification](docs/results/2026/12-02/pv-sparse-lab-transfer-verification.json)

An opening reserve of 22.880 Wh lets the 100 TalTech runs close
with 54.744 Wh of deliverable capacity at the same 1,015 W
converter rating. That meets both smaller Hakadi string-count
thresholds with at most 1 mWh less export per run.
[Findings](docs/results/2026/12-02/pv-slew-hakadi-threshold-findings.md) ·
[Verification](docs/results/2026/12-02/pv-slew-hakadi-threshold-verification.json)

Reoptimizing ten-second export at the same 1,015 W converter
rating gives a 70 Wh common deliverable-stock witness, down
from 113.043 Wh with fixed schedules. The certified lower
bound is 50.379937 Wh, rounded down. Each of the 100 runs
delivers at least its retained export minus 1 mWh.
[Study](successors/pv-slew-stock-reoptimization-v1.1/README.md) ·
[Findings](docs/results/2026/12-02/pv-slew-stock-reoptimization-findings.md) ·
[Verification](docs/results/2026/12-02/pv-slew-stock-reoptimization-verification.json)

The 100 frozen lossy TalTech export paths need at least
1,014.994187 W of AC charge at 81% round-trip efficiency.
At that rating, 113.042675 Wh of deliverable capacity closes
every run with one common opening stock.
[Study](successors/pv-slew-lossy-stock-v1/README.md) ·
[Findings](docs/results/2026/12-02/pv-slew-lossy-stock-findings.md) ·
[Verification](docs/results/2026/12-02/pv-slew-lossy-stock-verification.json)

Using only the previous completed ten-second measurement, every
positive-export persistence arm violated the downward ramp in the
July–August TalTech evaluation. The most conservative fitted
descent margin retained 1.71% of perfect-preview energy with
one 1 W ramp-floor miss. A post-capture control with a 70 W
ceiling retained 6.79% with zero violations.
[Study](successors/pv-slew-causal-persistence-v1/README.md) ·
[Findings](docs/results/2026/12-02/pv-slew-causal-persistence-findings.md) ·
[Verification](docs/results/2026/12-02/pv-slew-causal-persistence-verification.json)

Without storage, 290 seconds of exact preview match perfect-preview
export across the 100 TalTech runs under the 2.1 kW cap and 420 W/min
symmetric ramp. At 280 seconds the aggregate retains 98.37%, with
26.355 kWh still short of perfect preview. The benchmark gives
the current interval mean and the run end to the controller.
[Study](successors/pv-slew-finite-preview-v1.0.2/README.md) ·
[Findings](docs/results/2026/12-02/pv-slew-finite-preview-findings.md) ·
[Verification](docs/results/2026/12-02/pv-slew-finite-preview-verification.json)

For the June 22 TalTech run, the full-export efficiency threshold
falls from 91.081% with the symmetric ramp to 88.327% with the
upward ramp only and 88.274% with the downward ramp only.
Three zero-excess runs require ideal efficiency with either
direction still constrained.
[Study](successors/pv-slew-directional-efficiency-v1.0.1/README.md) ·
[Findings](docs/results/2026/12-02/pv-slew-directional-efficiency-findings.md) ·
[Verification](docs/results/2026/12-02/pv-slew-directional-efficiency-verification.json)

At 81% round-trip efficiency, removing the converter and finite
stock limits recovers about 0.102 Wh of the remaining 14.284 Wh
across the 100 above-cap TalTech runs. Every affected run retains
some loss. Removing the stock limits alone saves under 0.0001 Wh
at each tested efficiency.
[Findings](docs/results/2026/12-02/pv-slew-hardware-ablation-findings.md) ·
[Verification](docs/results/2026/12-02/pv-slew-hardware-ablation-verification.json)

At 81% round-trip efficiency, the 100 TalTech runs lose at least
2,980.944 Wh with capped-only input. Access to above-cap generation
reduces the minimum loss to about 14.284 Wh. The capped-only loss
bounds are narrower than 0.003 Wh at all three tested efficiencies.
[Findings](docs/results/2026/11-28/pv-slew-capped-dispatch-findings.md) ·
[Verification](docs/results/2026/11-28/pv-slew-capped-dispatch-verification.json)

Freeing the ten-second export profile at 81% round-trip efficiency
raises full cap-only recovery to 96 of 100 above-cap runs. All four
other runs are excluded. The minimum seasonal loss lies between
14.283985 and 14.284077 Wh.
[Findings](docs/results/2026/11-28/pv-slew-free-dispatch-findings.md) ·
[Verification](docs/results/2026/11-28/pv-slew-free-dispatch-verification.json)

The earlier fixed-profile interpolation found 92 full recoveries
at 81% round-trip efficiency when above-cap PV was available.
With capped input it certified four full recoveries.
[Findings](docs/results/2026/11-28/pv-slew-losses-findings.md) ·
[Verification](docs/results/2026/11-28/pv-slew-losses-verification.json)

Recovering all cap-only energy from the ten-second summer runs at
2.1 kW and 420 W/min requires a shared converter rated at 1,015 W.
At that rating the ideal buffer's common usable capacity is bounded
by 106.74 and 113.79 Wh. The corresponding five-minute model needs
no buffer.
[Findings](docs/results/2026/11-28/pv-slew-converter-findings.md) ·
[Verification](docs/results/2026/11-28/pv-slew-converter-verification.json)

At 2.1 kW and 420 W/min in both directions, the ordered ten-second
solar means lose 53.171 kWh relative to the static cap. Five- and
fifteen-minute averages hide the entire ramp loss, even with clipping
applied at the native resolution.
[Study](successors/pv-export-slew-v1/README.md) ·
[Findings](docs/results/2026/11-28/pv-export-slew-findings.md) ·
[Verification](docs/results/2026/11-28/pv-export-slew-verification.json)

The quarter-hour summary exchange carries the sealed EN-01 counts,
extrema and 256 W band sums to the EN-03 cyclic dispatch study.
An independent reader verifies all 8,729 accepted positions.
[Exchange](successors/pv-compact-dispatch-exchange-v1/README.md) ·
[Producer verification](docs/results/2026/11-27/pv-compact-dispatch-exchange-verification.json)

EN-01: an offline photovoltaic sensitivity toolkit. It separates incident and
absorbed optical energy, temperature feedback, DC conversion, inverter clipping
and cooling demand. Python 3.11+, standard library only for domain execution.

At 2,100 W on the same TalTech quarter-hours, the capped-energy
interval is 691.075 kWh from means, 105.730 kWh with extrema, and
0.885 kWh with 256 W band counts and sums. The last interval is
at most 3.440 kWh wide across all caps.
[Study](successors/pv-export-summary-bounds-v1/README.md) ·
[Findings](docs/results/2026/11-27/pv-export-summary-bounds-findings.md) ·
[Verification](docs/results/2026/11-27/pv-export-summary-bounds-verification.json)

The linked thermal-path study bounds the minimum Cyprus coefficient step
at (0.000974840, 0.000974903] K⁻¹ per 15 minutes for 20 W/m² residual
halfwidth and (0.000582164, 0.000582226] for 21 W/m². The 48-episode
enclosures meet the registered resolution at both targets.
[Study](successors/pv-cyprus-linked-thermal-v1-0-1/README.md) ·
[Findings](docs/results/2026/11-27/pv-cyprus-linked-thermal-findings.md) ·
[Verification](docs/results/2026/11-27/pv-cyprus-linked-thermal-verification.json)

For the 48 Cyprus episodes, the minimum thermal coefficient step cap
at a 20 W/m² residual halfwidth falls in (0.000974840, 0.001011497]
K⁻¹ per 15 minutes. At 21 W/m² the interval is (0.000582164, 0.000641129].
[Study](successors/pv-cyprus-gamma-profile-v1/README.md) ·
[Findings](docs/results/2026/11-27/pv-cyprus-gamma-profile-findings.md) ·
[Verification](docs/results/2026/11-27/pv-cyprus-gamma-profile-verification.json)

At a 20 W/m² residual halfwidth, the Cyprus fit needs a thermal
coefficient step cap above 0.000968750 K⁻¹ per 15 minutes.
All 48 episodes fit at 0.001031495 K⁻¹ per 15 minutes.
[Study](successors/pv-cyprus-gamma-drift-v1/README.md) ·
[Findings](docs/results/2026/11-27/pv-cyprus-gamma-drift-findings.md) ·
[Verification](docs/results/2026/11-27/pv-cyprus-gamma-drift-verification.json)

With the shared Cyprus irradiance profile capped at ±60 W/m²,
the exact common-coefficient optimum is −0.006 K⁻¹ with a
22.630672 W/m² residual. A 20 W/m² residual needs per-reading
coefficient freedom across a band about 0.001993 K⁻¹ wide.
[Study](successors/pv-cyprus-gamma-band-v1/README.md) ·
[Findings](docs/results/2026/11-27/pv-cyprus-gamma-band-findings.md) ·
[Verification](docs/results/2026/11-27/pv-cyprus-gamma-band-verification.json)

A six-label Cyprus irradiance correction bounded by ±60 W/m²
needs a residual of 22.55–22.63 W/m² across the 18 August and
30 June episodes when they share one temperature coefficient.
Allowing a different coefficient per reading lowers the minimum
to 17.866 W/m².
[Study](successors/pv-cyprus-shared-gamma-v1/README.md) ·
[Findings](docs/results/2026/11-27/pv-cyprus-clock-profile-findings.md) ·
[Verification](docs/results/2026/11-27/pv-cyprus-clock-profile-verification.json)

At fixed Cyprus time labels, the 18 August episodes require up to
58.56 W/m² of independent irradiance adjustment per label under the
wider thermal sensitivity. An additive correction at 17:00 fits at
most 12 episodes and keeps 29 of 30 June controls compatible.
[Study](successors/pv-cyprus-irradiance-bias-v1/README.md) ·
[Findings](docs/results/2026/11-27/pv-cyprus-irradiance-bias-findings.md) ·
[Verification](docs/results/2026/11-27/pv-cyprus-irradiance-bias-verification.json)

Zero irradiance shift gives the smallest mean normalized scale change
in all 12 Cyprus months among seven tested shifts. Continuity around
17:00 rules out a common shift through ±15 minutes when repeated
samples share their adjustments and the thermal coefficient can vary
within the registered range.
[Study](successors/pv-cyprus-channel-delay-v1/README.md) ·
[Findings](docs/results/2026/11-26/pv-cyprus-channel-delay-findings.md) ·
[Verification](docs/results/2026/11-26/pv-cyprus-channel-delay-verification.json)

On 18 Cyprus links, both recorded DC channels require a rise of more
than 5% in effective scale after adjusting for irradiance and temperature.
All 18 end at 17:00 on their printed August dates and survive the
alternative linear light response. A constant daily scale is incompatible on 56 of
62 days under the modeled reading offsets.
[Study](successors/pv-cyprus-scale-drift-v1/README.md) ·
[Findings](docs/results/2026/11-26/pv-cyprus-scale-drift-findings.md) ·
[Verification](docs/results/2026/11-26/pv-cyprus-scale-drift-verification.json)

On 2,552 Cyprus daylight links, carrying 75% of the relative origin DC
discrepancy lowers 15-minute forecast MAE from 44.60 to 37.21 W
with forecast irradiance. With flat origin irradiance, the same
correction raises MAE from 50.06 to 57.77 W.
[Study](successors/pv-cyprus-dc-residual-v1/README.md) ·
[Findings](docs/results/2026/11-26/pv-cyprus-dc-residual-findings.md) ·
[Verification](docs/results/2026/11-26/pv-cyprus-dc-residual-verification.json)

At a 2,100 W export ceiling on the Tallinn inverter archive, applying
the cap after averaging over 1, 5 or 15 minutes adds 9.650, 31.414 or
57.382 kWh to the ten-second reference. The largest 15-minute gap over
all caps is 59.963 kWh at 2,383.700 W.
[Study](successors/pv-export-cap-bias-v1/README.md) ·
[Findings](docs/results/2026/11-25/pv-export-cap-bias-findings.md) ·
[Verification](docs/results/2026/11-25/pv-export-cap-bias-verification.json)

On the Cyprus archive, a July-calibrated margin scaled by recent irradiance
change covers all scored DC points on 29 of 31 August days. The constant
daily margin covers 28 days and gives a 49.62 W lower mean forecast.
Calibration across individual links covers only four whole days.
[Study](successors/pv-cyprus-dc-floor-v1/README.md) ·
[Findings](docs/results/2026/11-25/pv-cyprus-dc-floor-findings.md) ·
[Verification](docs/results/2026/11-25/pv-cyprus-dc-floor-verification.json)

On 2,552 Cyprus daylight links, a June-trained clock profile with
75% of the origin irradiance deviation reduces irradiance MAE from
52.10 to 31.52 W/m² and point DC MAE from 50.42 to 45.08 W.
Both months improve and 19 of 62 days have higher DC MAE.
[Study](successors/pv-cyprus-irradiance-v1/README.md) ·
[Findings](docs/results/2026/11-25/pv-cyprus-irradiance-findings.md) ·
[Verification](docs/results/2026/11-25/pv-cyprus-irradiance-verification.json)

On the same Cyprus daylight links, ending-calibrated memory lowers the
recorded DC forecast MAE from 52.48 to 50.42 W at origin irradiance.
With observed ending irradiance the same model gives 20.15 W.
Scale calibration uses only June measurements.
[Study](successors/pv-cyprus-dc-v1/README.md) ·
[Findings](docs/results/2026/11-25/pv-cyprus-dc-findings.md) ·
[Verification](docs/results/2026/11-25/pv-cyprus-dc-verification.json)

On 2,552 daylight links from a Cyprus installation, the frozen Swiss
ending-calibrated memory fit lowers recursive MAE from 3.770 to 3.258 K
compared with beginning calibration. The ending-calibrated steady fit
scores 2.810 K. Giving both memory arms a fresh temperature reading
at each origin reverses their MAE ranking.
[Study](successors/pv-cyprus-transfer-v1/README.md) ·
[Findings](docs/results/2026/11-25/pv-cyprus-transfer-findings.md) ·
[Verification](docs/results/2026/11-25/pv-cyprus-transfer-verification.json)

Causal five-minute bands at a modeled 4,620 W ceiling use the full
range at the active median horizon. The history-conditioned model
covers 49 of 62 held-out days across all scored windows, compared
with 61 for the constant-rate cone.
[Study](successors/pv-causal-bands-v1/README.md) ·
[Findings](docs/results/2026/11-25/pv-causal-bands-findings.md) ·
[Verification](docs/results/2026/11-25/pv-causal-bands-verification.json)

In 9,518 active held-out windows of measured Estonian inverter output,
2,973 ten-second secants exceed twice the five-minute ramp estimate.
A June-calibrated factor covers the holdout and gives uncapped power
envelopes with median midpoint width 95.84 kW on a 4.2 kW inverter.
[Study](successors/pv-ten-second-ramps-v1/README.md) ·
[Findings](docs/results/2026/11-25/pv-ten-second-ramps-findings.md) ·
[Verification](docs/results/2026/11-25/pv-ten-second-ramps-verification.json)

EN-01 now exports the four matched five-minute DC schedules as a
versioned link tape for the EN-03 continuous firming study. Both source
readers reproduce all 2,163 links and the accepted tape digest.
[Export and units](successors/pv-firming-input-v1/README.md) ·
[Verification](docs/results/2026/11-25/pv-firming-input-verification.json)

On 144 contiguous August 2018 runs, the largest ideal DC buffer
for the fixed-coefficient schedule is 12.32 Wh with sample-linear
generation and 876.82 Wh under the wider ramp sensitivity.
[Study and proof](successors/pv-storage-buffer-v1/README.md) ·
[Findings](docs/results/2026/11-25/pv-storage-buffer-findings.md) ·
[Verification](docs/results/2026/11-25/pv-storage-buffer-verification.json)

On 2,163 matched August 2018 links, the laboratory matrix increases
power MAE from 5.230 to 5.487 W with measured ending irradiance and
temperature. Interpolating power per irradiance gives 5.507 W.
[Study](successors/pv-lab-matrix-v1/README.md) ·
[Findings and date correction](docs/results/2026/11-25/pv-lab-matrix-findings.md) ·
[Verification](docs/results/2026/11-25/pv-lab-matrix-verification.json)

The August 2018 DC power attribution uses a fixed laboratory power curve on
3,152 matched five-minute links. The more accurate temperature forecast
lowers DC maximum-power MAE from 8.923 W to 8.838 W with origin irradiance.
With observed ending irradiance, DC power MAE rises from 7.656 W to
7.820 W.
[Study](successors/pv-power-attribution-v1/README.md) ·
[Findings](docs/results/2026/11-25/pv-power-attribution-findings.md) ·
[Verification](docs/results/2026/11-25/pv-power-attribution-verification.json)

The [August holdout](successors/pv-august-holdout-v1/README.md) fits both
weather alignments to July and evaluates both using only the beginning
weather in August. Ending-weather calibration with thermal memory lowers
MAE from 3.476 K to 1.890 K and maximum error from 18.654 K to 13.299 K
on 3,523 links from the same module and site. Both improve in every block.
[Findings](docs/results/2026/11-25/pv-august-holdout-findings.md) ·
[Verification](docs/results/2026/11-25/pv-august-holdout-verification.json)

The [weather-alignment study](successors/pv-forcing-timing-v1/README.md)
separates historical calibration from evaluation weather. The
ending-calibrated memory model, evaluated on beginning weather, lowers
pooled MAE from 2.829 K to 1.660 K and maximum error from 13.509 K to
9.777 K. Both improve in all three blocks.
[Findings](docs/results/2026/11-25/pv-forcing-timing-findings.md) ·
[Verification](docs/results/2026/11-25/pv-forcing-timing-verification.json)

The [beginning-weather blend study](successors/pv-blend-frontier-v1/README.md)
chooses the blend weight using past observations. On 2,241 later links the
guarded maximum-error choice reduces MAE from 2.518 K to 2.464 K and
maximum error from 24.836 K to 17.464 K. Both improve in two of three
blocks. Any positive weight increases MAE on July 15–21.
[Findings](docs/results/2026/11-25/pv-blend-frontier-findings.md) ·
[Verification](docs/results/2026/11-25/pv-blend-frontier-verification.json)

The [chronological memory study](successors/pv-memory-transfer-v1/README.md)
calibrates on prior July links and evaluates 2,241 later links. With
beginning-of-interval weather, memory lowers maximum error from 24.836 K
to 13.509 K and raises mean absolute error from 2.518 K to 2.829 K.
The ending-weather result is a matched retrospective diagnostic.
[Findings](docs/results/2026/11-24/pv-memory-transfer-findings.md) ·
[Verification](docs/results/2026/11-24/pv-memory-transfer-verification.json)

The [five-minute memory study](successors/pv-memory-v1/README.md) finds
coherent ordered fits below 10 K for both forcing alignments. The best
demonstrated maxima are 9.846 K with left-endpoint forcing and 6.261 K
with right-endpoint forcing, against matched steady minima of 14.219 K
and 11.063 K. The study retains every literal row, all 3,073 eligible
links and the separate evidence for 72 linked runs.
[Findings](docs/results/2026/11-24/pv-memory-findings.md) ·
[Verification](SOURCES.md#pv-memory-verification)

The steady shape comparison gives seven exact minimum uniform errors for
the same July observations. The Faiman optimum is 21.202383 K and the more
flexible jointly ordered rise still requires 16.738985 K. The two preliminary
source admission refusals are preserved with their fixes. Physical
calibration and sensor attribution remain open.
[Findings](docs/results/2026/11-24/pv-shape-findings.md)

The [constant Faiman class study](successors/constant-faiman-v1/README.md)
now explores all positive-U0/nonnegative-U1constant pairs on the unchanged
exposed module-month. Its [findings](docs/results/2026/11-21/pv-classfit-findings.md)
bracket the minimal maximum sample residual at21.202383…K;all3,372rows and226
refusals remain. Exact primal/dual certificates and a versioned reader correction
qualify the arithmetic. Conditional source units,sensor/time/quality semantics,
physical identification,independent holdout and native/EN03admission remain open.

The [measured module-month successor](successors/measured-module-intake-v1/README.md)
now preserves the official July2018 CSV, characterization and report. Its
[findings](docs/results/2026/11-21/pv-measured-source-findings.md) retain all
3,372 source rows and 226 refusals per fixed thermal reference. Source29.84/3.44
coefficients give slightly larger descriptive sample RMSE than generic25/6.84;
580 hourly sample groups retain both aggregation signs. Units and clock/window
semantics remain conditional. No physical validation or native admission follows.

The [joint-wind envelope](successors/joint-wind-envelope-v1/README.md) now bounds
the mean of a separate steady Faiman reference over every admitted joint
irradiance/wind profile with the same hourly means. Its
[findings](docs/results/2026/11-20/joint-wind-findings.md) retain78,840hours:
39,635have nonunique model means and34,337refute an authored1Kconstant-profile
budget. Finite profiles attain both extrema;all121summary groups remain.
These uncalibrated model bounds do not cover physical module temperatures or
the older finite-capacity/radiative models. A measured five-minute dataset was
discovered but not downloaded after transport failures. All earlier work stays.

The [finite-capacity chronology](successors/thermal-chronology-v1/README.md)
now carries108continuous three-year arm histories through three authored heat
capacities. Its [findings](docs/results/2026/11-20/thermal-chronology-findings.md)
retain same-mean annual cooling-sign counterexamples in18,12and3of18comparisons
at400,4,000and40,000J/(m² K),for either pulse order. Constant gains stay negative.
Separate Decimal reconstruction agrees across all4,320summary groups. Physical
thermal/fan parameters and subhourly forcing remain unverified;these are model
sensitivities. All earlier source code,inputs,results and failed versions remain.

The [mean-forcing successor](successors/mean-ambiguity-v1/README.md) now retains
all78,840accepted hours and encloses energy extrema in an explicit relaxed
effective-signal class. Its
[findings](docs/results/2026/11-20/mean-ambiguity-findings.md) give18same-mean
annual cooling-sign counterexamples:constant profiles are negative and common
pulse profiles positive,within the fixed instantaneous model. All18annual
arm brackets have numerical gaps below0.0048Wh. This establishes model
aggregation nonidentifiability,not physical cooling benefit or reconstructed
weather. Old mean-reconstruction and transient outcomes remain unchanged.

```sh
PYTHONPATH=src python3.12 -m solar_capture demo
PYTHONPATH=src python3.12 -m solar_capture --help
PYTHONPATH=src python3.12 -m unittest discover -s tests/unit
```

Read the [source spec](docs/provenance/EN-01-solar-capture.md),
[model and boundary](docs/references/model.md), [protocol](protocols/study.json),
[report](reports/thesis.md) and [acceptance map](docs/references/acceptance.md).
The original study's weather and component parameters are invented. The source spec
explicitly permits a sensitivity release when measured optical/reference output
is unavailable. This release establishes software behavior and conditional
model responses; empirical yield, coating feasibility and population transfer
remain unresolved. Review is deferred per user instruction.

The public API is `simulate(scenario, design)` and
`compare(scenario_set, designs, protocol)`. JSON inputs carry units and provenance.
The CLI supports `validate`, `simulate`, `compare`, `experiment` and `reproduce`.
Run it with `--help` for the corresponding file arguments. Missing weather is
preserved; incomplete years never acquire an annual-yield estimate. No external
PV library, dataset, service, provider or live actuator is required.

Reproduce the frozen study with `PYTHONPATH=src:. python3.12 scripts/study.py replay`.
Run the original contract verification from the [frozen revision](docs/runbooks/frozen-replay.md) with the separately owned FND-01 package and its existing validator dependencies. Source-export replay is not a fresh install.
No redistribution license is assigned to original code in this personal release.

The [global separability-error study](successors/separable-error-v1/README.md)
now bounds the minimum simultaneous relative correction for all 20 exposed
laboratory matrices. Its [findings](docs/results/2026/11-19/separable-error-findings.md)
show 16 of 20 compatible with arbitrary positive separable factors within an
authored 1% point box. Two source matrices need six-edge joint obstructions
that individually feasible rectangles miss. Exact primal/cycle certificates
and four phase replays pass. These are printed-data algebraic thresholds,
not authenticated metrology, native DC admission or physical validation.

The [corrected laboratory matrix comparison](successors/iec-matrix-v1/README.md)
retains all 360 points from 20 author-repackaged source module labels. Only
60 rows at 1000 W/m² calibrate each nominal rating and temperature slope;
300 other rows qualify the documented legacy DC point shape. Its
[findings](docs/results/2026/11-19/iec-matrix-findings.md) give all module/irradiance
scores, 200 missing grid cells and 140 complete separability contrasts. Low-light
residuals are largest, with source sweep/history caveats retained. Four exact
phase replays and independent arithmetic pass; metrology uncertainty, physical
validation, material rankings and annual transfer remain open.

The [PVGIS/ERA5 resource intake](successors/pvgis-weather-intake-v1.0.2/README.md)
now adds public reanalysis-derived weather for Madrid,Hamburg and Athens over
2021-2023. Its [findings](docs/results/2026/11-19/pvgis-intake-findings.md) retain
78,840UTC hourly windows,nine complete site-years and independent exact resource
accounting. The first incomplete intake and versioned schema/transport correction
remain preserved. These are external weather resources,not measured PV validation;
legacy simulation stays refused pending an explicit interval-geometry/optics
bridge. No old synthetic result or physical-calibration claim is changed.

The new [direct POAmean bridge](successors/poa-mean-bridge-v1/README.md)
uses separately registered30degree-south resource components while retaining
the legacy API. Its [conditional cooling bounds](docs/results/2026/11-19/poa-bridge-findings.md)
cover78,840hourly-mean reconstructions over shared unknown beam optics,including
inverter clipping and fan imports. Six site-years have negative net cooling
gain throughout this optical set;Madrid's three remain unresolved. Independent
exact balance/root checks and four phase replays pass. These bounds do not
enclose actual subhourly electricity or establish calibrated physical yield.
The original negative-display failure and versioned formatting correction remain.

The additive [net-AC observation comparator](successors/measured-validation-v1/README.md)
supports aligned residuals, coverage, energy and metrology bounds for future
measured-validation campaigns. Its bundled example is invented T2 arithmetic;
it does not establish empirical accuracy or change the frozen sensitivity study.

The separate [radiative/transient thermal study](successors/radiative-transient-pv-v1/README.md)
adds explicit two-face long-wave exchange and finite module heat capacity.
Its [findings](docs/results/2026/11-17/radiative-transient-pv-v1-findings.md)
retain 256 completed numerical runs, independent reconstruction of 128 logical
arms and one failed coarse-refinement gate. Night cooling and pulse-history
responses remain authored sensitivities; overall numerical acceptance and
empirical validation are withheld.

The [1.0.1 numerical correction](successors/radiative-transient-pv-v1.0.1/README.md)
resolves the recorded convection-zero quadrature defect using matched internal
state/energy substeps. Its [verification findings](docs/results/2026/11-17/radiative-transient-pv-v1.0.1-findings.md)
pass all 256 balances and 128 refinement checks with unchanged physical inputs
and tolerances. This reuses the earlier conditions; the original failed result
remains intact, and physical calibration/validation remain absent.

The [two-node thermal successor](successors/two-node-pv-v1.0.2/README.md)
now separates an active/front proxy temperature from the rear temperature while
preserving total heat capacity and combined convection. Its
[findings](docs/results/2026/11-18/two-node-pv-v1.0.2-findings.md) cover96authored
conductance variants of the same32conditions. Rear-temperature electrical
readout overstates integrated DC by up to5.42% in this matrix;all72illuminated
variants export less AC than the matched isothermal source. The corrected
288-run study passes its balances/refinement and separate96-caseHeun controls.
Two earlier two-node numerical failures remain preserved. These are uncalibrated
proxy nodes;sampled temperature extrema,physical sensor mapping,material
feasibility and annual transfer remain distinct from numerical acceptance.

The [continuous convection-allocation study](successors/cooling-allocation-v1/README.md)
holds combined convection fixed and certifies the steady front-temperature
minimum over every front/rear split under its stated hypotheses. Its
[findings](docs/results/2026/11-19/cooling-allocation-findings.md) retain96authored
conditions and480exact root enclosures;the preferred endpoint changes across
conditions. The largest potential-DC improvement against half/half allocation
is about4.096W/m2. Night DC remains zero for all splits. These are mathematical
sensitivity results;real cooling cost,material/sensor calibration,net AC and
annual performance remain open.

[References](REFERENCES.md) · [Sources](SOURCES.md) · [Evidence limits](GAPS.md)
