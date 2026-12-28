# EN-01: corrected laboratory matrices and the legacy DC shape

The documented legacy two-branch point model has its largest printed relative
discrepancies at low irradiance in this source comparison. Across all 20 source
module labels, qualification mean absolute relative error (MARE) is enclosed by
[16.575069, 16.575070]% at 100 W/m² and [0.565484, 0.565485]% at 1100 W/m².
These are equally weighted source-point descriptors, not annual-energy errors
or population estimates. No source-accuracy acceptance threshold was selected.

The [frozen protocol](../../../../successors/iec-matrix-v1/protocol.json),
[derivation](../../../../successors/iec-matrix-v1/reference.md),
[study](../../../../successors/iec-matrix-v1/results/study.json) and
[separate arithmetic audit](../../../../successors/iec-matrix-v1/results/audit.json)
retain all 360 published rows. Three 1000 W/m² rows per module supply the nominal
25 °C power and anchored least-squares temperature slope: 60 calibration rows,
300 qualification rows. A strict predictor feature whitelist excludes metadata
coefficients and qualification powers. All 20 unconstrained slopes lie within
the native domain; none was clipped. Laboratory irradiance is explicitly mapped
to the scalar effective-irradiance argument. This does not qualify the native
weather, optical, temperature or annual-energy API.

Every bracket below rounds outward to six decimal places. It encloses exact
printed-token arithmetic (including numerical square-root bounds for RMS),
not measurement uncertainty or a confidence interval. Relative residual is
(prediction − published power) / published power. Maximum means maximum
absolute relative residual. The calibration row remains visibly separate.

| Irradiance W/m² | Role | Rows | MARE % | RMS % | Maximum % |
| --- | --- | ---: | --- | --- | --- |
| 100 | QUALIFICATION | 40 | [16.575069, 16.575070] | [37.786736, 37.786737] | [182.752487, 182.752488] |
| 200 | QUALIFICATION | 40 | [15.991897, 15.991898] | [23.161677, 23.161678] | [89.827437, 89.827438] |
| 400 | QUALIFICATION | 40 | [4.837611, 4.837612] | [5.724708, 5.724709] | [11.076320, 11.076321] |
| 600 | QUALIFICATION | 60 | [2.086807, 2.086808] | [2.575854, 2.575855] | [6.321613, 6.321614] |
| 800 | QUALIFICATION | 60 | [0.890878, 0.890879] | [1.124237, 1.124238] | [2.942470, 2.942471] |
| 1000 | CALIBRATION | 60 | [0.306014, 0.306015] | [0.500431, 0.500432] | [1.475095, 1.475096] |
| 1100 | QUALIFICATION | 60 | [0.565484, 0.565485] | [0.803736, 0.803737] | [2.845776, 2.845777] |

All module labels are included below. Technology-like names are source labels;
these specimens and their histories do not establish material rankings.

| Source module | Role | Rows | MARE % | RMS % | Maximum % |
| --- | --- | ---: | --- | --- | --- |
| CIGS1-001 | QUALIFICATION | 15 | [3.454032, 3.454033] | [6.217003, 6.217004] | [18.683097, 18.683098] |
| CIGS39013 | QUALIFICATION | 15 | [21.477377, 21.477378] | [39.597909, 39.597910] | [107.954191, 107.954192] |
| CIGS39017 | QUALIFICATION | 15 | [25.516964, 25.516965] | [55.115328, 55.115329] | [182.752487, 182.752488] |
| CIGS8-001 | QUALIFICATION | 15 | [7.991968, 7.991969] | [13.781269, 13.781270] | [37.036674, 37.036675] |
| CdTe75638 | QUALIFICATION | 15 | [2.320010, 2.320011] | [3.592447, 3.592448] | [10.446735, 10.446736] |
| CdTe75669 | QUALIFICATION | 15 | [1.853255, 1.853256] | [3.380119, 3.380120] | [9.867841, 9.867842] |
| HIT05662 | QUALIFICATION | 15 | [2.822810, 2.822811] | [5.946228, 5.946229] | [16.461002, 16.461003] |
| HIT05667 | QUALIFICATION | 15 | [2.787063, 2.787064] | [5.407594, 5.407595] | [15.015354, 15.015355] |
| aSiTandem72-46 | QUALIFICATION | 15 | [6.128091, 6.128092] | [8.385291, 8.385292] | [20.125195, 20.125196] |
| aSiTandem90-31 | QUALIFICATION | 15 | [5.217120, 5.217121] | [7.583699, 7.583700] | [18.060052, 18.060053] |
| aSiTriple28324 | QUALIFICATION | 15 | [4.133931, 4.133932] | [6.126159, 6.126160] | [14.961685, 14.961686] |
| aSiTriple28325 | QUALIFICATION | 15 | [4.169244, 4.169245] | [6.217378, 6.217379] | [15.209957, 15.209958] |
| mSi0166 | QUALIFICATION | 15 | [3.817082, 3.817083] | [6.078092, 6.078093] | [15.532023, 15.532024] |
| mSi0188 | QUALIFICATION | 15 | [3.185517, 3.185518] | [5.013072, 5.013073] | [12.524509, 12.524510] |
| mSi0247 | QUALIFICATION | 15 | [3.467235, 3.467236] | [5.530602, 5.530603] | [13.415841, 13.415842] |
| mSi0251 | QUALIFICATION | 15 | [3.461591, 3.461592] | [5.482094, 5.482095] | [14.007490, 14.007491] |
| mSi460A8 | QUALIFICATION | 15 | [3.119093, 3.119094] | [4.614252, 4.614253] | [10.673927, 10.673928] |
| mSi460BB | QUALIFICATION | 15 | [2.734682, 2.734683] | [4.488906, 4.488907] | [11.503725, 11.503726] |
| xSi11246 | QUALIFICATION | 15 | [3.652339, 3.652340] | [6.552486, 6.552487] | [17.957446, 17.957447] |
| xSi12922 | QUALIFICATION | 15 | [2.608808, 2.608809] | [5.040418, 5.040419] | [13.422924, 13.422925] |

