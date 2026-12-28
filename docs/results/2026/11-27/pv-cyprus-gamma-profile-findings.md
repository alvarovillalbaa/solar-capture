# Tighter thermal step bounds for the Cyprus episodes

At a residual halfwidth of **20 W/m²**, the smallest allowed change in
the effective temperature coefficient per 15-minute step lies in
**(0.000974840, 0.001011497] K⁻¹** across the 48 episodes. At **21 W/m²**,
it lies in **(0.000582164, 0.000641129] K⁻¹**. Each upper endpoint
admits a single irradiance correction profile shared across all episodes,
with corrections within ±60 W/m² and coefficients in [−0.006, −0.002] K⁻¹.
[Frozen method](../../../../successors/pv-cyprus-gamma-profile-v1/README.md) ·
[Cyprus archive](https://zenodo.org/records/15779578)

| Residual halfwidth | Excluded step cap, K⁻¹ per 15 min | Feasible step cap, K⁻¹ per 15 min | Reduction in interval width |
| ---: | ---: | ---: | ---: |
| 20 W/m² | 0.000974840 | 0.001011497 | 41.6% |
| 21 W/m² | 0.000582164 | 0.000641129 | 14.4% |

The table rounds endpoints outward. The opposed June 5 and August 15
transfers force incompatible 16:30 corrections throughout the allowed
17:00 correction range at both lower endpoints. This exclusion covers
all admissible shared profiles. At each upper endpoint the auditor
reconstructs temperature, adjusted irradiance and the two DC gain paths
for every episode. Exact endpoints and all coefficient trajectories are
recorded in the study. [Exact certificates and paths](../../../../successors/pv-cyprus-gamma-profile-v1/results/study.json)

Optimizing the coefficient paths at the inherited irradiance profile
produced both improved upper endpoints. All six additional profiles
from the relaxed transfer model failed at the corresponding incumbent
step cap. Refitting irradiance with the optimized paths held fixed gave
no further improvement at either target. Both brackets remain wider
than the desired 0.000015625 K⁻¹ per 15-minute step. A stronger global
bound can retain shared coefficients across adjacent transfers, where
the opposing-pair calculation relaxes those links.
[Prior drift study](pv-cyprus-gamma-drift-findings.md)

These bounds quantify compatibility with the inherited irradiance,
temperature, power and gain boxes on the same archive. Physical
coefficient drift and instrument calibration remain open.
[Verification](pv-cyprus-gamma-profile-verification.json)
