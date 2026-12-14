# How access to surplus PV changes minimum export loss

At 81% round-trip efficiency, the minimum export loss across 100
TalTech summer runs lies between **2,980.944210 and 2,980.947047 Wh**
when the buffer can charge with already-capped PV only. Allowing it
to charge with the above-cap generation recovers an additional
**2,966.660133 to 2,966.663061 Wh** across the same runs.
[TalTech inverter measurements](https://data.taltech.ee/records/6hayh-x0h25) ·
[Above-cap dispatch study](pv-slew-free-dispatch-findings.md)

| Round-trip efficiency | Capped-input loss (Wh) | Loss with access to surplus (Wh) | Additional energy exported with access to surplus (Wh) |
| ---: | ---: | ---: | ---: |
| 81% | 2,980.944210–2,980.947047 | 14.283985–14.284077 | 2,966.660133–2,966.663061 |
| 90% | 1,491.542293–1,491.544852 | 3.797587–3.797668 | 1,487.744625–1,487.747264 |
| 95% | 725.914937–725.917739 | 1.406648–1.406715 | 724.508223–724.511090 |

Interval endpoints are rounded outward. All three exact capped-input
intervals are below 0.003 Wh wide. The four exact-full schedules at
each efficiency carry forward, and the other 96 runs require some
loss even with optimal dispatch. With access to surplus, 96, 96 and
97 runs respectively meet the full energy target. Both arms retain
the inherited lossless control of 100 full runs.
[Exact per-run bounds and paired comparison](../../../../successors/pv-slew-capped-dispatch-v1/results/study.json)

The study uses the archived ten-second inverter means, a 2.1 kW
export cap, a symmetric 420 W/min ramp, a 1,015 W converter and
113.79 Wh of deliverable stock. Each admitted run starts and ends at
57.207 Wh. The capped arm clips the input before the dispatch model.
Both arms target the same energy, the sum of the capped inverter
means. A rational certificate bounds the maximum export of any
modeled schedule, and independent backward stock reconstruction
verifies a feasible closing schedule in each of the 288 revised cases.
[Frozen method](../../../../successors/pv-slew-capped-dispatch-v1/README.md) ·
[Independent certificate audit](../../../../successors/pv-slew-capped-dispatch-v1/results/audit.json)

At 81%, the witnessed capped-input loss consists of 2,971.629 Wh
of modeled conversion loss and 9.318 Wh of spill. Conversion accounts
for at least **96.68%** of the loss of every capped-input seasonal
optimum at each tested efficiency. To obtain that lower bound, use the inherited
pointwise and ramp-window cuts on the positive and absolute deviations
between generation and export. If those cuts are $P$ and $V$, and $W$
is the loss of a feasible closing schedule, any optimum must discharge
at least $\max(0, P-W, (V-W)/2)$. The exact closing stock then gives
conversion loss by multiplying that discharge by $1/\eta-1$. The
calculation applies this bound per run and then sums it.
The independent ledger checks 300 closing schedules, including the
twelve exact-full cases carried forward.
[Conversion and spill ledger](../../../../successors/pv-slew-capped-dispatch-v1/results/energy-ledger.json)

The comparison concerns retrospective dispatch on the admitted runs
for one measured site. Measured storage efficiency and temperatures,
meter export, dispatch across data gaps and prospective control
remain open.

## Reproduce from the owner repository

```sh
python3.12 -B scripts/verify_capped_dispatch_export.py \
  --replay-python "$(command -v python3.11)" \
  --freeze-sha256 fcc680a2a7b8d11078bcca46658d46057db5642b67c5019d887f75ed11afc615 \
  --study-sha256 d84417e28bab1a43521715f346c1a895ceec9d55c31c3346753e42581a0b391d \
  --proposal-sha256 a27918244fd3b75a5d06dd8fa929625f7bceb8f81bc371001d005d44a73d9050
```

[Verification receipt](pv-slew-capped-dispatch-verification.json)
