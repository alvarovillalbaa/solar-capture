# Repairing dispatch gaps by combining archived paths

The [first grid-stock trial](../pv-slew-grid-stock-v1/README.md)
uses separate numerical proposals for runs that fail a stock cut.
This successor keeps all its attempted outcomes and tries to fill
remaining gaps using combinations of archived candidates for the
same run. It keeps the original targets and opening rule.

A convex combination of two feasible exports conserves the
linear export floor, ramp and instantaneous power bounds. The
three storage cuts are convex in export because the clipped
stock increment is concave in export. A combination can trade
opening-stock demand against closing headroom and drawdown.
We take rounded mixtures at prescribed rational weights and
check each accepted path in exact arithmetic. Only a complete
100-run dispatch establishes sufficient capacity.

The repair records the source path names, weights and trial
results. The replay and literal audit reconstruct the mixtures
from pinned archives. The prior necessary lower bound and all
retained failure evidence continue to apply. The model uses
archived full-preview generation and fixed conversion losses.
