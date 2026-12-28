# Exact stock requirements for the frozen lossy TalTech dispatch

Keep the 100 verified above-cap export schedules at 81% round-trip
efficiency. These are the retained feasible schedules from the free
dispatch study and its predecessor. Use no export reoptimization.
AC charging and AC discharging each have stipulated efficiency 0.9.
Stock is expressed first as AC-deliverable energy. Cell-terminal
energy equals AC-deliverable energy divided by discharge efficiency.

With known generation and export, AC discharge is mandatory when
export exceeds generation. Surplus can charge up to the AC charger
limit, with curtailment allowed. The minimum AC charging rating for
a run is the first point where the efficiency-adjusted sum of
clipped surpluses covers the run's mandatory discharge. This is
necessary by terminal closure and is sufficient with enough stock.
Take the largest of the run minima for one charger and retain the
largest mandatory AC discharge power for one discharger.

For each fixed charge rating let the net increment be the maximum
deliverable charge or minus the mandatory AC discharge. Build its
prefix sum starting at zero. Let A be the largest prefix deficit,
B the largest suffix deficit and D the largest drop between two
prefix positions. A closed run needs opening stock at least A,
headroom at least B, capacity at least D and nonnegative total
increment. These conditions also suffice. The clipped maximal
charge path stays above zero and can return with at least the
opening stock. A backward reserve requirement removes unneeded
charge and gives exact closure. For all 100 runs with one opening
stock, the minimum capacity is the larger of max(D) and
max(A)+max(B). The latter uses separate maxima across runs.

Verify at the minimum charger, its midpoint to the inherited
rating, and the inherited rating. The audit reconstructs the
export schedules from the literal source projection and verifies
closure at every sample with a separate backward ledger. These
conditional sizes use complete within-run preview. Batteries,
recharge physics, run-to-run continuity across missing data and
live delivery remain outside the experiment.
