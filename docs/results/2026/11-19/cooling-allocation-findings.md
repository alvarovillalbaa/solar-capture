# EN-01: fixed convection budget, continuous allocation

The declared steady two-node model has its lowest active/front temperature
at one of the two allocation endpoints. The preferred endpoint changes across
the authored conditions:48cases favor all convection on the front and48favor
all on the rear. This is conditional mathematical optimization of proxy-node
equations, not a qualified cooling design or measured photovoltaic gain.

The [protocol](../../../../successors/cooling-allocation-v1/protocol.json),
[inputs](../../../../successors/cooling-allocation-v1/inputs.json) and
[derivation](../../../../successors/cooling-allocation-v1/reference.md) were
locally frozen before the first complete capture. The historical electrical
law was rechecked against [Sandia PVPMC](https://pvpmc.sandia.gov/modeling-guide/2-dc-module-iv/point-value-models/pvwatts/);
that reference supplies no calibration or allocation theorem for these nodes.
The primitive finite source coefficients are interpreted as exact rationals;
this is not a bitwise replay of earlier binary64 thermal histories.

There are96conditions:8irradiances,2cold-sky deficits,3internal conductances
and2combined pure-convection coefficients. Air and ground are298.15K;sky is
10or30K colder. Conductance is20/100/500W/m2/K and combined convection is
10/30W/m2/K. Source absorptance,efficiency,temperature coefficient,emissivities,
tilt30view factors and213.15..393.15K domain remain explicit source assumptions.
Each condition has480/96=5diagnostic splits:0,1/4,1/2,3/4,1front shares.

| Irradiance W/m2 | Front endpoint cases | Rear endpoint cases | Unresolved | Largest DC gain W/m2 |
|---|---|---|---|---|
| 0 | 0 | 12 | 0 | 0 |
| 25 | 0 | 12 | 0 | 0.00946037032 |
| 50 | 0 | 12 | 0 | 0.0305076169 |
| 100 | 6 | 6 | 0 | 0.0728380373 |
| 125 | 6 | 6 | 0 | 0.0825312581 |
| 200 | 12 | 0 | 0 | 0.120156069 |
| 500 | 12 | 0 | 0 | 0.954227514 |
| 1000 | 12 | 0 | 0 | 4.0962763 |

The table compares the optimal endpoint with the half/half convection split
in the same condition. Displayed powers are interval midpoints rounded to
9significant digits; the [complete case table](cooling-allocation-cases.csv)
retains exact rational lower/upper enclosures. The96cases are sensitivity
cards, not independent physical modules or a probability distribution.

All84illuminated cases have a strictly positive certified DC difference against
the balanced allocation. All12night cases have zero DC for every split: their
rear temperature preference is not an electrical gain. With a cold radiative
environment, convection can warm a subambient node. “More front cooling always
helps” therefore does not follow from this model.

The largest DC difference, selected as an explanatory example after capture,
occurs at1000W/m2,10Ksky deficit,K=20andH=30W/m2/K. All-front allocation
reduces the active/front equilibrium temperature relative to half/half by
5.120345369334..5.120345384236K and increases potential DC by approximately
4.0962763W/m2. Those displayed temperature bounds are rounded outward;
the exact endpoints are in the case table. No cooling parasitic is optimized,
and no net-AC,annual-energy or equal-fan-energy improvement is established.

## What is certified

For all96conditions, exact full-domain face signs and positive derivative
margins establish one equilibrium for every continuous allocationhf∈[0,H].
The [written argument](../../../../successors/cooling-allocation-v1/reference.md)
shows any interior stationary point of front temperature is a strict maximum,
so its continuous minimum is attained at an endpoint. The five solved splits
are controls; they do not supply the continuous argument by themselves.
The proof is authored mathematics with checked sufficient hypotheses, not a
formal proof-assistant result or a theorem about physical modules.

All480equilibria have exact rational boxes of width2^-27K, approximately
7.451e-9K. Each box passes inward face signs for both node equations.
An independent implementation imports no primary physics code, reconstructs
quartics with rational Horner evaluation and independently solves all480systems
with Decimal80. Every independent solution lies inside its certified box.
Every DC enclosure,endpoint ordering and balanced-allocation contrast is checked.
The [full equilibrium table](cooling-allocation-equilibria.csv) retains both nodes.

Both phases reproduce byte-for-byte in existing Python3.11and3.12runtimes,
four exact phase replays in total. There are26focused controls per runtime,
12specific complete-report corruption refusals,5newFND-01envelopes and15FND
tamper refusals. Native20-test suites pass in both runtimes;the original freeze,
source package and17existing envelopes/12linked result bundles retain integrity.
Old annual trajectories were not recomputed this turn.

One postcapture readback refused a stale checker-source hash after adding a
native-integrity mode. The [first refusal](cooling-allocation-readback-first-refusal.json),
[first control receipt](cooling-allocation-negative-reports.json) and
[successor binding correction](cooling-allocation-control-binding-correction.json)
remain separate. All12mutation outcomes are unchanged in the
[final control receipt](cooling-allocation-negative-reports-v1.0.1.json);
no scientific freeze or outcome was edited.

## Limits and next gap

The [verification receipt](cooling-allocation-verification.json) binds the
model,results,checks and preservation evidence. Earlier transient/radiative and
two-node first failures and later numerical corrections remain unchanged.
This version adds no measured weather,material parameters,cell/rear sensor
mapping,new independent holdout or empirical acceptance. Finite-coefficient
arithmetic enclosures do not bound physical parameter uncertainty.

The free allocation budget is an authored abstraction. Real front/rear
convection depends on geometry and flow;redistribution may change heat-transfer
coefficients,shading,mass and electrical parasitics. A useful next step requires
rights-cleared measurements or a separately justified coupled convection/cost
model before claiming realizable net electrical gain. The steady endpoint
argument does not optimize transient switching or annual operation.

Storage Guard reports15.0GiBfree against34.0GiBrequired at the start. No reserve
override,installation,build,database,source export or fresh-install proof was
attempted. Work uses existing stdlib runtimes and small in-place evidence.
No hardware,operating command,publication or recovered-laptop merge occurred.
The wider research goal remains active.
