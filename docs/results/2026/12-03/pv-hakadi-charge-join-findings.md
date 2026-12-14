# Recharge power beside the TalTech discharge sizing

Keeping the 100 archived TalTech export paths requires **1,014.994187 W**
of AC charging power to restore the opening reserve, even with unlimited
storage capacity. The June 22 run sets the limit. The generous sum of
the two observed Hakadi recharge ceilings gives **11.603391 W** per
series pair in ten-second windows, rounded up. With 90% charging
conversion, **55** and **56** parallel strings allow at most about
**709.096 W** and **721.989 W** of AC charge, respectively. Neither
count can close the retained export paths under the measured envelopes.
[TalTech measured data](https://data.taltech.ee/records/6hayh-x0h25) ·
[EN-02 charge envelopes](../../../../../storage-density/docs/results/2026/12-03/hakadi-charge-power-findings.md)

The fixed paths need **at least 79 parallel strings** on charge power
alone. Using the more generous instantaneous power bound still gives
79. The earlier smaller counts certify the discharge power and usable
work comparisons under the assumed charger rating. The 105- and
106-string cases clear the charge-power screen. Series-current
compatibility, charge acceptance across operating states and sufficient
installed capacity at 79 strings remain open.

Retuning export changes the charge requirement. A relaxation that retains
each pointwise ramp ceiling and the same export-energy floor requires
at least **128.843296 W** of common AC charge, within the generous
55-string ceiling. Feasibility with 55 or 56 strings remains open under
full time coupling, finite stock and the original 1,015 W discharge rating.

The independent audit verified the clipped sums and supporting bounds
in **785,610** native intervals. It checked the count inequalities using
only the verified charge-envelope result and verification JSON from EN-02.
The EN-02 audit independently checked **203,746** native recharge samples
and **203,354** window starts across the four published logs. The join
ran without networking in a Gitless stage and reproduced the result
byte for byte.

[Exact per-run requirements](../../../../successors/pv-hakadi-charge-join-v1/results/study.json) ·
[Verification](pv-hakadi-charge-join-verification.json)

From the `solar-capture` repository root, reproduce the join with both
`storage-density` and `energy-orchestration` beside it.

```sh
python3.12 -B successors/pv-hakadi-charge-join-v1/verify_export.py \
  --freeze-sha256 58033e09710af4612056a270541778c736f2ae626ce6568fa8b2b3503aef2503 \
  --study-sha256 29d2413fef22ae07d7f9aefc0744241e130526a91483b1583cfa5a9766a8efcd \
  --replay-python "$(command -v python3.11)" --audit-python "$(command -v python3.12)"
```
