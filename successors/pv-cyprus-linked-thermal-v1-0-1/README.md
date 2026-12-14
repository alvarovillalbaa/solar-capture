# Corrected linked temperature coefficients for feasible Cyprus irradiance profiles

The [prior enclosure](../pv-cyprus-gamma-profile-v1/README.md) supplies a
strict excluded endpoint and a physically attainable upper endpoint for
each residual allowance. We keep those exclusions and try to attain a
smaller step cap by adjusting the 16:15 and 16:30 irradiance corrections.
Version 1.0.1 corrects the sign of the receiver extremum in the first
attempt. The frozen first outcome remains available. [Deviation](deviation.md)

All 48 measured episodes, the 15-minute step clock, and the physical
variable boxes are inherited. [Cyprus archive](https://zenodo.org/records/15779578)

Two transfers on June 5 originate at 17:00 and end at the first two
clocks. If their common source coefficient is \(x\), the strongest
possible receiver factor is attained at \(\min(\gamma_{\max},x+kd)\),
where \(k\) is the number of steps and \(d\) is the proposed cap. Both
receiver temperature intervals in these transfers are above 25 °C.
The indexed receivers can simultaneously attain these coefficients
along a path that moves by at most \(d\) each step.

The August 15 transfer in the opposite direction supplies an upper
limit on the 16:30 correction. We select a correction between that
limit and the standalone June minimum. At fixed 17:00 and 16:30
corrections, the June inequality reduces to a piecewise linear
restriction on the common source coefficient. Clipping each piece
gives a union of closed intervals. On these intervals, the correction
required at 16:15 is fractional linear with a positive denominator.
Its minimum occurs at an interval endpoint or a receiver clipping
breakpoint. The new 16:15 correction stays at least as large as the
inherited value. This calculation proposes a profile. Full chronological
coefficient paths and physical measurements are checked separately.

The search tries the desired resolution first, then bisects between
the inherited exclusion and the best attained cap within the registered
budget. A rejected profile only affects which rate is tried next. The
final lower endpoint always comes from the earlier global proof.
Results quantify retrospective compatibility with the model's parameter
boxes. Physical coefficient drift and instrument calibration remain open.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_linked.py seal
python3.12 -B run_linked.py capture --freeze-sha256 FREEZE
python3.11 -B run_linked.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3.12 -B audit_linked.py --freeze-sha256 FREEZE --study-sha256 STUDY
```
