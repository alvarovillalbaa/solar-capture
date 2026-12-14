# How much cap-energy information survives a quarter-hour summary?

At a hypothetical **2,100 W** cap, the ten-second TalTech reference
is **1,667.058 kWh**. Keeping only each quarter-hour mean leaves a
**691.075 kWh** interval between compatible capped energies. Keeping
the observed extrema narrows it to **105.730 kWh**. Adding counts
and sums in **256 W** bands narrows it to **0.885 kWh**, from
**1,666.389 to 1,667.274 kWh**.
[TalTech measurements](https://data.taltech.ee/records/6hayh-x0h25) ·
[Original matched cap study](../11-25/pv-export-cap-bias-findings.md)

| Quarter-hour information | Width at 2,100 W (kWh) | Maximum width over all real nonnegative caps (kWh) | Occupied bands across the summer |
| --- | ---: | ---: | ---: |
| Mean only | 691.075 | 693.204 | — |
| Mean and attained extrema | 105.730 | 108.065 | — |
| Extrema and 1,024 W bands | 2.214 | 22.247 | 10,840 |
| Extrema and 512 W bands | 1.459 | 9.313 | 15,108 |
| Extrema and 256 W bands | 0.885 | 3.440 | 22,675 |

The largest 256 W-band width occurs at **888.667 W**. The result
holds with boundaries fixed before the cap is chosen. Each occupied
band requires an identifier, a sample count and an exact sum of
power readings, in addition to the block metadata and extrema.
The count of occupied records is not a compressed byte estimate.

All summaries use the same 8,729 quarter-hours and 785,610
ten-second means. The mean-only upper endpoint at each registered
cap exactly recovers the earlier result of capping the quarter-hour
mean. Its lower endpoint uses the modeled 0–4,620 W support. For the
other summaries, witness profiles contain the observed minimum
and maximum. The sharp envelopes allow any rearrangement consistent
with the summaries on the integer milliwatt grid.

The audit rebuilds both witness profiles independently and checks
all 83,322 breakpoints. Piecewise linearity covers every intermediate
cap. The study concerns a flat hypothetical limit on generation at
one residence in summer. Actual net export, load, inverter response and
variation within the measured ten-second means remain unresolved.
[Frozen method](../../../../successors/pv-export-summary-bounds-v1/README.md) ·
[Exact results](../../../../successors/pv-export-summary-bounds-v1/results/study.json) ·
[Verification](pv-export-summary-bounds-verification.json)
