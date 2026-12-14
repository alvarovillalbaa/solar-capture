# EN-01 finite thermal chronology

Finite thermal capacity reduces the earlier same-mean cooling-sign contrast,
while preserving counterexamples at every registered capacity. These are
conditional model sensitivities, not physical validation. The independent audit
and four exact phase replays pass on Python3.11/3.12. The
[owner receipt](thermal-chronology-verification.json) owns verification status;
the [workspace receipt](../../../../../docs/results/2026/11-20/thermal-chronology-verification.json)
records portfolio preservation. The portfolio goal remains active.

## Scope and interpretation

The [frozen protocol](../../../../successors/thermal-chronology-v1/protocol.json)
retains the same78,840accepted hourly resource windows,three sites and nine
site-years. Three authored capacities(400,4,000,40,000 J/(m² K)),two fixed
optical endpoints and constant/high-first/high-last profiles give108complete
three-year arm histories. Every history carries cold/nominal/hot initial roles
continuously through all hours and years. The108histories comprise2,838,240arm
hours and3,790,008analytic holds;the324annual arm rows give162paired annual
comparisons and54pulse-order pairs.

Both arms receive the identical scalar effective-irradiance sequence and exact
hourly dose within each paired comparison. Ambient and wind stay fixed within
the source hour. Pulse construction is inherited from the earlier relaxed
moment class;these are not actual subhourly weather reconstructions. The
4,000capacity is the earlier hypothetical thermal card;the other two are
authored multipliers,not identified materials or probabilistic uncertainty.

The one-node RC balance has an analytic solution on each constant hold.
Gross AC clipping has at most one crossing per hold and is integrated by its
analytic crossing time. Potential DC extraction during clipping is inherited.
The fan and added heat-transfer coefficient are both active only at positive
irradiance. Instant switching,zero startup/dwell cost and this illumination gate
remain authored assumptions. Radiation is not added to the inherited effective h.
The [derivation](../../../../successors/thermal-chronology-v1/reference.md)
states all energy boundaries and omissions.

The ordered initial states bound all admitted initial temperatures within this
linear scalar model. Annual gain ranges allow separate initial states in the
two arms and add a descriptive0.02Whgain guard(0.01Whper arm). Those display
guards are not rigorous transcendental error bounds,confidence intervals or
physical uncertainty. Neither these three profiles nor the two optical endpoints
enclose arbitrary forcing or the continuous optical interval.

## Numerical results

Counts below are out of18annual comparisons at each capacity and profile.

| Capacity J/(m² K) | Constant negative | High-first positive | High-last positive |
|---:|---:|---:|---:|
|400|18|18|18|
|4,000|18|12|12|
|40,000|18|3|3|

The remaining pulse comparisons are negative. These signs retain the entire
admitted initial-temperature range and the descriptive guard. The largest
annual arm energy spread over the registered initial states is below0.000001Wh
on these particular histories;it is not a general initial-state sensitivity bound.
The order changes nominal paired gain by up to429.691481Wh/year,even though
the annual sign classifications agree between orders in all54comparisons.
Finite storage therefore matters to this comparison;the earlier instantaneous
counterexamples remain valid in their own model. No physical cooling benefit,
calibrated module response or realizable fan strategy follows from either stage.

Madrid2021,optical endpoint1,nominal cooled-minus-baseline net energy(kWh).
Six-decimal values are rounded down;the complete table carries the initial-state
range with descriptive guards. These digits do not express empirical precision.

|Capacity J/(m² K)|Constant|High-first|High-last|
|---:|---:|---:|---:|
|400|-16.489179|53.688346|53.582144|
|4,000|-16.874849|44.526881|44.296181|
|40,000|-20.933528|7.626550|8.006022|

The complete [arm energies](thermal-chronology-energy.csv),
[paired gains](thermal-chronology-gain.csv) and
[pulse-order comparisons](thermal-chronology-order.csv) retain540rows.
The [analysis](thermal-chronology-analysis.json) binds both full result bodies.

## Verification boundary

The pre-freeze30controls pass both existing Python3.11and3.12runtimes. An initial
control incorrectly required strict exported-power ordering while both cases
were inverter-capped. Its [refusal](thermal-chronology-pre-freeze-control-refusal.json)
is preserved;the strict-order control was moved below clipping before freeze.
No model equation or frozen scientific result was changed by that correction.

The original toolkit's20unit checks per runtime,254scheduled rows,18independently
integrated annual traces,17FNDenvelopes,CLI,tables and figures pass again.
The new Decimal implementation reads numeric lexemes separately and reconstructs
the complete chronological histories with separately written state/clipping
equations. Its first audit compares95,040values in4,320monthly,annual and total
groups across all three initial roles. Maximum absolute disagreement is
0.000028255724Jand2.7138e-14K,against preregistered1J/1e-8Kgates.
All551,880numeric source fields and394,200time/weather equalities are rejoined;
473,040exact mean/profile identities pass. The independently reconstructed
ledgers are retained in the [audit](../../../../successors/thermal-chronology-v1/results/audit.json).
Twelve complete-report corruptions are refused against those reconstructed
histories,including year resets,erased fan/storage energy and physical promotion.
Four derived FNDartifacts and12structured tamper refusals pass. These checks
authenticate stated identities and calculations,not physical accuracy.
Both phases reproduce byte for byte on Python3.11and3.12,four exact phase
replays in total. Both runtimes also reproduce every derived CSV/analysis byte.
The verification receipts record old scientific-file preservation,all24Git
diff checks and18root unit controls. Source/replay identity is separate from
physical validity or installation proof.

Reproduce from `solar-capture/successors/thermal-chronology-v1` using an existing
Python3.11or3.12runtime. The audit reexecutes the complete Decimal histories;
its first observed duration was743s. No installation is required.

```sh
CHRON_FREEZE=02bec9858bd91b1325825ac921d4fb8c87e67643cd378120d775c9898f060701
CHRON_STUDY=67dca189b59a5b1667d8f1bd9590ee1287e73a2a3564d2c05bab8a3f89ea6ac3
CHRON_AUDIT=3398d4c023742009c78e86b69fb857d1ecf6fe188c9891097d0c3fd41ff5b90e
python3.12 -B study.py replay --freeze-sha256 "$CHRON_FREEZE" --study-sha256 "$CHRON_STUDY"
python3.12 -B audit.py replay --freeze-sha256 "$CHRON_FREEZE" --study-sha256 "$CHRON_STUDY" --audit-sha256 "$CHRON_AUDIT"
```

All prior scientific code,source bodies,first outcomes,failed versions and
indeterminacies remain protected. No recovered-laptop data,Git publication,
hardware or operating authority is involved. Storage Guard reports16.3GiBfree
against34GiBrequired;source export/fresh installation are not executed. Existing
runtimes and bounded stdlib evidence are used without installation or source copy.

Next:joint within-hour forcing/output and independent thermal/fan identification,
including startup,dwell and power,are needed before physical or EN03consumer
admission. The present result is a model sensitivity,not such qualification.
The accepted resource bodies contain ambient temperature and irradiance,not
cell temperature or measured electrical output;they cannot identify these three
capacities. A discriminating comparison needs synchronized forcing,temperature
with a justified cell/back mapping,DC/AC power and fan state/power. Sampling and
uncertainty must resolve the identified thermal/actuator time scales;hourly means
and a hypothetical capacity card alone cannot supply that evidence.
