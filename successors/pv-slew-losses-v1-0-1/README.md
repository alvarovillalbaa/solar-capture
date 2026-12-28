# Corrected full-energy counts for lossy PV export

The [first capture](../pv-slew-losses-v1/results/study.json) recorded
the feasible coefficient and exact exported energy for each run.
Its summary counted full recovery only at the last coefficient.
This left some runs open even though the unbuffered path already
exported all the cap-only energy. Scaling down the local profile
does not change total export on these runs.

This version uses the audited energy loss, with zero loss as
the full-recovery criterion. Its check independently reconstructs
the export energy from the admitted total, unbuffered loss and
coefficient. It retains the original nonzero-loss bounds and
positive universal exclusions. This is a correction on the same
data and dispatch proofs. The original outputs remain available.
