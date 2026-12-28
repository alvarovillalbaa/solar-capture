# EN-01 active/front and rear thermal sensitivity

Date: 2026-11-18. Version: `en01/two-node-pv/1.0.2`.

The [successor](../../../../successors/two-node-pv-v1.0.2/README.md) separates
an active/front proxy node from a rear node under the same32exposed source
histories. Front capacity is an authored quarter of the original total;rear
capacity carries the remainder. Combined pure convection is split equally,
with original face emissivities and sky/ground view factors. Neither total
capacity nor external convection is increased. Internal conduction is signed
and cancels from the total heat balance.

This distinction is motivated by the
[Sandia cell-temperature guide](https://pvpmc.sandia.gov/modeling-guide/2-dc-module-iv/cell-temperature/sandia-cell-temperature-model/),
which distinguishes cell and module temperature. The new coupled ODE and its
conductances are authored assumptions;no Sandia calibration parameter or
measured layer/sensor record was imported. The active/front proxy is not an
identified physical cell/glass layer. The [derivation](../../../../successors/two-node-pv-v1.0.2/reference.md)
defines its equations and trust boundary.

## Conditional results

Three internal conductances give96logical variants and288runs over three
primary resolutions. The32isothermal source comparators are inherited at
their frozen1.25sresolution with explicit row hashes. Each case lasts one hour
at the same10m2aperture;these are correlated mechanism sensitivities,not96
independent modules or measured operating hours.

| Internal conductance W/(m2 K) | Largest rear-readout DC overstatement | Most negative net AC difference from isothermal Wh | Sampled active/front minus rear K |
| ---: | ---: | ---: | ---: |
| 20 | 5.4151% | -39.6152 | -4.1958 to14.1790 |
| 100 | 1.3755% | -9.8735 | -1.4129 to3.7684 |
| 500 | 0.2936% | -2.0761 | -0.3321 to0.8149 |

The DC percentage is `(readout using rear temperature - actual modeled DC) /
actual modeled DC`,integrated over the complete case. It is a readout-only
diagnostic on the same thermal trajectory;it never changes actual DC heat
extraction. All72illuminated variants produce lower net AC than the matched
isothermal source beyond the registered1Jdisplay guard. All24dark variants
have zero electrical difference. A display guard is not a physical uncertainty
interval or a rigorous numerical error certificate.

The front-to-rear gradient reverses sign during some cold/dark histories.
Extrema above are accepted-grid samples,not continuous bounds or qualified
maximum temperatures. Larger conductance approaches the source more closely
over this finite matrix;no universal ranking or manufacturable improvement is
proved. Different terminal thermal storage is retained in every contrast,so
equal incident energy is not mistaken for a matched terminal state.

Exact run fields and source bindings are in the
[288-run table](two-node-pv-runs.csv),[96-contrast table](two-node-pv-contrasts.csv)
and [summary](two-node-pv-numerical-summary.json). All9,888CSVcells were reopened
against the raw study;all288case/baseline binding pairs match the source.

## Numerical lineage

The first two-node version completed all288runs and closed all balances,but
seven temperature refinements and two independent comparisons missed their
gates. Its [first outcome](../../../../successors/two-node-pv-v1/results/study.json)
and [diagnosis](two-node-pv-v1-failure-diagnosis.json) stay unchanged.

Version1.0.1 divided primary/reference steps by four. All96independent cases
then passed,but two primary0.125srear-extrema checks still failed. Its
[first outcome](../../../../successors/two-node-pv-v1.0.1/results/study.json)
and [diagnosis](two-node-pv-v1.0.1-failure-diagnosis.json) also stay failed.

Version1.0.2 halves only the primary steps to0.0625/0.03125/0.015625s,retaining
the independently written0.015625sHeun reference. The physical rates,RK4/Heun
equations,energy channels,metrics,96variants,288slots and numerical supports
are unchanged. Explicit250000-step CPU caps cover the230400-step finest runs;
these replace earlier solver convenience budgets in this version only and do
not override Storage Guard. No source export or dependency installation follows.

The [corrected first capture](../../../../successors/two-node-pv-v1.0.2/results/study.json)
passes all288run-level balance checks and192refinement checks. Maximum
temperature refinement difference is2.612e-5K versus the unchanged1e-4K gate;
maximum gross-normalized energy difference is9.686e-9 versus1e-6.

The [independent audit](../../../../successors/two-node-pv-v1.0.2/results/independent.json)
passes all96logical cases and9,312scalar comparisons. Maximum temperature
difference is3.903e-7K and energy difference9.643e-9. Separate Decimal50
reconstruction checks4,032node/global/electrical balance predicates and2,016
storage predicates;maximum normalized balance residual is2.507e-12. The
external gross scale excludes recycled internal transfer. Numerical agreement
checks shared governing equations,not physical truth or a formal proof.

Twenty authored controls pass per3.11/3.12runtime for the final correction;
the first version has18per runtime. Native20unit checks pass on both runtimes,
and17existingFNDenvelopes/12linked result bundles validate read-only. Eight
[complete-payload refusals](two-node-pv-refusals.json) and a separate omitted-
internal-transfer ledger control pass. Six [newFNDenvelopes](two-node-pv-fnd.json)
retain both failed versions and the correction,with three tamper denials.
The initial duplicated-path setup refusal happened before any freeze/result
and is [recorded](two-node-pv-prefreeze-setup-failure.json).

Four corrected exact-byte phase replays pass across Python3.11/3.12. Four
negative phase replays of1.0.0 and two cross-runtime negative replays of1.0.1
preserve their expected failure status and bytes. Commands,statuses and raw
hashes belong to the final [verification receipt](two-node-pv-verification.json).
A reproduced negative result remains a numerical failure. Reused conditions are not new
confirmation. Earlier radiative-quadrature failures and the original sensitivity
study remain immutable.

Physical interlayer conductance,capacity partition,optical/coating feasibility,
sensor-to-cell mapping and independent weather/output observations remain
unidentified. There is no annual-yield or operating-authority claim. Current
copied source-export and fresh-install proof remain storage-gated. The overall
research goal remains active.
