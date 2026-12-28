# Exact stock and charger sizing for the lossy TalTech profiles

The 100 frozen above-cap TalTech export paths need a common AC
charge rating of at least **1,014.994187 W** and AC discharge rating
of **1,015 W**. This assumes 90% efficiency in each direction and
preserves the previously verified 14.284077 Wh of seasonal export
loss. June 22 sets the charge minimum through closing energy.
July 16 sets the common capacity through the longest internal
drawdown.
[Frozen profiles](../11-28/pv-slew-free-dispatch-findings.md) ·
[Protocol](../../../../successors/pv-slew-lossy-stock-v1/README.md)

| AC charger (W) | Minimum AC-deliverable capacity (Wh) | Common opening interval (AC-deliverable Wh) |
|---:|---:|---:|
| 1,014.994187 | 113.042675 | 44.089711–64.058715 |
| 1,014.997094 | 113.042655 | 44.089711–64.058754 |
| 1,015.000000 | 113.042636 | 44.089711–64.058793 |

Values are rounded for display. The exact records retain the
per-run minimum charge, interval cuts and common opening range.
At the minimum charger the cell-terminal usable stock is
approximately **125.602972 Wh**, and the cell-terminal discharge
power is **1,127.777778 W**. Across the tested charge ratings,
the headroom between the inherited and minimum charge ratings is
5.813 mW. The capacity changes by about 0.000039 Wh.
[Exact records](../../../../successors/pv-slew-lossy-stock-v1/results/study.json)

The independent source audit reconstructed 92 inherited and eight
revised profiles from the literal sample data. It checked the
minimum capacity cuts, AC charge breakpoint and exact stock closure
over 2,356,830 sample steps. The Gitless replay matched byte for byte,
and 20 base and three successor tests passed.
[Verification](pv-slew-lossy-stock-verification.json)

These are minima conditional on the frozen export paths and modeled
efficiencies. Reoptimizing the export paths, dispatch across missing
intervals, and real converter and battery limits remain open.
[EN-03 terminal-resource comparison](../../../../../energy-orchestration/docs/results/2026/12-02/solar-sodium-lossy-stock-findings.md)

## Reproduce the verification

```sh
python3.12 -B scripts/verify_lossy_stock_export.py \
  --freeze-sha256 1073271687a82d300c5a9101b6005ce59ad3bbc9b617457ae1ad16c4a7387e4e \
  --study-sha256 e9e8c940d76b77bbaf7a54af063cbe103690e859e58cae99946ba76a499a5a4b \
  --replay-python python3.11 --audit-python python3.12
```
