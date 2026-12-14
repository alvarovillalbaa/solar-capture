# Measured module-month and sample aggregation diagnostics

The [new successor](../../../../successors/measured-module-intake-v1/README.md)
preserves the official July2018 CSV, characterization workbook, dataset index
and complete167-page report: **9,953,458 source bytes**. Exact direct URLs came
from the official download links' Location headers; initial zero-body redirect
outcomes remain. Prior DNS/cache/download failures remain unchanged. The source
concerns one SUPSI crystalline-silicon module, separate from the20older NREL
module labels and three PVGIS resource sites. No new physical measurement was made.

The [source review and derivation](../../../../successors/measured-module-intake-v1/reference.md)
records complete text/visual inspection of Annex1 pages164–165. The report links
the characterization to five-minute outdoor I-V sampling, module temperature,
irradiance and nearby-tower weather. The index calls the readout back-of-module
temperature. Exact CSV timezone, interval averaging, wind height, serial mapping,
joint uncertainty and independent source/rights review remain unresolved.
The raw CSV has no unit row. **All following numeric temperature comparisons
are conditional on the explicitly registered C/Wm−2/ms−1 interpretation.** They
are sample diagnostics, with no physical accuracy or temporal-mean claim.

The workbook directly stores U0=29.84 and U1=3.44 at U9/V9, with units in U8/V8.
Both published coefficients are used unchanged alongside the older generic
Faiman25/6.84 reference. The study performs no coefficient, offset or clock fit.
All **3,372 source rows and33,720numeric slots** remain:31,969numeric values and
1,751missing values. Each arm has3,146paired rows and226explicit refusals from
missing Tbom,irradiance,ambient temperature or wind. Refusals and missingness are
never filled or converted to zero. The same source pairs are reused across arms.

| Fixed reference | Conditional bias enclosure, K | Conditional RMSE enclosure, K |
| --- | ---: | ---: |
| Generic25/6.84 | [-0.943534,-0.943533] | [2.778717,2.778718] |
| Source29.84/3.44 | [-1.492387,-1.492386] | [2.793584,2.793585] |

Source-characterized coefficients have slightly larger descriptive RMSE here.
This is a negative comparative result for the registered sample calculation,
with no calibrated physical ranking or independent holdout. Maximum absolute
sample residuals exceed27K in both arms; none are deleted as outliers. Published
characterization uncertainties are not imported as per-row meter bounds.
Arithmetic enclosures do not represent sensor uncertainty or confidence intervals.

There are290literal clock-hour groups per arm, of which213contain all12distinct
five-minute labels. This is a nominal sample grid, not proven full-time coverage.
All77partial groups per arm remain. No UTC reconstruction, night filling, energy
integration, annual yield or temporal-average interpretation is performed.

For D=U0+U1w, the exact finite-sample aggregation difference is

delta = mean(G/D) - mean(G)/mean(D)
      = mean(G)[mean(1/D)-1/mean(D)] + cov(G,1/D).

The first component is nonnegative; covariance can reverse the total sign.
The point and grouped predictions retain the ambient sample mean identically.
Observed group signs are:

| Fixed reference | Positive | Negative | Zero | Nominal-complete positive/negative |
| --- | ---: | ---: | ---: | ---: |
| Generic | 219 | 58 | 13 | 173/40 |
| Source | 186 | 91 | 13 | 151/62 |

Across all observed groups, generic differences range from an enclosure
[-0.631944,-0.631943]K to[0.358345,0.358346]K; source differences range from
[-0.356357,-0.356356]K to[0.133416,0.133417]K. The negative extrema occur at the
same complete12-sample group, July6at11. Positive extrema involve partial groups
(six generic samples and nine source samples). Restricting the displayed
positive maximum to nominal-complete groups gives[0.320615,0.320616]K and
[0.119609,0.119610]K. This separate display does not replace the full registered
group set. These are finite observed-sample effects, not continuous within-hour
extrema or errors of the earlier ERA5-based envelope.

The [complete point table](../../../../successors/measured-module-intake-v1/results/rows.csv)
retains6,744arm/row roles, including452refused roles. The
[group table](../../../../successors/measured-module-intake-v1/results/groups.csv)
retains580sample identities. Together they carry7,324rows/52,428cells. All930
explicit workbook cells are parsed and stream-hashed without executing formulas.
The [analysis](pv-measured-source-analysis.json) provides outward display bounds
and refusal categories; exact per-row/group fractions remain in the tables.

The [separate audit](../../../../successors/measured-module-intake-v1/results/audit.json)
imports neither primary source nor model code. It uses Decimal parsing/integer
ratios for all source cells, DOM for the workbook, Decimal96directed cohort
arithmetic, and alternative Jensen/covariance expressions for every group.
Sixteen controls per runtime, four exact study/audit replays on Python3.11/3.12
and14whole-report corruptions pass. Six FNDartifacts, one source dataset record
and18hash/producer/unit refusals retain provenance without rights grants or
empirical admission. Twenty native tests per runtime and the original254scheduled
rows,18independent annual traces and17FNDenvelopes pass. The historical native
verifier PYTHONPATHfailure remains preserved; owner root is explicitly included.

The [owner receipt](pv-measured-source-verification.json) and
[workspace receipt](../../../../../docs/results/2026/11-21/pv-measured-source-verification.json)
bind preservation and readbacks. Source/code/tests were frozen before the first
complete comparison, after documented source exposure. No untouched holdout,
independent physical replication, physical validation, native admission, optical
gain, cooling benefit or EN03generation interface is established.

Next:resolve unit/time/window and sensor metadata, inspect per-reading quality
and joint metrology, then register genuinely separate periods and intended-use
tolerances before model identification or physical accuracy claims. The module
backside readout must remain separate from active-cell temperature.

Storage Guard found9.4GiB free versus34GiB required. The initial source/evidence
caps were explicitly increased to12/24MiB only for this workstream after HEAD
showed the necessary report at9,335,018bytes. The30GiB reserve is unchanged;
no installation, environment, build, worktree or database was created. Fresh
export/install remain gated. No publication, hardware action, operating authority
or recovered-laptop merge occurred. The full research portfolio goal remains active.
