# Coefficient variation required by the Cyprus clock-profile fit

The **unique best common temperature coefficient is −0.006 K⁻¹**
inside the registered range [−0.006, −0.002] K⁻¹. Its exact
minimum residual halfwidth is approximately **22.630672 W/m²**.
The original continuous search enclosed the minimum between
22.547254 and 22.630673 W/m². Two opposing constraints from June 5
and August 15 now certify the lower bound over the entire range.
[Prior comparison](pv-cyprus-clock-profile-findings.md) ·
[Published measurements](https://zenodo.org/records/15779578)

If each reading can select a coefficient inside one freely placed
band, the **±20 W/m²** target needs a band more than
**0.001992500 K⁻¹** wide and at most **0.001992505 K⁻¹** wide.
That is about half the registered coefficient range. The upper
witness starts at −0.006 K⁻¹ and ends near −0.004007496 K⁻¹.
It fits the same 18 August episodes and 30 June controls with one
profile of six clock-label corrections capped at ±60 W/m².

| Residual halfwidth target (W/m²) | Minimum coefficient-band width (K⁻¹) | June date in the exclusion certificate |
| ---: | ---: | --- |
| 19 | (0.002790470, 0.002790474] | June 4 |
| 20 | (0.001992500, 0.001992505] | June 5 |
| 21 | (0.001229812, 0.001229817] | June 5 |

Displayed endpoints are rounded outward. Each lower endpoint is
excluded for every possible start of a band of that width, and each
upper endpoint has an exact all-episode witness. The August 15
constraint is common to all three exclusions. The associated
June constraint changes at the tightest residual tested.
[Exact optima and witnesses](../../../../successors/pv-cyprus-gamma-band-v1/results/study.json)

The necessary inequalities link the 16:30 and 17:00 irradiance
corrections in opposing directions. Combining them eliminates
the 16:30 correction. Checking the resulting quadratic in band
start at both caps for the 17:00 correction covers all intermediate
values. The audit independently reconstructs these quadratics and
checks 192 episode assignments across the four feasible fits.
[Frozen method](../../../../successors/pv-cyprus-gamma-band-v1/README.md) ·
[Verification](pv-cyprus-gamma-band-verification.json)

The bands quantify what the declared model needs to explain the
archived readings from one installation. Actual temperature
coefficients, irradiance calibration, clock semantics and the
cause of the 17:00 discrepancy remain unresolved.
