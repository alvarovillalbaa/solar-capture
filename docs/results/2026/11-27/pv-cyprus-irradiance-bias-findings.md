# Irradiance adjustments required by linked Cyprus 17:00 episodes

Keeping the printed time labels, all 18 August episodes require more
than the registered ±20 W/m² irradiance allowance. Even when each
sample can choose its own temperature coefficient between −0.006
and −0.002 per K, the exact minimum free irradiance halfwidth ranges
from about **24.17 to 58.56 W/m²**, with median **38.66 W/m²**.
The largest required halfwidth is on August 15. A single halfwidth
of about 58.56 W/m² suffices for all 18, with a separate adjustment
at each label. With the fixed coefficient the corresponding maximum
is **64.77 W/m²**.
[Study and exact derivation](../../../../successors/pv-cyprus-irradiance-bias-v1/README.md) ·
[Published Cyprus archive](https://zenodo.org/records/15779578)

All **30 June controls** admit continuous scales with zero irradiance
adjustment under the same voltage-power and thermal boxes. Their
chronology and support checks use the same six clock labels.
The August episodes were previously selected for anomalous scale
increases. The comparison describes those episodes and June controls
from one installation.

## Common corrections at the published clock

The table gives the best single adjustment chosen on the 18 discoveries,
with the original ±20 W/m² residual freedom. The last column shows its
unchanged coverage on June controls. An additive correction changes
the indicated labels by a fixed amount. A relative correction varies
in watts with the observed irradiance.

| Thermal coefficient | Correction | Selected approximate value | August covered | June covered |
| --- | --- | ---: | ---: | ---: |
| Fixed | Additive, 17:00 only | +61.60 W/m² | 11/18 | 12/30 |
| Fixed | Relative, 17:00 only | +58.61% | 11/18 | 1/30 |
| Fixed | Additive or relative, from 17:00 onward | 0 | 0/18 | 30/30 |
| Per-sample range | Additive, 17:00 only | +50.74 W/m² | 12/18 | 29/30 |
| Per-sample range | Relative, 17:00 only | +48.27% | 12/18 | 3/30 |
| Per-sample range | Additive, from 17:00 onward | 0 | 0/18 | 30/30 |
| Per-sample range | Relative, from 17:00 onward | +6.77% | 1/18 | 30/30 |

The strongest 17:00-only result still leaves six August episodes
incompatible even if each receives its own pulse. In those episodes
an inequality between unaffected labels already fails. Five of the
six have a bound conflict between 17:15 and 17:30. A persistent
additive step is incompatible on every August episode even with
its own magnitude. The relative step fits just one episode under
the wider thermal relaxation.

The model retains one irradiance-temperature denominator for both
electrical channels at a label and one assignment across neighboring
links. Independent exact arithmetic reconstructed 480 episode-model
intervals and checked 1,848 sample assignments. The results quantify
what this correction family would require. They leave actual
irradiance error, time-window semantics, shading and electrical
operating changes unresolved.
[Prior timing analysis](../11-26/pv-cyprus-channel-delay-findings.md) ·
[Verification](pv-cyprus-irradiance-bias-verification.json)
