# Replay frozen studies

## Current checkout

From the repository root, use Python 3.11 or later with the standard library. The [v2 study](../../successors/source-layout-v2/README.md) checks the full published inventory. The stage command verifies it again while writing a new directory. No Git history, credentials or network access are needed for this step.

~~~sh
python3 -B successors/source-layout-v2/study.py replay
python3 -B successors/source-layout-v2/test_controls.py
work=$(mktemp -d)
python3 -B successors/source-layout-v2/study.py stage "$work/solar-capture" && cd "$work/solar-capture"
~~~

Use the [original commands](https://github.com/alvarovillalbaa/solar-capture/blob/e1813c4bd050a117ab8b184f4112b044b40a8952/README.md) inside the export. Stop on any error. Keep outputs separate from archived results. A frozen command that reads Git history needs a separate clone at [the original revision](https://github.com/alvarovillalbaa/solar-capture/tree/e1813c4bd050a117ab8b184f4112b044b40a8952) with tree `f14c4641529905cbb57a0b40a4bfb6e4da9a4126`. Supply any authorized sibling repositories or original owner records at their specified revisions. A public projection cannot replace an original.

## Bound inputs

The [complete mapping](../../successors/source-layout-v2/bindings.json) also covers earlier publication moves and exact snapshots of edited files. Each row below opens the original and the corresponding input in this revision. Update the [live source register](../../SOURCES.md) separately.

| Published name | Current input |
| --- | --- |
| [AGENTS.md](https://github.com/alvarovillalbaa/solar-capture/blob/e1813c4bd050a117ab8b184f4112b044b40a8952/AGENTS.md) | [successors/source-layout-v2/originals/AGENTS.md.snapshot](../../successors/source-layout-v2/originals/AGENTS.md.snapshot) |
| [docs/references/model.md](https://github.com/alvarovillalbaa/solar-capture/blob/e1813c4bd050a117ab8b184f4112b044b40a8952/docs/references/model.md) | [successors/source-layout-v2/originals/docs/references/model.md.snapshot](../../successors/source-layout-v2/originals/docs/references/model.md.snapshot) |
| [docs/sources/01-research-method.md](https://github.com/alvarovillalbaa/solar-capture/blob/e1813c4bd050a117ab8b184f4112b044b40a8952/docs/sources/01-research-method.md) | [docs/provenance/01-research-method.md](../../docs/provenance/01-research-method.md) |
| [docs/sources/02-interface-contracts.md](https://github.com/alvarovillalbaa/solar-capture/blob/e1813c4bd050a117ab8b184f4112b044b40a8952/docs/sources/02-interface-contracts.md) | [docs/provenance/02-interface-contracts.md](../../docs/provenance/02-interface-contracts.md) |
| [docs/sources/03-execution-plan.md](https://github.com/alvarovillalbaa/solar-capture/blob/e1813c4bd050a117ab8b184f4112b044b40a8952/docs/sources/03-execution-plan.md) | [docs/provenance/03-execution-plan.md](../../docs/provenance/03-execution-plan.md) |
| [docs/sources/EN-01-solar-capture.md](https://github.com/alvarovillalbaa/solar-capture/blob/e1813c4bd050a117ab8b184f4112b044b40a8952/docs/sources/EN-01-solar-capture.md) | [docs/provenance/EN-01-solar-capture.md](../../docs/provenance/EN-01-solar-capture.md) |
| [docs/sources/README.md](https://github.com/alvarovillalbaa/solar-capture/blob/e1813c4bd050a117ab8b184f4112b044b40a8952/docs/sources/README.md) | [docs/provenance/original-register.md](../../docs/provenance/original-register.md) |
| [docs/sources/package-provenance.json](https://github.com/alvarovillalbaa/solar-capture/blob/e1813c4bd050a117ab8b184f4112b044b40a8952/docs/sources/package-provenance.json) | [docs/provenance/package-provenance.json](../../docs/provenance/package-provenance.json) |
