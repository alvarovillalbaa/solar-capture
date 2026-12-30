# Working in solar-capture

Implement EN-01 only. Read README.md, docs/provenance/EN-01-solar-capture.md and
docs/references/model.md. This is a local sensitivity toolkit, never a plant
controller. No invented weather or parameter range is empirical validation.
Preserve frozen protocols and first outcomes. Changes after outcome inspection
require a new version. FND-01 owns evidence envelopes; no cyclic imports.
Run `PYTHONPATH=src python3.12 -m unittest discover -s tests/unit` and
`git diff --check`. Tests use T2 invented fixtures. No new environment, service,
dependency, database or provider is needed. Respect Storage Guard.

For frozen commands, follow the [replay guide](docs/runbooks/frozen-replay.md).
Preserve the [source-layout-v2 freeze](successors/source-layout-v2/freeze.json) and prior evidence.
