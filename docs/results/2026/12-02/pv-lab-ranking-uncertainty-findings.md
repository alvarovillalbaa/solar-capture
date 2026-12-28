# How easily the outdoor PV power maps tie

Across all 2,857 scored August readings, interpolation of
power per irradiance leads watt interpolation by **0.000805 W**
in mean absolute error. With the July gains and predictions
fixed, the lead can disappear with **±0.044640 W** of independent
reference-power error per reading, or with a **+0.066191 W**
common offset. On the 338 added triangle points, watts lead
power per irradiance by **0.048011 W**. There the corresponding
tie requires **±1.400273 W** independently or **+1.602716 W**
as a common offset. These are thresholds on perturbed reference
power. They describe the fixed August comparison under the
tested error structures.
[IEA PVPS Task 13 measurements](https://pvpmc.sandia.gov/datasets/iea-pvps-task-13-module-validation-dataset/) ·
[Prior laboratory transfer](pv-sparse-lab-transfer-findings.md)

| August support | Observed leader | Runner-up | MAE lead (W) | Least independent halfwidth for tie (W) | Nearest common offset for tie (W) |
|---|---|---|---:|---:|---:|
| All 2,857 points | Power per irradiance | Watts | 0.000805 | 0.044640 | +0.066191 |
| 2,519 rectangular points | Fixed coefficient | Power per irradiance | 0.001396 | 0.008752 | +0.032944 |
| 338 added triangle points | Watts | Power per irradiance | 0.048011 | 1.400273 | +1.602716 |

Every map has the smallest MAE in at least one regime. From
400 to below 800 W/m², the fixed coefficient leads below 50 °C
and power per irradiance leads at or above 50 °C. At or above
800 W/m² the temperature ordering of those two maps
switches. The low-irradiance, high-temperature bin has no
admitted observations.

| POA irradiance (W/m²) | Back temperature (°C) | Readings | Fixed coefficient MAE (W) | Watts MAE (W) | Power per irradiance MAE (W) |
|---|---|---:|---:|---:|---:|
| 100 to below 400 | Below 50 | 353 | 8.460 | **8.358** | 8.414 |
| 100 to below 400 | At least 50 | 0 | — | — | — |
| 400 to below 800 | Below 50 | 838 | **7.226** | 7.298 | 7.267 |
| 400 to below 800 | At least 50 | 450 | 14.180 | 13.969 | **13.959** |
| 800 to 1,100 | Below 50 | 63 | 14.500 | 14.066 | **14.036** |
| 800 to 1,100 | At least 50 | 1,153 | **3.755** | 3.821 | 3.830 |

The audit independently extracted the laboratory matrix, checked
the three July gain conditions and verified all 6,998 source
dispositions and 30,893 tie vertices. The exact replay and
audit ran in a read-only, network-denied Gitless export. The
native verifier passed 20 unit tests and replayed 254 scheduled
outcomes, integrated 18 annual traces and validated 17 FND-01
envelopes.

These are results for one module and site across two previously
used months. The reference-power perturbation leaves the irradiance,
temperature, gain and cohort membership fixed. A calibrated power
error, input sensor uncertainty and seasonal or cross-site transfer
remain open. The publisher lists further months. Their download
remained inaccessible from the available environment.

[Frozen method](../../../../successors/pv-lab-ranking-uncertainty-v1/README.md) ·
[Exact per-regime results](../../../../successors/pv-lab-ranking-uncertainty-v1/results/study.json) ·
[Verification](pv-lab-ranking-uncertainty-verification.json)

## Reproduce the verification

```sh
python3.12 -B scripts/verify_pv_ranking_export.py \
  --freeze-sha256 86bca25eaf25d65174ea239c1e809d721ad901e8eac8b92e8e8f8ca8b3038af2 \
  --study-sha256 132efafb493d8dedb84814cf9e2c8663188c77412c5565d901032d513ea0a390 \
  --replay-python python3.11 --audit-python python3.12
```
