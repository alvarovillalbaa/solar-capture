# A bounded common irradiance profile at the Cyprus clock labels

The 18 selected August episodes and 30 June controls can
share one six-label irradiance correction bounded by
±60 W/m² and fit with **±17.866 W/m²** of residual error when
each reading may choose its own temperature coefficient.
The same correction family needs **±23.201 W/m²** with the
earlier fixed coefficient of −0.0037 per kelvin.
[Published Cyprus measurements](https://zenodo.org/records/15779578) ·
[Earlier pulse and step analysis](pv-cyprus-irradiance-bias-findings.md)

The table holds the common correction cap at ±60 W/m² and
uses the per-reading coefficient range. Each number is the
minimum uniform residual halfwidth in W/m². The fit may still
choose a different residual at each episode and label.

| Labels available to the common correction | August fit | Joint August and June fit | June controls admitted by the August profile at ±20 W/m² |
| --- | ---: | ---: | ---: |
| 17:00 only | 26.089 | 26.089 | 30/30 |
| 17:00, 17:15 and 17:30 | 18.385 | 22.309 | 0/30 |
| All six labels from 16:15 to 17:30 | 2.730 | 17.866 | 0/30 |

The June column scores the particular profiles returned by
the exact solver, whose objective minimizes the August
residual alone. With all six labels, adding June to the fit raises
the minimum residual from about 2.73 to 17.87 W/m².
At a narrower ±40 W/m² correction cap, the joint six-label
fit needs ±21.929 W/m² even with per-reading coefficients.
The model therefore needs both a sufficiently wide correction
and support before 17:00 to fit the joint cohort within a
20 W/m² residual under this relaxation.

Each reported optimum has a feasible clock profile and an exact
dual certificate. The audit also reconstructs positive adjusted
irradiance and shared thermal factors for the fitted electrical
channels. These sensitivities use the printed clock labels.
They leave actual irradiance error, timing semantics, shading
and electrical operating changes open.
[Model and proof](../../../../successors/pv-cyprus-clock-profile-v1/README.md) ·
[Exact profile results](../../../../successors/pv-cyprus-clock-profile-v1/results/study.json)

## One temperature coefficient for all readings

With one common coefficient between −0.006 and −0.002 per
kelvin, the smallest joint residual is bounded by **22.547254
to 22.630673 W/m²**. This excludes a residual of ±20 W/m²
throughout the registered coefficient range, even when all six
labels can have additive corrections of up to ±60 W/m².
The lower bound comes from 20 certified intervals that cover
the full coefficient range. A feasible fit at −0.006 per
kelvin gives the upper bound. It had the smallest residual
among the 41 coefficients evaluated individually.

The interval for the minimum is about 0.0834 W/m² wide.
The search reached its registered subdivision depth before
attaining the intended 0.05 W/m² width. The bounds establish
the ±20 W/m² exclusion and leave the exact minimizing
coefficient unresolved.
[Shared coefficient method](../../../../successors/pv-cyprus-shared-gamma-v1/README.md) ·
[Exact shared coefficient results](../../../../successors/pv-cyprus-shared-gamma-v1/results/study.json) ·
[Verification](pv-cyprus-clock-profile-verification.json)
