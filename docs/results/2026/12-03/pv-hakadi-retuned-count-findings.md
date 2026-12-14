# Minimum modeled Hakadi count after retuning the TalTech exports

**79 parallel strings** are the minimum within the archived Hakadi
charge envelope and the registered TalTech constraints. Each string
uses the modeled series pair. For 78 strings, the most favorable
charge ceiling rounded up is **1,005.628 W AC**. The highest possible
export on June 22 still falls **12.968 mWh** below its permitted floor,
even with unlimited storage. The calculation keeps the 2.1 kW export
cap, both 420 W/min ramps, 1,015 W discharge rating, 90% efficiency
in each direction and the allowed 1 mWh loss per run.
[TalTech measured data](https://data.taltech.ee/records/6hayh-x0h25) ·
[Measured charge envelope](../../../../../storage-density/docs/results/2026/12-03/hakadi-charge-power-findings.md)

A retuned June 22 profile at **1,015 W AC charge**, combined with the
other 99 archived profiles, meets the export floor in all 100 runs.
The resulting paths fit within **54.302 Wh** of deliverable
capacity with a common opening between **21.6967 and 22.4380 Wh**.
All 15 modeled cutoff settings inherited from the 55-string discharge
template clear that capacity after proportional scaling to 79 identical
strings. The smallest certified stock margin is **17.630 Wh**.

At the rounded-up charge ceilings for 55 and 56 strings, the June 22
export deficits are **1.898574 Wh** and **1.699732 Wh**, respectively.
The exact profile calculation keeps both ramps and cyclic balance.
Earlier charge screens relaxed the joint ramp constraints. The local
supergradient and ramp-normal certificates here prove each weighted
export maximum, and the bound on 78 excludes all lower counts by
monotonicity in charge power.
[55- and 56-string certificates](pv-hakadi-charge-retune-verification.json) ·
[Earlier fixed-export charge screen](pv-hakadi-charge-join-findings.md)

The independent audit verified the weighted optima and closed both
common opening endpoints over all 100 runs. Both Gitless replays use
verified JSON evidence from the other repositories. The charging cap
uses the most generous measured pair envelope at any state. Empirical
charge acceptance through the schedule, synchronized series charging,
converter efficiency and installed pack behavior remain open.

[Exact count and stock results](../../../../successors/pv-hakadi-retuned-count-v1/results/study.json) ·
[Count verification](pv-hakadi-retuned-count-verification.json)

From the `solar-capture` repository root, reproduce both checks with
`storage-density` and `energy-orchestration` beside it.

```sh
python3.12 -B successors/pv-hakadi-charge-retune-v1/verify_export.py \
  --freeze-sha256 cfdb96d35b4e462c39721444d51422d90b58f2098dc72424ad3289bf2e858b78 \
  --study-sha256 eefe5b707844d495299021ac6cad14385def92be05aa0bd4d79d540b427d0700 \
  --replay-python "$(command -v python3.11)" --audit-python "$(command -v python3.12)"
python3.12 -B successors/pv-hakadi-retuned-count-v1/verify_export.py \
  --freeze-sha256 5301cf759f253d123c539a2164c8b96e301b697984720d8f1b42d1e511efa35e \
  --study-sha256 f6fc1f8539df950a089ec1145a80dbd135b26eaf80b866060369792d25c35c94 \
  --replay-python "$(command -v python3.11)" --audit-python "$(command -v python3.12)"
```
