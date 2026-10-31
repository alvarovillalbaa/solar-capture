# EN-01 development acceptance

Last updated: 2026-10-31

| Source requirement | Evidence and status |
|---|---|
| T01 scope and measurement boundary | `model.md`: aperture, installation, mass, rated capacity, thermal and electrical boundaries |
| T02 weather and parameter manifests | `data/manifests/weather.json`, `configs/designs.json`, source/rights register; invented data, no empirical coverage claimed |
| T03 executable baseline and independent fixtures | 20 T2 tests; low/high-light legacy PVWatts, heat balance, geometry, zero, clipping, auxiliary, UTC, units, overlap, missingness, leap years |
| T04 optical/thermal factorial and stress suite | 12 registered designs, fixed-25°C ablation, eight weather/operation stresses, two correlated parameter corners; declared physical-support limits |
| T05 frozen protocol/search/holdout | `protocols/study.json`, `freeze.json`, code revision and pre-outcome Git freeze commit |
| T06 all outcomes, hypotheses and thesis | `results/pilot`, `results/main`, `reports/comparison.csv`, `reports/sensitivity.svg`, `reports/thesis.md`; null/negative/incomplete outcomes retained |
| Pure API / named CLI / offline example | `simulate`, `compare`, CLI validate/simulate/compare/experiment/reproduce; `examples` trace and input hashes |
| Annual integration <0.1% | Independent Decimal integration on 18 full annual traces; verifier receipt records actual discrepancy |
| FND-01 schemas and lineage | 17 envelopes: three artifacts, dataset, experiment and 12 results; schema/semantic, byte hashes and linked identities verified |
| Reproduction | Exact full-study, table/figure and CLI replay; gitless network-disabled source export; no fresh-install claim |
| Research review | Deferred by explicit user instruction; no human scientific acceptance or hosted CI claimed |
| Measured performance / material feasibility | Unresolved; source permits sensitivity release when measured optical/reference output unavailable |
| Physical deployment / superiority | Not established; no actuation/fabrication initiated |

The development delivery is the source-permitted sensitivity toolkit and report.
It is not a claim that empirical hypotheses or a product/physical release passed.
`../release-status.json` owns publication and current delivery state; verification
receipts under `../results/2026/10-31/` retain the actual commands and proof limits.
