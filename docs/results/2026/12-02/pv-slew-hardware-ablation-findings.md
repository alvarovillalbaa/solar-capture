# Converter and storage limits contribute little to the remaining PV loss

At 81% round-trip efficiency, removing both hardware limits improves
export by **0.102232–0.102395 Wh** across the 100 admitted TalTech
summer runs. At least **99.28%** of the original 14.284 Wh loss
persists. Removing only the finite stock limit improves export by
less than **0.0001 Wh** at each of the three efficiencies.
[TalTech measured inverter data](https://data.taltech.ee/records/6hayh-x0h25)

| Round-trip efficiency | Original loss (Wh) | Converter limit removed (Wh) | Stock limits removed (Wh) | Both removed (Wh) |
|---:|---:|---:|---:|---:|
| 81% | 14.283985–14.284077 | 14.181681–14.181766 | 14.283986–14.284062 | 14.181681–14.181753 |
| 90% | 3.797587–3.797668 | 3.753183–3.753262 | 3.797587–3.797656 | 3.753183–3.753253 |
| 95% | 1.406648–1.406715 | 1.406648–1.406715 | 1.406649–1.406691 | 1.406648–1.406691 |

Intervals are rounded outward. All four positive-loss runs at 81%
and 90%, and all three at 95%, retain strictly positive loss even
without either hardware limit. All other runs retain their exact
full-export witnesses. The new converter headroom improves the
June 22 run by about 0.1023 Wh at 81% and 0.0444 Wh at 90%.
[Exact run-level and seasonal results](../../../../successors/pv-slew-hardware-ablation-v1/results/study.json)

The export target remains the sum of ten-second generation means
clipped at 2.1 kW. The dispatcher can use the measured input above
that cap for charging. Both the symmetric 420 W/min ramp limit and
the efficiency constrain export even when the converter and stock
bounds are redundant. Without a ramp limit the capped input could
be exported directly. With ideal lossless conversion, the original
converter and stock already admit the full target.
[Lossless hardware control](../11-28/pv-slew-converter-findings.md) ·
[Inherited above-cap comparison](../11-28/pv-slew-free-dispatch-findings.md)

The independent audit checked all 33 revised cases, 66 box
certificates, 44 cyclic certificates and 22 new closing witnesses
over 127,980 export bins. The other eleven comparisons use the
inherited attaining schedules inside the enlarged feasible set.
All nine seasonal intervals met the 0.01 Wh width target.
The first capture used the existing SciPy solver and replayed byte
for byte in an isolated standard-library export.
[Verification](pv-slew-hardware-ablation-verification.json) ·
[Method](../../../../successors/pv-slew-hardware-ablation-v1/README.md)

These are retrospective optima of a cyclic dispatch model for this
site. Measured battery behavior, meter export, sub-bin dynamics and
dispatch across data gaps remain open.

```sh
python3.12 -B scripts/verify_hardware_ablation_export.py \
  --replay-python python3.11 \
  --freeze-sha256 c828d4c61a3b711503727e8638672916d36ff6a9ccf3168bda2bd462a919e0b2 \
  --study-sha256 e40eac4af257d68d5c19ad39d53ff4fa2f84e1ee9336629ce00018ac19971b70 \
  --proposal-sha256 7967a3cfdc1c139bbee794f5cf30df15e073e86ba2ecc652872ed1c91ef1a3b8
```
