# Refitting the shared irradiance profile and linked thermal paths

Keep the [48 episodes and the earlier drift enclosures](../pv-cyprus-gamma-drift-v1/README.md).
This successor refines the required step allowance at 20 and 21 W/m².
Both DC channels still share one temperature coefficient at each reading.
The allowable change applies to every consecutive 15-minute step and
each episode can have its own initial coefficient.

For the lower bound, combine one June transfer from 17:00 to 16:30 and
one August transfer in the opposite direction. Each transfer ratio takes
its minimum over the two coefficients allowed by the proposed step
cap. Multiply the June inequality by the positive August ratio and add
the inequalities to eliminate the shared 16:30 correction. The remaining
necessary inequality is affine in the 17:00 correction. A violation
at both endpoints of its ±60 W/m² range excludes that step cap for every
shared profile. Exact rational bisection sharpens the pair exclusion.

At a fixed profile, maximize the reduction in drift relative to a known
feasible coefficient path. Substituting the fixed bounds on adjusted
irradiance gives linear constraints on the coefficients and the drift
step. The absolute coefficient bounds and both directions of every step
stay explicit. The largest attained minimum across the episodes gives
the necessary and sufficient drift at the fixed profile. With those
coefficient paths fixed, use the existing exact profile program to
minimize residual and obtain another feasible profile at the registered
target. Evaluate a bounded number of such updates. The final upper
endpoint is a full physical-variable witness on all 48 episodes.

The audit independently reconstructs both opposing ratios and all
upper-bound assignments. A remaining numerical gap is an enclosure
of the model minimum. The two-block search supplies feasible points.
The archive and fitted coefficients describe a retrospective sensitivity.
[Cyprus source](https://zenodo.org/records/15779578)

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_joint_profile.py seal
python3.12 -B run_joint_profile.py capture --freeze-sha256 FREEZE
python3.11 -B run_joint_profile.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3.12 -B audit_joint_profile.py --freeze-sha256 FREEZE --study-sha256 STUDY
```
