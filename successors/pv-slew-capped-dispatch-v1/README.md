# Optimal dispatch when charging uses already-capped PV

Keep the [above-cap dispatch study](../pv-slew-free-dispatch-v1/README.md)
power, ramp, finite stock, fixed reserve and native ten-second summer
runs. Clip measured inverter generation to 2,100 W **before** giving
it to the optimizer. The energy target remains the sum of this clipped
generation. At each of the three registered efficiencies, reoptimize
the 96 capped-input runs with positive previous witnessed loss.
The four exact-full witnesses at each efficiency carry forward.

One existing linear program proposes a schedule and dual weights for
each case. Evaluate proposals using exact rational bound arithmetic
and independently reconstruct a closing ledger from the certified
lower-export witness. Retain failed proposals and inherited bounds.
Report the seasonal loss interval at each efficiency, with a 0.01 Wh
width target, and subtract the paired above-cap optimum intervals.
The 100% efficiency control follows the exact inherited result.
The study uses retrospective bin averages, with no sub-bin, physical
battery, meter or prospective dispatch measurements.
[TalTech measurements](https://data.taltech.ee/records/6hayh-x0h25)

Run `python3.12 -B run_capped.py seal`, then `capture_capped.py` with
the pinned freeze and a compatible existing SciPy interpreter.
Run `run_capped.py replay` and `run_capped.py audit` with the freeze,
study and proposal pins. Each verification uses the standard library.
