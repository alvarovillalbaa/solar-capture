# Linked coefficient paths close the Cyprus drift intervals

For the 48 Cyprus episodes, an effective temperature coefficient can
meet a **20 W/m²** irradiance residual halfwidth with at most
**0.000974903 K⁻¹ per 15-minute step**. The global proof excludes
**0.000974840 K⁻¹ per step** and every smaller allowance. At **21 W/m²**,
the corresponding interval is **(0.000582164, 0.000582226] K⁻¹**.
The coefficients still lie in [−0.006, −0.002] K⁻¹ and share six
clock corrections within ±60 W/m². [Cyprus archive](https://zenodo.org/records/15779578) ·
[Frozen method](../../../../successors/pv-cyprus-linked-thermal-v1-0-1/README.md)

| Residual halfwidth | Excluded step cap, K⁻¹ per 15 min | Feasible step cap, K⁻¹ per 15 min | Reduction in interval width |
| ---: | ---: | ---: | ---: |
| 20 W/m² | 0.000974840 | 0.000974903 | 99.83% |
| 21 W/m² | 0.000582164 | 0.000582226 | 99.90% |

Endpoints are rounded outward. Each exact interval is
0.00000006103515625 K⁻¹ wide, or 1/256 of the registered width
of 0.000015625 K⁻¹. Raising the residual allowance by 1 W/m² reduces
the required step cap by about 40.3% under these model conditions.
[Exact intervals and paths](../../../../successors/pv-cyprus-linked-thermal-v1-0-1/results/study.json)

Two June 5 transfers share the coefficient at 17:00. The August 15
reverse transfer constrains the 16:30 irradiance correction. Choosing
within that interval and using the same June coefficient for both
transfers gives a candidate at 16:15. At 20 W/m², the two revisions are
from −15.5214 to −10.1731 W/m² at 16:15 and from −3.8556 to −3.9140 W/m²
at 16:30. The other four corrections retain their prior values. All
18 tested rates in the corrected search admitted full physical paths
at the midpoint of the corresponding 16:30 correction interval.

The independent auditor reconstructed temperature, irradiance and
both DC gains for all 48 episodes at each reported upper endpoint.
The lower endpoints come from the earlier opposing-transfer proof.
The first capture used the wrong receiver extremum. Its 19 rejected
rates and original method remain archived with the correction record.
[Prior exclusions](pv-cyprus-gamma-profile-findings.md) ·
[First attempt and deviation](../../../../successors/pv-cyprus-linked-thermal-v1-0-1/deviation.md)

The bounds establish retrospective compatibility with the archived
measurements and the registered parameter boxes. Physical temperature
coefficient drift and sensor calibration still require independent
measurements. [Verification](pv-cyprus-linked-thermal-verification.json)
