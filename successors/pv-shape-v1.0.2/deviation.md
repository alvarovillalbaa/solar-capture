# Accepted source record admission

Version 1.0.0 refused the parent at the study-status assertion before model
execution. Version 1.0.1 corrected that check. Its actual-parent control then
exposed a second mismatch. The parent `CSV_sha256` field maps a filename to
its hash. The reader had compared the entire field with a bare hash string.
The orchestration invocation recorded the failing control and proceeded to
freeze 1.0.1. That version has no capture marker or scientific result.

Version 1.0.2 checks the literal map with exactly one `rows.csv` key. It retains
the actual-parent control and requires both runtimes to pass it before
freezing. Solver, numerical auditor, runner, model registry, derivation and
scientific inputs are unchanged across the three versions. Both prior
versions and their recorded failures are kept in place.
[First refusal](../../docs/results/2026/11-24/pv-shape-first.json) ·
[Second refusal](../../docs/results/2026/11-24/pv-shape-development-02.json) ·
[Earlier correction](../pv-shape-v1.0.1/deviation.md)
