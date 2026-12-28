# Storage losses and above-cap generation on the TalTech solar runs

At 81% round-trip efficiency, routing recorded PV above the 2.1 kW
export cap to storage lets **92 of 100 runs** recover all their
cap-only export energy. Four are excluded by universal bounds and
four remain open. With PV clipped before the buffer, four recover
all their energy and the other 96 are excluded.
[TalTech inverter measurements](https://data.taltech.ee/records/6hayh-x0h25) ·
[EN-03 efficiency reference](../../../../../energy-orchestration/successors/pv-cyclic-resolution-v1/protocol.json)

The comparison keeps the 420 W/min ramp, 1,015 W converter,
113.79 Wh of deliverable capacity and 57.207 Wh of opening stock.
Every accepted schedule returns to that reserve. At 81% efficiency,
the smallest possible seasonal export loss is bounded by **13.877
and 109.857 Wh** with access to above-cap PV. The same loss with
capped-only PV is bounded by **2,892.446 and 6,900.713 Wh**.
Each upper bound comes from explicit feasible schedules. Every
lower bound applies to any admissible export schedule. Bounds
in the table are rounded outward.

| Round-trip efficiency | PV input | Full recovery witnessed | Full recovery excluded | Open | Seasonal export loss bound (Wh) |
|---:|---|---:|---:|---:|---:|
| 81% | With above-cap PV | 92 | 4 | 4 | 13.877–109.857 |
| 81% | Capped only | 4 | 96 | 0 | 2,892.446–6,900.713 |
| 90% | With above-cap PV | 95 | 4 | 1 | 3.543–47.906 |
| 90% | Capped only | 4 | 96 | 0 | 1,450.229–3,549.792 |
| 95% | With above-cap PV | 95 | 3 | 2 | 1.402–22.639 |
| 95% | Capped only | 4 | 96 | 0 | 706.609–1,766.532 |
| 100% | Either arm | 100 | 0 | 0 | 0 |

On June 22, at most 6.847 Wh of converter-limited charge headroom
comes from PV above the cap. Even there, at 81% efficiency the
universal necessary loss is 8.137 Wh of export. On three of the
four excluded runs, the recorded generation supplies no above-cap
headroom. Allowing above-cap input recovers at least 53.060 kWh
of the unbuffered 53.171 kWh seasonal ramp loss at 81% efficiency.
[Per-run cuts and candidate coefficients](../../../../successors/pv-slew-losses-v1/results/study.json)

An independent backward recurrence reconstructed exact terminal
closure for 800 schedules across 6,284,880 bins. The numerical
bracket across the entire season is under 0.812 Wh within the
tested interpolation family. The universal bounds allow other
families and leave the open decisions above unresolved.
[Dispatch audit](../../../../successors/pv-slew-losses-v1/results/audit.json) ·
[Methods](../../../../successors/pv-slew-losses-v1/README.md)

The first summary counted only runs that kept the entire local
export profile. It missed full-energy schedules on runs where
both endpoint profiles export the same energy. Version 1.0.1
derives recovery from exported energy and independently checks
all 800 classifications. The first capture, export totals and
dispatch certificates are preserved.
[Deviation](../../../../successors/pv-slew-losses-v1-0-1/README.md) ·
[Corrected counts](../../../../successors/pv-slew-losses-v1-0-1/results/study.json) ·
[Verification](pv-slew-losses-verification.json)

These results apply to a closed, retrospective run-level energy
ledger on recorded inverter means. Field efficiency, battery
loss changes with temperature and power, between-bin behavior
and household and meter power remain open.

## Replay from the owner repository

```sh
python3.11 -B successors/pv-slew-losses-v1/run_losses.py replay \
  --freeze-sha256 0729b41504ac172e2f8ae5625bd6df7c6d5d480b42a84ff3353268c146a65b23 \
  --study-sha256 ac2145e8cdadd248f6a50aabe53b234de06b3ff827c670f22c7cdabe83842aa0
python3.11 -B successors/pv-slew-losses-v1-0-1/recount.py replay \
  --freeze-sha256 918d09a4f044bc288c02f8aa621ea9e78e441bb012f4246aeaa24444da3896f5 \
  --study-sha256 d9c96c5826074273c58d847a763073af6c753a794f3598d673468d9f33ee0a22
```
