# Replay frozen studies

Use the [current source register](../../SOURCES.md) for new work. A frozen verifier may also check old documentation paths, instructions or report hashes. The [pre-migration revision](https://github.com/alvarovillalbaa/solar-capture/tree/e1813c4bd050a117ab8b184f4112b044b40a8952) preserves those names and bytes together. The original source references in JSON are relative to that revision.

## Current checkout

Keep the 8 files below byte-identical at their registered paths. For example, [this study record](../../successors/constant-faiman-v1/source-binding.json) pins [docs/sources/README.md](../../docs/sources/README.md). Only [SOURCES.md](../../SOURCES.md) tracks new sources. Treat the paths below as study inputs. A change to a bound file requires a separately versioned study.

- [AGENTS.md](../../AGENTS.md)
- [docs/references/model.md](../../docs/references/model.md)
- [docs/sources/01-research-method.md](../../docs/sources/01-research-method.md)
- [docs/sources/02-interface-contracts.md](../../docs/sources/02-interface-contracts.md)
- [docs/sources/03-execution-plan.md](../../docs/sources/03-execution-plan.md)
- [docs/sources/EN-01-solar-capture.md](../../docs/sources/EN-01-solar-capture.md)
- [docs/sources/README.md](../../docs/sources/README.md)
- [docs/sources/package-provenance.json](../../docs/sources/package-provenance.json)

The archive is useful for comparisons with the original publication. It cannot supply any owner files that were omitted from publication.

## Export the historical layout

From a clone containing the revision below, run this in a shell with pipeline error checking. Use a fresh directory with room for the export. For a shallow clone, fetch the revision first or use the [matching source archive](https://github.com/alvarovillalbaa/solar-capture/archive/e1813c4bd050a117ab8b184f4112b044b40a8952.tar.gz).

~~~sh
set -eo pipefail
revision=e1813c4bd050a117ab8b184f4112b044b40a8952
test "$(git rev-parse "$revision^{tree}")" = "f14c4641529905cbb57a0b40a4bfb6e4da9a4126"
stage=$(mktemp -d)
git archive --format=tar --prefix=solar-capture/ "$revision" | tar -xf - -C "$stage"
cd "$stage/solar-capture"
~~~

Use the [commands at that revision](https://github.com/alvarovillalbaa/solar-capture/blob/e1813c4bd050a117ab8b184f4112b044b40a8952/README.md) inside the export. For commands requiring Git history, use a separate clone at the same revision. Supply only authorized sibling inputs at the revisions specified by the study. A published derivative cannot replace a required original. Stop on any missing input or digest mismatch. Keep new output separate from the archived receipts.

## Original verification

The original verifier reads the published source paths directly. Run it from inside the isolated export above. Use a compatible interpreter with the existing FND-01 validator dependencies. Set CONTRACTS_SRC to the absolute path of the authorized research-contracts src directory.

~~~sh
PYTHONPATH="src:.:$CONTRACTS_SRC" python3 -B scripts/verify.py
~~~

## Input locations

Each row identifies the original path, the current file and its SHA-256. The full Git archive was checked against all 1,496 tracked entries in the revision. The check covers the published tree only.

| Original | Current | SHA-256 |
| --- | --- | --- |
| [docs/sources/01-research-method.md](https://github.com/alvarovillalbaa/solar-capture/blob/e1813c4bd050a117ab8b184f4112b044b40a8952/docs/sources/01-research-method.md) | [docs/sources/01-research-method.md](../../docs/sources/01-research-method.md) | 4b81599ed7548e9200e8efd3319737c00a8a6ad8f9478b28cfb0787c1cd59d8e |
| [docs/sources/02-interface-contracts.md](https://github.com/alvarovillalbaa/solar-capture/blob/e1813c4bd050a117ab8b184f4112b044b40a8952/docs/sources/02-interface-contracts.md) | [docs/sources/02-interface-contracts.md](../../docs/sources/02-interface-contracts.md) | 0f63455ea2dc622dcb3ea37f90b3dc419acb79120f09c9a920577dc908d68499 |
| [docs/sources/03-execution-plan.md](https://github.com/alvarovillalbaa/solar-capture/blob/e1813c4bd050a117ab8b184f4112b044b40a8952/docs/sources/03-execution-plan.md) | [docs/sources/03-execution-plan.md](../../docs/sources/03-execution-plan.md) | 53847ec5dfab0ce285f18b45ec6d4ddf0dfa150ff4a448a9abf910d7a1d08945 |
| [docs/sources/EN-01-solar-capture.md](https://github.com/alvarovillalbaa/solar-capture/blob/e1813c4bd050a117ab8b184f4112b044b40a8952/docs/sources/EN-01-solar-capture.md) | [docs/sources/EN-01-solar-capture.md](../../docs/sources/EN-01-solar-capture.md) | 5cdb5cff1e897d005913a30e69f56964b0a1253f1da96ca7c107e2dbc2b980cb |
| [docs/sources/README.md](https://github.com/alvarovillalbaa/solar-capture/blob/e1813c4bd050a117ab8b184f4112b044b40a8952/docs/sources/README.md) | [docs/sources/README.md](../../docs/sources/README.md) | 449cf36de5eccfe96e079994665e43ebc728b819da1f7d2d588aa2ceb759ff4d |
| [docs/sources/package-provenance.json](https://github.com/alvarovillalbaa/solar-capture/blob/e1813c4bd050a117ab8b184f4112b044b40a8952/docs/sources/package-provenance.json) | [docs/sources/package-provenance.json](../../docs/sources/package-provenance.json) | 9dd39dd09ec5d409c1c8770d55c48b29e13ccc521670e045a99e1978ed0aebd0 |
