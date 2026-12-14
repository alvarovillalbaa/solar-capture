# Cyprus 15-minute irradiance and DC power forecast

The June-trained profile reduced July–August irradiance MAE from
52.10 to 31.52 W/m² and point DC MAE from 50.42 to 45.08 W on the same
2,552 daylight links with the ending-calibrated recursive temperature
forecast. The DC gain recovered 17.6% of the difference between origin
irradiance and the realized-ending-irradiance comparator at the same
temperature. The study met its registered criterion of lower pooled
irradiance MAE and lower DC MAE in both months. [Frozen study](../../../../successors/pv-cyprus-irradiance-v1/results/study.json)

## Method

The 96 printed clock slots each had 20 observations from June 1–20.
The 419 daylight links from June 21–30 selected the weights by
irradiance MAE from 15 candidates. The selected model adds 75% of
the origin deviation from the June profile to the profile at the
ending label. Selection assigned zero weight to the last step's change
in that deviation. Prior-step and clock support were available on all
selection and evaluation links. This is a retrospective replay of
measurements from one test installation. [Registered protocol](../../../../successors/pv-cyprus-irradiance-v1/protocol.json) · [University of Cyprus archive](https://doi.org/10.5281/zenodo.15779578)

All five irradiance inputs feed the same frozen thermal trajectories and
June-calibrated DC scale at −0.0037 K⁻¹. The ending irradiance row uses a
measurement taken at the target label. Measured origin DC persistence
gives 55.57 W pooled MAE. [Parent DC study](pv-cyprus-dc-findings.md) · [Sandia PVWatts point model](https://pvpmc.sandia.gov/modeling-guide/2-dc-module-iv/point-value-models/pvwatts/)

| Irradiance input | Irradiance MAE (W/m²) | DC MAE, beginning calibration (W) | DC MAE, ending calibration (W) |
| --- | ---: | ---: | ---: |
| Origin persistence | 52.10 | 52.48 | 50.42 |
| Last difference extrapolated | 33.12 | 49.56 | 47.71 |
| June profile change with full origin deviation | 32.52 | 46.80 | 45.41 |
| June-selected profile with 75% origin deviation | 31.52 | 46.08 | 45.08 |
| Observed ending irradiance | 0.00 | 21.45 | 20.15 |

On 1,306 July links the selected forecast lowers ending-calibrated DC
MAE from 46.96 to 45.55 W. On 1,246 August links it lowers DC MAE
from 54.05 to 44.59 W. Irradiance MAE improves on all 62 days.
DC MAE improves on 43 days and worsens on 19. The full-deviation
profile improves DC MAE on 45 days, even though its pooled DC MAE is
0.33 W higher than the selected profile. The largest selected
ending-calibrated DC error is 626.24 W, compared with 664.90 W for
persistence and 916.36 W for extrapolation. [Exact monthly and daily summaries](../../../../successors/pv-cyprus-irradiance-v1/results/study.json)

## Applicability

The results cover 15-minute printed labels on the inherited
complete-case daylight sample. Exact measurement windows and
availability at physical issue time still need confirmation. The
comparison measures point DC error at one installation across two
summer months. Other sites, winter conditions and AC energy yield
require separate evaluation.
