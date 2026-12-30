# Study sources

## Study inputs

The [original specification](docs/provenance/EN-01-solar-capture.md) records the proposed scope. Use the [current research unit](docs/research/solar-capture/README.md) to distinguish proposed questions from measured outcomes.

- [01-research-method.md](docs/provenance/01-research-method.md)
- [02-interface-contracts.md](docs/provenance/02-interface-contracts.md)
- [03-execution-plan.md](docs/provenance/03-execution-plan.md)
- [README.md](docs/provenance/original-register.md)
- [package-provenance.json](docs/provenance/package-provenance.json)

## Publication evidence

The [publication review](docs/results/2026/12-14/publication.json) records the source comparison and its limits. The [portable records](docs/results/2026/12-14/portable/README.md) are derivatives for review. Keep the original inputs for replay. See the [additional provenance review](docs/results/2026/12-14/additional-review.md).

## Portable verification records

These entries locate review copies in the published JSON. Match the source field to the original path below. The digest identifies the original file, before machine-specific paths were replaced.

### pv-memory-verification

- Source `docs/results/2026/11-24/pv-memory-verification.json`
- [Portable record](docs/results/2026/12-14/portable/11-24.json)
- Original SHA-256 `ec762113143b6c117419f38b089568e728e7cc7431099a5c1e87c3bbe62ae379`

## Frozen evidence

The [replay guide](docs/runbooks/frozen-replay.md) maps the original inputs to their current locations. Historical paths and hashes in receipts refer to the [published snapshot](https://github.com/alvarovillalbaa/solar-capture/tree/e1813c4bd050a117ab8b184f4112b044b40a8952).

The [v2 input map](successors/source-layout-v2/bindings.json) binds the current files to the published names. The [frozen inventory](successors/source-layout-v2/inputs.sha256) lists the expected bytes for each entry.
