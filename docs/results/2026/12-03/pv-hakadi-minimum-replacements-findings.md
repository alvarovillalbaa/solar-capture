# Six TalTech export profiles attain the joint charge and stock target

At **79 Hakadi strings**, all 100 TalTech runs meet their export
floors with **1,014.148331 W AC** charge and **54.302 Wh** of
deliverable stock, rounded to the displayed precision. Exactly
**six original export profiles** must be replaced to attain this
pair of limits. One common opening between 21.696705 and
22.438005 Wh works for every run. The charger is the global
minimum because the June 22 cyclic lower bound applies even
when all 100 export profiles may change.
[TalTech measured data](https://data.taltech.ee/records/6hayh-x0h25) ·
[Charge lower bound](pv-hakadi-charge-threshold-findings.md) ·
[Hakadi terminal measurements](../../../../../storage-density/docs/results/2026/12-03/hakadi-charge-power-findings.md)

| Original run | Independent obstruction at the joint target | Size (mWh) |
|---|---|---:|
| June 22 | End-of-cycle stock deficit | 3.806 |
| July 1 | Drawdown exceeding capacity | 3.832 |
| July 11 | Drawdown exceeding capacity | 1.916 |
| July 29 | Drawdown exceeding capacity | 7.665 |
| August 8 | Drawdown exceeding capacity | 3.832 |
| August 29 | Drawdown exceeding capacity | 36.408 |

Each listed profile fails even if the opening stock or the
other profiles change. The new witness replaces exactly these
six and retains the other 94. Those 94 already require the
exact target capacity, 814529999/15000000 Wh, so a lower capacity
at the same charge rating would require more than six replacements.
The five drawdown repairs meet their export floors exactly.
[Exact replacement roster and waveforms](../../../../successors/pv-hakadi-minimum-replacements-v1/results/study.json)

The first successor retuned August 29 alone alongside June 22.
It reduced the demonstrated capacity from 54.338408 to
54.317330 Wh. The retained July 29 cut alone still required
54.309665 Wh. The follow-up repairs all five violating
drawdown paths with exact ramp-feasible envelopes. It recovers
the capacity target while keeping the August-only outcome.
[August-only method](../../../../successors/pv-hakadi-august-retune-v1/README.md) ·
[August-only verification](pv-hakadi-august-retune-verification.json)

Both studies replayed byte for byte in a Gitless source stage
with network access and writes denied. The audit reconstructed
the literal source bins, verified the June 22 weighted optimum
and closed 1,571,220 stock steps across both common-opening endpoints
in each study. The 20 native solar tests also passed.
[Replacement study method](../../../../successors/pv-hakadi-minimum-replacements-v1/README.md) ·
[Replacement verification](pv-hakadi-minimum-replacements-verification.json)

This is a retrospective, perfect-preview model with 90% efficiency
in each conversion direction. Series-current acceptance and charging
power as a function of state of charge remain unmeasured.

## Reproduce the final audit

```sh
python3.12 -B successors/pv-hakadi-minimum-replacements-v1/run_minimum_replacements.py audit \
  --freeze-sha256 e712155aceaafe9375a59586748e46d87b7ab205eca314a8dce1671f71995c5f \
  --study-sha256 92fbd863d6c4fec57b1c1e82fb250bf4bcfb54a944af10156acc3075c6dfc412
```