The posthoc largest relative error is CIGS39017, source row 0, 100 W/m²,
15 °C: published power 4.2 W versus predicted [11.875604, 11.875605] W, giving
[182.752487, 182.752488]%. Its [unaltered source notes](../../../../successors/iec-matrix-v1/raw/modules__CIGS39017.txt)
explicitly flag forward-only I–V sweeping at 15 °C, possible underestimation
for high-capacitance modules and transient warming after the climate chamber.
The same body records prior deployment and preconditioning. These caveats
prevent attributing this residual solely to model error; no point was removed,
refitted or reclassified after inspection. The footnote's crystalline-silicon
Pm uncertainty of ±2.8% is not applied to CIGS or indiscriminately to all labels.
No physical metrology uncertainty has been propagated.

The seven-irradiance by four-temperature Cartesian diagnostic has 560 slots:
360 published and 200 NOT_REPORTED. This is a missingness view, not a claim that
a standard required every cell. Of 360 separability rectangles, 140 are complete,
180 lack their target and 40 lack their temperature reference. All 140 complete
printed contrasts are nonzero, with percent envelope [-3.568568, 4.050186].
This rejects exact multiplicative separability of the printed table without
depending on fitted gamma. It does not establish physical nonseparability beyond
measurement, correction or printed-digit uncertainty.

Five complete CSV tables retain [modules](iec-matrix-modules.csv),
[points](iec-matrix-points.csv), [grid slots](iec-matrix-grid.csv),
[contrasts](iec-matrix-contrasts.csv) and [irradiance groups](iec-matrix-irradiance.csv):
1,307 rows and 10,890 cells, including missing statuses and all calibration rows.
The [analysis record](iec-matrix-analysis.json) binds every table and outward
display to the frozen study. Dates preserve the source's naive laboratory
labels and row order; they are not chronological splits or UTC weather windows.

Source attribution: NREL, Sandia National Laboratories and CFV Solar for the
2012–2014 measurements, NREL's 2014 publication, and Anton Driesse/PV Performance
Labs for the 2019 repackaging. The [pinned author directory](https://github.com/adriesse/pvpltools-python/tree/7618782d59335f91305b93f1be21a47a7569df0b/data/nrel_mpert)
was selected in full before numerical analysis. The [acquisition record](../../../../successors/iec-matrix-v1/acquisition.json)
retains 23 exact UTF-8 Git bodies, 119,511 bytes, their SHA-256/Git blob SHA-1
checks and four reconstructed tree objects. Twenty new module bodies and three
earlier preview bodies were used without refetch. The provider reports a valid
commit signature; local PGP verification and physical source authentication were
not performed. Original workbooks and instrument traces remain unacquired.
The source-linked SAND2020-3877 report was not retrieved or reproduced in full.
Repository GPLv3 license and attributions are retained; dataset-specific rights
inheritance is unresolved and redistribution requires review. No external
redistribution or publication is performed here.

All 20 matrices were exposed before the scientific freeze. Disjoint calibration
and qualification coordinates share source specimens/campaigns; they are not
untouched empirical holdouts. The [first development control](iec-matrix-development-controls.json)
failed because the parser incorrectly required identical row order across
modules. Both permutations contain the same 18 unique coordinates. The
[preserved first model and correction](../../../../successors/iec-matrix-v1/development-correction.json)
document the coverage-only correction before any freeze or complete numeric
matrix. The original failure remains; corrected controls pass 20 tests in each
runtime without changing source bytes, fits, thresholds or qualification rules.

The independent audit rebuilds 2,880 numeric source cells, 360 date labels and
20 normal equations using separate CSV/Decimal parsing and algebra. It imports
neither primary model nor study, but shares written hypotheses, source bodies
and Git/IO checks. Four exact study/audit phase replays pass across Python
3.11.16 and 3.12.14. Twelve complete-report forgeries are refused; 29 artifact
and 20 dataset envelopes preserve units, unresolved rights and 360 disjoint
source-row locators, with 147 structured tamper refusals. Five runtime readbacks
pass. Native scalar parity covers all 360 predictions (maximum normalized
binary64 difference 3.4118419818698646e-16, gate 1e-12); this checks implementation
correspondence, not the full native API or physics.

Native checks retain 20 unit tests per runtime, 254 scheduled synthetic rows,
18 independently integrated annual traces and 17 FND envelopes. These synthetic
traces provide no additional measured PV evidence. The [owner receipt](iec-matrix-verification.json)
and [workspace receipt](../../../../../docs/results/2026/11-19/iec-matrix-verification.json)
bind the new evidence and preservation checks. Storage Guard remains below its
required reserve, so source export and fresh installation were not performed.
No environment, dependency, branch, commit, PR, infrastructure or hardware was
created, and recovered-laptop work was not inspected or merged. The portfolio
goal remains active. Next useful work is independent source/metrology review
and a source-compatible uncertainty treatment before admitting a successor DC
response model, field transfer, material comparison or annual yield.
