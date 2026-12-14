# Directional ramp limits and the efficiency needed for full PV export

The [hardware ablation](../pv-slew-hardware-ablation-v1/README.md)
retains eleven positive run-efficiency losses on four TalTech runs
after removing the converter and stock bounds. This successor keeps
those bounds redundant and compares the upward and downward export
ramps separately. The export cap and clipped-energy target stay fixed.

Version 1.0.1 covers runs with zero excess above the clipped target.
The [first capture](../pv-slew-directional-efficiency-v1/results/failure.json)
stopped at the first such run before producing a numerical result.

Let `G_i` be measured generation in a bin and `e_i` its export.
The minimum discharge for an export profile is
`D = Σ max(e_i − G_i, 0)`. At the fixed total export target `T`,
maximum available charging input is `S + D`, where
`S = Σ G_i − T` is the input energy above the clipped target.
Any profile's cyclic dispatch thus needs round-trip efficiency at
least `D/(S + D)`. At equality, charging all remaining local surplus
and discharging every deficit closes the stock exactly. At higher
efficiency one may curtail some surplus. Opening stock equal to the
sum of generated energy and capacity twice that stock suffice for
these witnesses. If the profile needs zero discharge, direct export
can attain its target with the store idle.

With zero excess, direct export must reproduce every generation bin.
When a retained ramp fails by `v` at a bin boundary, the two bins'
export adjustments must differ by at least `v`. The two adjustments
each have magnitude at most the total discharge because the
adjustments sum to zero. Discharge is thus at least `v/2 > 0`,
so exact cyclic recovery needs 100% efficiency under that ramp.

The minimum possible discharge is a linear program with an export
cap, the registered ramp rows, and an exact total-export equality.
Floating proposals supply candidate exports and row multipliers.
Directed rounding and the appropriate minorant yield an admissible
profile. Mixing with constant cap export or zero recovers the exact
target. Nonnegative inequality weights and a signed equality
multiplier give an exact lower bound by minimizing the resulting
linear form on its box. Both discharge endpoints transfer through
the monotone efficiency formula. The audit reconstructs the ramp
minorants, duals, and full closing paths using rational arithmetic.

The 96 runs already attaining full export at 81% stay feasible
under each ramp relaxation and at higher efficiencies. Their exact
lower efficiency thresholds remain outside this capture. Run-level
thresholds, season-wide enclosures and the modeled hardware boundary
are kept explicit in the results.
