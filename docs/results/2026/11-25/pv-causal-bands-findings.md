# Causal PV bands reach the full modeled power range

With an authored 4,620 W ceiling, all three methods produce a
**4,620 W median band at 150 seconds** on active held-out windows.
The history-conditioned model covers **49 of 62 days** across every
scored forecast in each day. The constant-rate model covers **61**.
The conditioned model misses its registered test of narrower power
bands with at least the baseline day coverage.
[Frozen method](../../../../successors/pv-causal-bands-v1/README.md) ·
[TalTech dataset](https://doi.org/10.48726/6hayh-x0h25).

| Causal model, 4,620 W ceiling | Fully covered days / 62 | Active windows with all 30 bins covered / 9,515 | Active median band width at 150 s (W) | Mean active five-minute energy band width (Wh) |
| --- | ---: | ---: | ---: | ---: |
| Constant-rate | 61 | 9,515 | 4,620 | 382.18 |
| Pooled by forecast horizon | 53 | 9,502 | 4,620 | 378.83 |
| Conditioned on recent power | 49 | 9,494 | 4,620 | 371.59 |

The pooled horizon model contains the five-minute energy in all 9,515
active windows despite missing individual ten-second bins in 13
windows. The energy check sums the lower and upper power limits,
which can still contain the measured energy when a power limit is
crossed at a particular time. The conditioned model's energy band
covers 9,508 active windows. [Exact fit, ranks and all failed forecast times](../../../../successors/pv-causal-bands-v1/results/study.json).

The 4,200 W nameplate is exceeded by the already completed anchor
in 407 windows and by at least one target mean in 937 windows across
51 days. The largest target mean is 4,266 W. With the nameplate cap,
every model covers 11 days. The authored 4,620 W ceiling
contains all anchors and target means in the evaluated cohort. That
is an observed bound for this comparison. It leaves the inverter's
physical tolerance and transfer to other output conditions open.

The models use only complete source-clock histories at forecast origin.
The June development and calibration cohorts contain 4,297 and 4,303
complete windows, and July–August contains 17,781. Over all three
months there are 13 origins with missing history and 10 with a
missing target after complete history. Day coverage refers to all
scored windows in the day. The results describe one previously
analyzed AC inverter and ten-second means. They support evaluating
energy and short-term power coverage as distinct targets.
[Independent timestamp and coverage audit](../../../../successors/pv-causal-bands-v1/results/audit.json) ·
[Data descriptor](https://doi.org/10.1038/s41597-025-04747-w) ·
[Verification](pv-causal-bands-verification.json).
