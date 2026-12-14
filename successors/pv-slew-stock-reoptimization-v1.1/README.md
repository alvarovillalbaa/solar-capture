# Separate feasibility proposals after the joint solver timeout

The [first version](../pv-slew-stock-reoptimization-v1/README.md)
returned two usable proposal pairs. Its third numerical attempt
timed out at the registered 45-second bound. The three archived
rounds retain their original solver status and proposed paths.

The successor adjudicates the first two lower certificates and
starts from the better whole-cohort witness. Then it tries 80 Wh
with 44.1 Wh of opening stock and 70 Wh with 35 Wh of opening
stock, in that order. Each trial admits only boundary-compatible
witnesses and sends only the runs that currently fail one of its
stock cuts to the separate feasibility solver. The accepted paths
may improve the commonly sufficient capacity even if the trial
itself stays infeasible. Each attempt is retained. The energy floor,
ratings, physical stock model and source trajectories are unchanged.

Replay requires only the standard library. The audit evaluates the
necessary bound by the literal dual calculation, rebuilds every run
from the archived sample source, and closes the physical stock ledger
at both ends of the common opening interval.
