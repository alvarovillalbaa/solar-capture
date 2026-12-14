# Auxiliary consumption during TalTech discharge

Powering an auxiliary only while the battery exports allows
**58 µW** across all 100 TalTech runs at the original 54.302 Wh
deliverable capacity if the export profiles are retuned. The same
per-run 1 mWh export tolerance and common opening and closing
reserve apply. At that exact capacity the archived exports allow
**0 W**, because the August 14 drawdown already binds over a
four-minute interval. The result uses the ten-second mean PV
measurements and a modeled ideal auxiliary switch.
[TalTech measured data](https://data.taltech.ee/records/6hayh-x0h25) ·
[Continuous auxiliary comparison](pv-slew-standby-grid-findings.md)

Each of the six smaller-count Hakadi cutoff settings supports
**61.145454… µW** with the archived exports. The additional
available cell work is sufficient to absorb the deeper short-term
drawdown. The limit then comes from returning to the opening
reserve on June 22, where the archived path discharges in 154
intervals. At greater draw that run lacks the energy to return to
its opening reserve, even with more storage capacity.

| Deliverable capacity, rounded (Wh) | Compatible setting | Exact fixed-export threshold, rounded (µW) |
|---:|---|---:|
| 54.302000 | Original dispatch witness | 0 |
| 54.302336 | 105 strings at 1C, 10 mV grid, ±2.5 mV common error | 61.145455 |
| 54.312156 | 55 strings at 2C, 1, 5 or 10 mV grid, ±1 mV | 61.145455 |
| 54.584884 | 55 strings at 2C, 5 or 10 mV grid, ±0.5 mV | 61.145455 |

The 58 µW retune preserves feasible stock by reducing discharge
before projecting export onto the ramp limit. At 59 µW that
construction misses the July 9 export floor by about 0.014 µWh.
A separate necessary bound on unrestricted retuning is about
57.523 W, set by the August 30 trace. It uses charge conversion
loss and the minimum number of energized intervals implied by
the ramp and export requirements. This upper bound
leaves the globally attainable auxiliary rating open.

The first frozen capture stopped on an export-envelope return type
before writing any outcome. The corrected version retains the same
data and mathematical rules. The two independent audits closed
1,571,220 and 6,284,880 stock transitions, respectively, including
both opening-interval endpoints. Both captures replayed byte for
byte with Python 3.11 and were audited with Python 3.12. All modeled
switching occurs at ten-second boundaries. Wake energy, idle
consumption, and behavior below ten seconds remain unmeasured.
[First capture failure](../../../../successors/pv-slew-discharge-aux-v1/results/capture-failure.json)

- [Retuned method](../../../../successors/pv-slew-discharge-aux-v1.1/README.md) · [Retuned verification](pv-slew-discharge-aux-verification.json)
- [Fixed-export method](../../../../successors/pv-slew-discharge-aux-grid-v1/README.md) · [Fixed-export verification](pv-slew-discharge-aux-grid-verification.json)

Run the bounded Gitless verifications from the `solar-capture`
root with `energy-orchestration` beside it.

```sh
python3.12 -B successors/pv-slew-discharge-aux-v1.1/verify_export.py \
  --freeze-sha256 76a61c054e635b81875495f23f23eb321742b51cbfd60c64118fe1d0ba428e3e \
  --study-sha256 c34b92d20785fecef551becc670a80501a28514bd569c52a51ccaf9363811cf4 \
  --replay-python "$(command -v python3.11)" --audit-python "$(command -v python3.12)"
python3.12 -B successors/pv-slew-discharge-aux-grid-v1/verify_export.py \
  --freeze-sha256 75602d88c44350925cc510f683400ee67823edbb064e2fe541d0f5a436cf0075 \
  --study-sha256 bb69f651b09fec78837aeeef5d98d81e68e83208db56671003a316e12b959cc8 \
  --replay-python "$(command -v python3.11)" --audit-python "$(command -v python3.12)"
```
