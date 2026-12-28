# Full-profile scheduling resolves all open above-cap export cases

At 81% round-trip efficiency, allowing export to vary freely across
the ten-second bins certifies full recovery in **96 of 100** TalTech
runs. Four runs require some export loss even with the best admissible
schedule. All findings keep the 2.1 kW export cap, 420 W/min ramp,
1,015 W converter, 113.79 Wh deliverable capacity and 57.207 Wh
opening and closing stock.
[TalTech inverter means](https://data.taltech.ee/records/6hayh-x0h25) ·
[Inherited loss study](pv-slew-losses-findings.md)

| Round-trip efficiency | New full schedules | Total full recoveries | Excluded | Minimum seasonal loss enclosed in (Wh) |
|---:|---:|---:|---:|---:|
| 81% | 4 | 96 | 4 | 14.283985–14.284077 |
| 90% | 1 | 96 | 4 | 3.797587–3.797668 |
| 95% | 2 | 97 | 3 | 1.406648–1.406715 |

The table rounds the bounds outward. The exact interval width is
less than 0.1 mWh at each efficiency. These are numerical bounds
for the fixed input and model.

At 81%, the four newly recovered runs begin on August 2, 3, 28 and
31. Each reaches the exact cap-only energy target and closes the
storage ledger. June 22, July 2, July 8 and August 30 remain below
target at that efficiency. June 22 is feasible at 95%. The other
three have no above-cap headroom on their admitted runs.
[Per-run exact bounds and classifications](../../../../successors/pv-slew-free-dispatch-v1/results/study.json)

The previous 81% seasonal interval was 13.877–109.857 Wh because
the constructive test varied one coefficient between two fixed
export profiles. The new linear model optimizes each bin within the
same physical constraints. Rounding the proposed trajectories down
supplies exact dispatch witnesses, while nonnegative constraint
weights and a bounded residual supply universal export upper bounds.
The independent audit verified all 18 new schedules and dual
certificates, including 120,960 ten-second sample positions.
[Method](../../../../successors/pv-slew-free-dispatch-v1/README.md) ·
[Audit](../../../../successors/pv-slew-free-dispatch-v1/results/audit.json) ·
[Verification](pv-slew-free-dispatch-verification.json)

The study uses measured inverter means and fixed, assumed storage
efficiencies. Measured meter export, operation across gaps, battery
temperature and prospective control remain open.

## Replay from the owner repository

```sh
python3.11 -B successors/pv-slew-free-dispatch-v1/run_dispatch.py replay \
  --freeze-sha256 01c89643ebe13359fd6594203fb69a4b4a5c176e6f35bc046376770c3913b120 \
  --study-sha256 c6c9e1e6d9f1155c071f331be8e8150866eb6987c370af370cc93d82dbfd77a1 \
  --proposal-sha256 8c5d1abd5a8849fc150e28e37478e69ae7c2e77c7b0f7ecc19305fbafc13f038
python3.12 -B successors/pv-slew-free-dispatch-v1/audit_dispatch.py \
  --freeze-sha256 01c89643ebe13359fd6594203fb69a4b4a5c176e6f35bc046376770c3913b120 \
  --study-sha256 c6c9e1e6d9f1155c071f331be8e8150866eb6987c370af370cc93d82dbfd77a1 \
  --proposal-sha256 8c5d1abd5a8849fc150e28e37478e69ae7c2e77c7b0f7ecc19305fbafc13f038
```
