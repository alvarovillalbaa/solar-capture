# Radiative and transient PV thermal sensitivity v1

This additive EN01 study separates explicit long-wave exchange and finite thermal storage while holding optical/electrical assumptions fixed. Four variants cross steady/transient response with convection-only/radiative loss. Their 32 authored forcing/card conditions retain 128 logical arms and 256 scheduled numerical runs. No measured data, calibrated module card, annual gain or operating authority is supplied.

Read the [physical reference](reference.md), [base card](basecard.json), complete [matrix](matrix.json) and [protocol](protocol.json). Temperatures are Kelvin; convection is radiation-free by definition. Potential DC is extracted even under downstream AC clipping. The full ledger separates absorbed shortwave, DC, convection, incoming/outgoing radiation, thermal storage and downstream losses. End thermal state remains visible in comparisons of equal irradiation.

Core and independent methods use only the Python standard library. Authored analytic fixtures precede the frozen main matrix. The first result is exclusive; failures are retained. Exact replay checks numerical repeatability, with independent integration supplying a separate numerical comparison. Long-term output, physical accuracy and material feasibility remain unverified.

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=successors/radiative-transient-pv-v1 python3.12 -B -m unittest discover -s successors/radiative-transient-pv-v1/tests
# From this stage directory, use the externally recorded raw freeze digest:
PYTHONDONTWRITEBYTECODE=1 python3.12 -B study.py --capture --freeze-sha256 SHA256
PYTHONDONTWRITEBYTECODE=1 python3.12 -B study.py --check --freeze-sha256 SHA256
```

The original [solar model](../../docs/references/model.md), annual sensitivity study and [observation comparator](../measured-validation-v1/README.md) retain their prior meanings. This local study installs no environment or dependency. Gitless code-export proof remains pending while Storage Guard's reserve fails.
