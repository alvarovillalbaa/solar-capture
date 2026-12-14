# Source status admission correction

Version 1.0.0 reached the frozen study entry point and refused the accepted
constant Faiman parent before enumerating any model-family pair. Its parent
reader required `PASS` in both parent documents. The audited parent study
instead records `COMPLETE_CONDITIONAL_MODEL_CLASS_PROOF`, while its accepted
audit records `PASS` and binds the same study hash.

Version 1.0.1 checks those two levels with their exact existing statuses and
adds a control using the pinned parent. The model registry, raw data, previous
results, solver, numerical audit, derivation and runner are unchanged. The
original frozen code, tests, attempt marker and observed refusal are retained.
[Original freeze](../pv-shape-v1/freeze.json) · [Observed refusal](../../docs/results/2026/11-24/pv-shape-first.json)
