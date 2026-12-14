# Calendar stability of the August photovoltaic map ranking

The map that interpolates power per unit irradiance leads
on all 2,857 matched August readings with the original July
gains. It stays first in **919 of 960** combinations of full
calendars and one-date deletions. Omitting July dates alone
preserves the pooled winner. Omitting **August 25** alone
makes direct watt interpolation first. Omitting **August 26**
alone makes the fixed temperature-coefficient map first.
[Original August ranking](../12-02/pv-lab-ranking-uncertainty-findings.md) ·
[Frozen calendar method](../../../../successors/pv-lab-calendar-stability-v1/README.md)

| August cohort | Original leader | Changed after July deletion only (of 29) | Changed after August deletion only (of 31) | Changed after one deletion in each month (of 899) |
|---|---|---:|---:|---:|
| All matched readings | Power per irradiance | 0 | 2 | 39 |
| Rectangular support | Fixed coefficient | 2 | 8 | 242 |
| Added triangle support | Watt interpolation | 0 | 0 | 0 |

Watt interpolation leads on the added triangle readings in
**all 960 cases**. Its smallest MAE advantage over power per
irradiance is **0.039230 W** when July 6 and August 26 are
both omitted. Equal weight per nonempty August date keeps
the pooled and triangle leaders and switches the rectangular
lead from the fixed coefficient to power per irradiance.

The source has **29 printed July dates and 31 August dates**.
The calibration gain is recomputed only from retained July
rectangular readings in each role. August responses enter
only the scores. The audit reconstructs all 6,998 original
row dispositions, 90 gain certificates and 2,880 cohort
scores with the independent matrix reader. The result gives
deterministic sensitivity within one measured module and
site. The deletion cases share observations, and seasonal
or cross-site transfer remains open.
[Exact gains, MAEs and witnesses](../../../../successors/pv-lab-calendar-stability-v1/results/study.json) ·
[Replay and audit](pv-lab-calendar-stability-verification.json)

To reproduce the receipt from the repository root, run
`python3.12 -B scripts/verify_pv_calendar_export.py` with
`--replay-python` pointing to an existing Python 3.11 executable
and `--freeze-sha256` and `--study-sha256` set to the receipt pins.
