# Finite-preview PV export under directional slew

With a 2.1 kW export cap and a 420 W/min symmetric slew limit, **290 seconds
of exact preview** recover the perfect-preview export on every one of
100 TalTech runs. At 280 seconds the aggregate still falls short by
**26.355 kWh**, and 93 runs require the full 290 seconds. This is the
tight universal horizon under the study's information and ramp rules.

The archive contributes 785,610 ten-second inverter AC means across 92
dates. The study retains the predecessor's availability, gaps and date
boundaries. It starts each run with a free export level and gives the
controller the current mean, exact means for the next `H` intervals,
and the run length. An unseen interval can have any capped availability
down to zero. There is no storage or local load.
[Pinned support and perfect-preview control](../11-28/pv-export-slew-verification.json)

## Energy versus preview

The percentages use the perfect-preview export for the same ramp
direction. Upward-only export stays at **1,635.265 kWh** throughout.
With the cap alone, the archive supports **1,667.058 kWh**. Even with
perfect preview, the symmetric ramp leaves **53.171 kWh** of curtailment
relative to the cap alone.

| Exact future means | Lead time | Symmetric export, kWh | Symmetric reference retained | Downward-only export, kWh | Downward-only reference retained |
|---:|---:|---:|---:|---:|---:|
| 0 | 0 s | 99.399 | 6.16% | 99.425 | 6.08% |
| 6 | 60 s | 586.441 | 36.34% | 586.852 | 35.90% |
| 12 | 120 s | 960.716 | 59.53% | 962.356 | 58.87% |
| 18 | 180 s | 1,249.494 | 77.42% | 1,254.917 | 76.76% |
| 24 | 240 s | 1,470.036 | 91.09% | 1,482.781 | 90.70% |
| 27 | 270 s | 1,560.044 | 96.66% | 1,577.537 | 96.49% |
| 28 | 280 s | 1,587.533 | 98.37% | 1,606.737 | 98.28% |
| 29 | 290 s | 1,613.888 | 100.00% | 1,634.849 | 100.00% |

Both ramp cases first reach 90%, 95% and 99% at 240, 270 and 290 seconds,
respectively. The downward-only arm requires all 29 future samples on
94 runs. Alongside the aggregate, the study retains every run at each
integer horizon, with exact energies and ordered path hashes.
[Study result](../../../../successors/pv-slew-finite-preview-v1.0.2/results/study.json)

## Why 290 seconds

With a 70 W step, the worst case can require a descent from the current
export to zero at the first unseen interval. Twenty-eight future means
leave 29 steps to that interval, imposing a 2,030 W ceiling wherever
there is an unseen interval. Twenty-nine future means leave 30 steps,
enough to descend from the full 2,100 W cap. A long constant-availability
run at the cap proves tightness. The upward-only control can decide
from current availability and past export.
[Protocol and derivation](../../../../successors/pv-slew-finite-preview-v1.0.2/README.md)

The source result records what the same site and summer could export
under perfectly known interval means and declared run ends. Live
forecasts, the availability of the current interval mean at decision
time, and physical ramp compliance still need validation. The next
information experiment is to quantify export with a causal lower bound
on the current mean and imperfect preview on held-out dates.

Version 1.0.0 replayed byte for byte, and its independent audit stopped
before evaluating the paths because of an incorrect evaluator import.
Version 1.0.1 corrected the binding and hit a JSON key-type mismatch
while comparing captures. Version 1.0.2 compares the normalized JSON
objects and requires identical scientific results, including all path
hashes, from the first and final captures.
[First audit failure](../../../../successors/pv-slew-finite-preview-v1/results/failure.json) ·
[Capture comparison failure](../../../../successors/pv-slew-finite-preview-v1.0.1/results/failure.json)

[Verification receipt](pv-slew-finite-preview-verification.json)
