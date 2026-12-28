# Radiative and transient PV numerical correction 1.0.1

This EN01 successor corrects event-sensitive quadrature after the [first version](../radiative-transient-pv-v1/README.md) retained one failed refinement check. Its physical equations, cards, forcing, maximum outer steps, full 256-slot schedule and numerical supports remain unchanged. All 32 conditions and earlier outcomes are reused; this is a numerical correction, not independent confirmation or a new physical campaign. Read the [deviation record](deviation.md).

Read the [physical reference](reference.md), [base card](basecard.json), complete [matrix](matrix.json) and [protocol](protocol.json). Temperatures are Kelvin; convection is radiation-free by definition. Potential DC is extracted even under downstream AC clipping. The full ledger separates absorbed shortwave, DC, convection, incoming/outgoing radiation, thermal storage and downstream losses. End thermal state remains visible in comparisons of equal irradiation.

Core and independent methods use only the Python standard library. Internal RK4/quadrature substeps resolve nonsmooth energy channels at convection-zero and active electrical boundaries, while preserving the outer grid. All channels use the same substeps. The separate Heun reference retains its original 0.25 s method. Authored event fixtures informed by the observed defect precede the new freeze; the first corrected matrix result is exclusive and every failure remains visible. The full corrected matrix has not been used as a development pilot. Long-term output, physical accuracy and material feasibility remain unverified.

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=successors/radiative-transient-pv-v1.0.1 python3.12 -B -m unittest discover -s successors/radiative-transient-pv-v1.0.1/tests
# From this stage directory, use the externally recorded raw freeze digest:
PYTHONDONTWRITEBYTECODE=1 python3.12 -B study.py --capture --freeze-sha256 SHA256
PYTHONDONTWRITEBYTECODE=1 python3.12 -B study.py --check --freeze-sha256 SHA256
```

The original [solar model](../../docs/references/model.md), annual sensitivity study and [observation comparator](../measured-validation-v1/README.md) retain their prior meanings. This local study installs no environment or dependency. Gitless code-export proof remains pending while Storage Guard's reserve fails.
