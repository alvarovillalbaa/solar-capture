# Causal persistence and downward-ramp failures

Every tested policy with positive export violated the downward ramp
at least once in July and August. The largest margin fitted to the
June descent labels retained **16.082 kWh of 941.127 kWh (1.71%)**
and still missed the ramp floor by **1 W** on one transition.
Unadjusted persistence exported **951.131 kWh**, with **6,552**
downward violations. Its energy includes trajectories that violated
the constraint used by the perfect-preview reference.
[Frozen study](../../../../successors/pv-slew-causal-persistence-v1/results/study.json)

The replay uses the same 2.1 kW export cap, 420 W/min symmetric ramp,
and ten-second TalTech inverter AC intervals as the finite-preview
benchmark. It starts at zero on each run and bases requests on the
last completed mean and the previous realized export. June contains
34 runs and 255,551 calibration examples with positive lagged
availability. July and August contain 66 evaluation runs across
62 dates and 529,560 ten-second intervals. They are separate from
June for this fitting procedure and belong to the same already-studied
site and archive.
[Protocol](../../../../successors/pv-slew-causal-persistence-v1/protocol.json) ·
[Perfect-preview reference](pv-slew-finite-preview-findings.md)

## July and August trade-offs

The calibrated margin subtracts a June residual rank from the last
completed mean. The one-step arm targets current availability. The
descent arm targets the highest level from which a future descent
could obey the ramp on the realized sequence. Both strategies use
the same decision-time observations.

| Target and June rank | Margin, W | Export, kWh | Share of perfect-preview energy | Downward violations | Worst ramp-floor deficit, W |
|---|---:|---:|---:|---:|---:|
| Zero export | — | 0.000 | 0.00% | 0 | 0 |
| Unadjusted persistence | 0 | 951.131 | 101.06% | 6,552 | 2,030 |
| One-step, 95% | 7 | 945.006 | 100.41% | 6,434 | 2,023 |
| Descent, 95% | 11 | 941.839 | 100.08% | 6,355 | 2,019 |
| One-step, 99% | 67 | 894.076 | 95.00% | 5,289 | 1,963 |
| Descent, 99% | 384 | 664.187 | 70.57% | 2,246 | 1,646 |
| One-step, 99.9% | 588 | 542.411 | 57.63% | 1,412 | 1,442 |
| Descent, 99.9% | 1,017 | 334.285 | 35.52% | 450 | 1,013 |
| One-step, June maximum | 2,012 | 20.020 | 2.13% | 42 | 18 |
| Descent, June maximum | 2,029 | 16.082 | 1.71% | 1 | 1 |

At the 99.9% June rank, descent calibration cut violations by 68%
compared with one-step calibration, while exporting 208.125 kWh
less. The descent arm missed its retrospective target on 255 of
255,551 positive-lag bins in June (0.10%). It missed 1,635 of
263,996 in July (0.62%) and 541 of 264,642 in August (0.20%).
These are observed rates on dependent bins.

## The remaining 1 W violation

The June-maximum descent margin left room to request 71 W at full
availability. At 17:46:20 on July 24 in the archive clock, capped
availability fell from 2,100 W to zero in one step. The previous
realized export was 71 W. The dispatcher requested 71 W, realized
zero and missed the 1 W ramp floor. The event reconstruction is a
post-capture diagnostic of the frozen policy.

An analytic comparison follows from this failure. If availability
clipping is allowed, an export ceiling of 70 W keeps every realized
value in `[0, 70 W]`, which guarantees both 70 W step limits in
this model. Any realized value above 70 W can violate the next
step if availability can fall to zero with no warning. The
post-capture replay set the first output of each run to zero,
then took `min(available, 70 W)` at each subsequent bin. It
exported **63.902 kWh (6.79%)** in July and August with zero
violations. Two source decoders and independent energy formulas
gave identical totals. The control provides a reference for
testing causal lead-time signals.

This replay studies interval means at one site and summer. It
provides no measurement of physical response within the interval.
[Verification receipt](pv-slew-causal-persistence-verification.json)
