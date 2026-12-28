# Reoptimizing export reduces the TalTech buffer requirement

The 100 archived TalTech runs fit within **70 Wh of AC-deliverable
storage** when export can move between ten-second intervals. At the
same 1,015 W AC charge and discharge ratings, the fixed export schedules
required 113.042636 Wh. The reoptimized witness reduces the sufficient
capacity by **38.1%**. It changes 13 runs. Every run delivers at least
its archived export minus 0.001 Wh. The largest shortfall is
0.000925 Wh rounded up, and all positive shortfalls sum to less than
0.003688 Wh.
[Fixed schedules](pv-slew-lossy-stock-findings.md) ·
[Exact result](../../../../successors/pv-slew-stock-reoptimization-v1.1/results/study.json)

The true minimum for this comparison lies between **50.379937 Wh and
70 Wh**, with endpoints rounded outward. The June–August run roster,
2.1 kW export cap, 420 W/min symmetric ramp, two 90% efficiencies
and cyclic stock are unchanged. Any opening stock from 34.162 through
36.166 Wh works with 70 Wh of capacity, rounding the interval inward.
The proposed 35 Wh opening lies inside this range. July 1 sets the
largest drawdown of the final witness, while the July 16 certificate
sets the lower bound. On the cell-terminal side of the modeled
discharge loss, 70 Wh deliverable corresponds to about 77.778 Wh.

| Construction | Sufficient AC-deliverable stock (Wh) |
|---|---:|
| Inherited fixed export | 113.042636 |
| First two joint proposals | 93.223005 |
| Separate proposals at 44.1 Wh opening | 80.000000 |
| Separate proposals at 35 Wh opening | 70.000000 |

Upper values are rounded up. The original joint solver timed out in its
third round, after adding July 5. The successor preserves that failure
and adjudicates the first two joint proposals for their lower
certificates and feasible stock. It then uses separate per-run proposals
at two candidate capacities and common openings. Intraday voltage and
power below the sampling interval, standing losses, charging physics,
forecast error and operation across gaps remain outside this result.
[First attempt and solver records](../../../../successors/pv-slew-stock-reoptimization-v1/results/) ·
[Successor method](../../../../successors/pv-slew-stock-reoptimization-v1.1/README.md)

The independent audit rebuilt the literal profiles, verified both dual
certificates, and reconstructed exact charge, discharge and curtailment
through **1,571,220 stock steps** at the two endpoints of the common
opening interval. The study replayed byte for byte with Python 3.11.16.
The audit used Python 3.12.14. Both ran in a read-only Gitless stage and
rejected an altered input hash. The existing numerical solver generated
the first proposals. Replay and audit require only the standard library.
[Verification](pv-slew-stock-reoptimization-verification.json)

## Reproduce the verification

```sh
python3.12 -B scripts/verify_stock_reoptimization_export.py \
  --freeze-sha256 14150bd4fd61e511a021ef988156be907274e155a2bab53a233a40d68e0d01ce \
  --study-sha256 1ddadc9ce1da994de281fa193e5edd3ecee8778584e21f72b2ff0c0fb45528af \
  --proposal-sha256 fd5c943cf9d1ac903dc4c41256805f01d2d154a402e3030b268f47587943bc08 \
  --replay-python python3.11 --audit-python python3.12
```
