# Can above-cap PV make up storage losses?

Retain the [100 TalTech runs and localized export path](../pv-slew-local-stock-v1/README.md),
the 2.1 kW export ceiling, the 420 W/min symmetric ramp, and the 1,015 W
converter. Use the earlier sufficient 113.79 Wh of deliverable stock and
57.207 Wh initial stock, rounded up from the local-stock certificate.
Every run has exact terminal closure at that initial stock. The 81%
round-trip case reuses the [EN-03 accounting convention and parameter](../../../energy-orchestration/successors/pv-cyclic-resolution-v1/protocol.json).
The 90% and 95% cases are sensitivity assumptions. The unity case checks
the inherited result. [TalTech inverter data](https://data.taltech.ee/records/6hayh-x0h25)

Each run targets the full energy of the observed PV capped at 2.1 kW.
In one arm the buffer receives only that capped generation. In the other,
it may also charge from any recorded inverter AC above the export cap.
Both arms may curtail. Export includes neither purchases nor transfers
between runs, and each run is evaluated against its own cap-only target.

## Feasible export

Interpolate between the unbuffered ramp envelope and the inherited local
path at one coefficient per run. Both endpoints preserve the slew and
export limits. At export e and available PV g, maximum charge is
min(P, max(0, g−e)), and necessary discharge is max(0, e−g), where P
is converter power. The maximal stock increment is charging power times
round-trip efficiency minus discharge. Stock is measured in deliverable
AC Wh. Each increment is a concave function of the interpolation
coefficient. Feasibility holds over an initial interval of coefficients.
One proof writes the stock constraints as bounds on sums of increments
over prefixes, suffixes, interior intervals and the complete run.

Propagating the maximum reachable stock forward, with overflow curtailed,
detects a dry bin or a terminal shortfall. When neither occurs, an
independent backward recurrence provides the minimum stock needed for
each remaining suffix with the registered terminal reserve. Its forward
realization charges only enough to meet the next requirement. All
arithmetic is exact and the first infeasible grid point bounds the best
coefficient on this export family. The grid has 65,536 increments.

## Necessary loss for any admissible export

Let a be the available power clipped at the export ceiling, and let
delta be the energy missing from the cap-only export target. Let D be
total mandatory discharge and H the sum of min(P, g−a). At most
D + delta + H can be charged. For efficiency eta, closure therefore
requires (1−eta)D ≤ eta(delta + H).

The ramp-compatible upper export envelope U also incorporates the
maximal converter discharge. The sum L of max(0,a−U) gives
D ≥ L−delta. For any two adjacent windows of k bins, the
absolute difference of their recorded capped totals minus the
allowed ramp difference d k² gives a lower bound on the absolute
export discrepancy summed over those bins. Sum disjoint window
certificates plus uncovered pointwise deficits to obtain B.
Then D ≥ (B−delta)/2. A prefix dynamic program picks a
maximum-weight set of disjoint windows. The resulting universal
lower bound on delta is the maximum of zero and

    (1−eta)L − eta H
    ((1−eta)B − 2 eta H)/(1+eta).

Positive lower bounds exclude full recovery even with an arbitrary
dispatch. A full witnessed schedule certifies it. Other run-level
decisions remain open. The interval between the necessary loss and
the feasible witness also bounds the best achievable seasonal total
under the same per-run targets and endpoint conditions.

This is a retrospective comparison of measured inverter-side means
and authored efficiencies. It leaves converter losses over real power
and temperature curves, prospective controls, sub-bin dynamics,
household demand, and measured meter export open.
