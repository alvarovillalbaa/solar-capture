# Within-episode coefficient changes in the Cyprus fit

The 48 archived episodes need a positive within-episode change in the
effective temperature coefficient to fit either tested irradiance
residual. Even allowing each episode to start at a different coefficient,
the common allowed step must exceed **0.000968750 K⁻¹ per 15 minutes**
at a **20 W/m²** residual halfwidth. A cap of **0.001031495 K⁻¹ per
15 minutes** admits a joint fit with one bounded irradiance correction
profile. [Frozen method](../../../../successors/pv-cyprus-gamma-drift-v1/README.md) ·
[Cyprus archive](https://zenodo.org/records/15779578)

| Residual halfwidth | Excluded step cap, K⁻¹ per 15 min | Feasible step cap, K⁻¹ per 15 min |
| ---: | ---: | ---: |
| 20 W/m² | 0.000968750 | 0.001031495 |
| 21 W/m² | 0.000578125 | 0.000646973 |

Endpoints are rounded outward. Raising the residual allowance by
1 W/m² lowers the minimum step requirement by at least 33%. At 20 W/m²,
the excluded cap limits one step to about 24% of the entire registered
coefficient range. A rate cap describes the most change allowed in any
step. Individual steps can be smaller.
[Exact primal paths and duals](../../../../successors/pv-cyprus-gamma-drift-v1/results/study.json)

The lower bound combines the June 5 transfer from 17:00 to 16:30 with
the August 15 transfer in the opposite direction. At each tested lower
endpoint, even allowing every electrical transfer to choose its own
coefficient endpoints leaves too much residual. The constructive
witness assigns a single coefficient to both power channels
at each measurement and meets the step cap along every full episode.
The 17:00 irradiance correction reaches the inherited +60 W/m² cap
in both witnesses.

Both brackets remain wider than the registered numerical resolution of
0.000015625 K⁻¹ per 15 minutes. The remaining gap includes the effect of
choosing the six irradiance corrections and the linked coefficient paths
jointly. Model compatibility on these reused episodes leaves actual
irradiance calibration, temperature-coefficient drift and the cause of
the discrepancy open.
[Verification](pv-cyprus-gamma-drift-verification.json) ·
[Prior independently variable bands](pv-cyprus-gamma-band-findings.md)
