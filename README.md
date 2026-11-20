# solar-capture

<!-- project-family:start -->
> **Project family:** [Engineering Research](https://github.com/alvarovillalbaa#engineering-research) · **Area:** Energy
<!-- project-family:end -->

Last updated: 2026-10-31

EN-01: an offline photovoltaic sensitivity toolkit. It separates incident and
absorbed optical energy, temperature feedback, DC conversion, inverter clipping
and cooling demand. Python 3.11+, standard library only for domain execution.

```sh
PYTHONPATH=src python3.12 -m solar_capture demo
PYTHONPATH=src python3.12 -m solar_capture --help
PYTHONPATH=src python3.12 -m unittest discover -s tests/unit
```

Read the [source spec](docs/sources/EN-01-solar-capture.md),
[model and boundary](docs/references/model.md), [protocol](protocols/study.json),
[report](reports/thesis.md) and [acceptance map](docs/references/acceptance.md).
All included weather and component parameters are invented. The source spec
explicitly permits a sensitivity release when measured optical/reference output
is unavailable. This release establishes software behavior and conditional
model responses; empirical yield, coating feasibility and population transfer
remain unresolved. Review is deferred per user instruction.

The public API is `simulate(scenario, design)` and
`compare(scenario_set, designs, protocol)`. JSON inputs carry units and provenance.
The CLI supports `validate`, `simulate`, `compare`, `experiment` and `reproduce`.
Run it with `--help` for the corresponding file arguments. Missing weather is
preserved; incomplete years never acquire an annual-yield estimate. No external
PV library, dataset, service, provider or live actuator is required.

Reproduce the frozen study with `PYTHONPATH=src:. python3.12 scripts/study.py replay`.
Contract verification additionally uses the separately owned FND-01 package and
its existing validator dependencies. Source-export replay is not a fresh install.
No redistribution license is assigned to original code in this personal release.
