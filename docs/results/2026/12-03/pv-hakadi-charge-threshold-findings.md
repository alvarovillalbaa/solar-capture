# Charger power and usable stock at 79 Hakadi strings

The minimum modeled AC charging rating is **1,014.148331 W**
to the displayed precision. June 22 binds this threshold. Its
retuned export reaches the allowed service floor exactly, and
the other 99 export profiles close without retuning. The 2.1 kW
export cap, symmetric 420 W/min ramp, 1,015 W discharge rating,
90% efficiency in each direction and 1 mWh per-run export
allowance are inherited from the count study.
[TalTech measured data](https://data.taltech.ee/records/6hayh-x0h25) ·
[79-string count study](pv-hakadi-retuned-count-findings.md)

The minimum-rating witness needs **54.338408 Wh** of deliverable
stock and admits a common opening between 21.696705 and
22.474413 Wh. All 15 scaled 79-string discharge settings cover
that witness, with at least 17.594 Wh of certified stock margin.
At 90% charging conversion, the required terminal power is
11.553589 W per series string. The archived upper envelope is
11.603390 W, leaving only **0.4292%** for a uniform reduction in
assumed available charge power at this capacity.
[Hakadi measurements](../../../../../storage-density/docs/results/2026/12-03/hakadi-charge-power-findings.md)

## What the smaller capacity requires

A 28.5-minute interval in the retained August 29 profile binds
stock at the cyclic threshold. Its mandatory draw minus the most
charge available within that interval is already 54.338408 Wh.
Changing only the June 22 export therefore cannot recover the
previous 54.302 Wh capacity at 1,014.148331 W.

Keeping the exact previous capacity of 814529999/15000000 Wh
requires at least `1562084984531/1539000000` W by inverting
the August 29 interval's clipped recharge. The original 1,015 W
witness still closes all 100 runs at that capacity. This brackets
the required rating to about **10.052 µW** with the same 99
retained profiles. The retuned witness at the lower end uses
0.0000000464 Wh more than the exact capacity. That leaves the exact
minimum within the bracket unresolved.
[Stock-cut certificate](../../../../successors/pv-hakadi-charge-threshold-v1/stock-cut-v1/proof.json) ·
[Stock-cut verification](pv-hakadi-charge-stock-cut-verification.json)

## Proof and scope

The cyclic maximum is concave in the charger rating. The
independently verified optima attain the service floor at the
reported root and strictly exceed it at 1,015 W. If a smaller
rating reached the floor, their interpolant would contradict the
optimum at the root. The audits reconstruct the native source
bins, certify the weighted optima, and close 1,571,220 stock
steps from the two common-opening endpoints in each study. The
original solar pilot and main studies replay exactly, and all
20 solar and 25 storage unit tests pass.
[Exact threshold and witness](../../../../successors/pv-hakadi-charge-threshold-v1/results/study.json) ·
[Threshold verification](pv-hakadi-charge-threshold-verification.json)

These are retrospective perfect-preview results. The 99-profile
restriction applies to the finite-stock bound. A new August 29
export could change it. Simultaneous charging, power availability
through the full state-of-charge trajectory and pack operation
remain unmeasured.

## Reproduce the checks

```sh
python3.12 -B successors/pv-hakadi-charge-threshold-v1/verify_export.py \
  --freeze-sha256 ad19f0329a37029fac4f5f8cb39114e369fdaab34aaae84652a7acfd69c5825e \
  --study-sha256 09c16c426cb8dd8beb5358b28ce6c8ccfb53214faebd98f9f92d87656446ed6b \
  --replay-python python3.11 --audit-python python3.12
python3.12 -B successors/pv-hakadi-charge-threshold-v1/stock-cut-v1/prove_stock_cut.py audit \
  --freeze-sha256 2463f1770cfb6fa5244718a708468a5a92ee2dcfaedd6232a8f7c13b2a4d6605 \
  --study-sha256 c2bf7082b111c9a8221bd205019b8c48713d653cc3fd50330070cba31feeff7d
```
