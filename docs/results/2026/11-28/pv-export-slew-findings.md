# Averaging hides the export cost of limiting solar ramps

At a **2.1 kW** export cap and a **420 W/min** limit in both directions,
the greatest modeled export without storage is **1,613.888 kWh** on
the ordered ten-second means. The cap alone permits **1,667.058 kWh**.
Five- and fifteen-minute means both erase the **53.171 kWh** difference.
One-minute means hide **35.053 kWh** of it.
[TalTech inverter records](https://data.taltech.ee/records/6hayh-x0h25) ·
[Static cap comparison](../11-25/pv-export-cap-bias-findings.md)

| Mean interval at 2.1 kW and 420 W/min | Upward-only export (kWh) | Symmetric export (kWh) | Symmetric loss from cap-only export (kWh) |
|---|---:|---:|---:|
| 10 seconds | 1,635.265 | 1,613.888 | 53.171 |
| 1 minute | 1,657.162 | 1,648.941 | 18.117 |
| 5 minutes | 1,667.058 | 1,667.058 | 0 |
| 15 minutes | 1,667.058 | 1,667.058 | 0 |

At five minutes the permitted change is already the entire 2.1 kW
cap. The apparent zero cost follows from that arithmetic. At ten
seconds, the upward-only rule costs **31.794 kWh**. Meeting the
falling limit as well costs **21.377 kWh** more, even with exact
future availability. July contributes **28.174 kWh** of the native
symmetric loss. The largest daily overestimate is **2.269 kWh**
on July 1.

At the **4.2 kW** cap and the same slew limit, fifteen-minute
means overestimate the ten-second maximum by **199.661 kWh**.
Even at the tighter **42 W/min** limit, where the quarter-hour
model still binds, it overestimates by **267.497 kWh** at 2.1 kW
and **500.471 kWh** at 4.2 kW.
[Full grid, monthly estimates and day-level energies](../../../../successors/pv-export-slew-v1/results/study.json)

Clipping precedes averaging everywhere. The 8,729 admitted quarters
form 100 contiguous runs on 92 source dates. The independent audit
reconstructed each quarter and matched 64 ordered envelopes across
15,223,376 path positions. A Gitless replay reproduced the result
byte for byte. [Method](../../../../successors/pv-export-slew-v1/README.md) ·
[Audit](../../../../successors/pv-export-slew-v1/results/audit.json) ·
[Verification](pv-export-slew-verification.json)

The model puts all measured generation at the export boundary
and resets the endpoint constraint at source-date boundaries and
gaps. Its symmetric limit gives an offline bound with perfect
future availability. Actual meter export, conditions within each
ten-second interval and controller performance require separate
measurements.
