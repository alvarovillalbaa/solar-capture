# Net-AC observation comparison v1

Last updated: 2026-11-16

`en01-net-ac-validation/1.0.1` adds a numerical comparison boundary for future
measured PV output. The frozen EN-01 toolkit had no observation comparator.
This successor compares matching UTC windows of **net AC after auxiliaries**,
keeps complete residual/coverage records, and binds scenario, design,
observations, protocol and source hashes. It leaves the original simulator,
protocols and outcomes unchanged. No measured dataset is included or accepted as
verified by this release; the retained example is T2 invented arithmetic.

Sandia's [PVPMC validation procedure](https://pvpmc.sandia.gov/model-validation/model-validation-procedure/)
uses basic error analysis, residual analysis and baseline comparisons. It
compares measured/model energy and cautions that a whole model chain cannot
uniquely attribute an error to a component. The earlier
[Sandia validation paper](https://pvpmc.sandia.gov/app/uploads/sites/243/2022/10/Stein_PV-Validation_Paper_2010_FINAL_SP.pdf)
also motivates documented system boundaries and measurement uncertainty. Both
primary sources were inspected on 2026-11-16. This code implements a bounded
residual comparison, not that complete validation procedure or a compliance claim.

## Metrics and bounds

For paired interval duration `dt_i` and signed residual
`e_i = modeled_net_W_i - observed_net_W_i`, with `T = sum(dt_i)`:

- `bias_W = sum(dt_i e_i) / T`.
- `RMSE_W = sqrt(sum(dt_i e_i²) / T)`; MAE replaces the square with absolute value.
- Predicted/observed energy is `sum(dt_i P_i) / 3600` Wh. Negative auxiliary
  imports remain signed. Paired energy bias is `sum(dt_i e_i) / 3600`.

Duration weighting is the authored generalization for unequal averaging windows;
rows are not independent physical replications. The protocol normalizes bias and
RMSE limits by declared inverter W, avoiding division by near-zero signed energy.
All thresholds, their basis and their exact protocol hash remain in the result.

For supplied simultaneous absolute meter bounds `u_i`, bias lies within
`bias ± sum(dt_i u_i)/T`; RMSE lies between the weighted RMS of
`max(0, abs(e_i)-u_i)` and that of `abs(e_i)+u_i`. These are conservative,
deterministic inequalities, conditional on the supplied bounds being valid.
No independence, Gaussian noise or confidence level is inferred. They do not
include weather-input error or model discrepancy unless externally represented.
Missing matched uncertainty blocks a numeric pass; nonfinite/negative bounds
are rejected. Bounds crossing a registered tolerance remain indeterminate.

## Input and evidence boundary

The API is `pv_validation.compare_observations(scenario, design, observation,
protocol)`. Read the [T2 request](examples/request.json) for the exact versioned
record shape. Observation design hashes bind the declared metering boundary;
gross inverter AC cannot be compared silently with the model's net output.
Timestamps are explicit UTC window starts. Duplicate, overlapping, reversed or
unmatched intervals fail; no interpolation or offset fitting occurs here.

The protocol registers separate calibration/evaluation campaign IDs and whole
site-years, exact scenario/design hashes, minimum paired-time coverage and error
limits. Missing, rejected, imputed and absent observations remain in scheduled
denominators and output rows. Missing prediction weather cannot form a pair.
The conditional numeric disposition is based on the fixed requested coverage,
never a silently reduced complete-case denominator. Paired-window energy is not
called annual energy unless both series completely cover the same calendar year.

The example has two windows totaling three hours: 2000 W predictions and
1900/2200 W invented observations over one/two hours. Bias is -100 W, RMSE is
about 173.205 W, and energy difference is -300 Wh. Its conditional numeric gate
passes its toy thresholds; **empirical_acceptance remains not_established**.
Changing the class to `declared_measurement` records an unverified declaration,
not proof that the data, rights, calibration, independence or preregistration
are genuine. The evaluator never grants empirical acceptance automatically.

An actual campaign still needs rights-cleared metered net AC, matched measured
weather and equipment metadata, calibrated uncertainty, a genuinely independent
holdout and scientific review. Optical/material feasibility cannot be inferred
from whole-system residuals. `registered_claim` preserves the caller's assertion;
content hashes cannot prove when a protocol was registered. Choose tolerances
from instrumentation and intended use before examining holdout outcomes; changed
inputs, thresholds or exclusions require a new protocol/version and retained
original evidence. Do not relabel the included fixtures as measurements.

## Reproduce

From the repository root, using an existing Python 3.12 interpreter:

```sh
PYTHONPATH=src:successors/measured-validation-v1 python3.12 -B -m unittest discover -s successors/measured-validation-v1/tests
PYTHONPATH=src:successors/measured-validation-v1 python3.12 -B successors/measured-validation-v1/assess.py --check
```

`assess.py --input REQUEST.json` emits JSON to stdout; `--output NEW.json` uses an
exclusive write and refuses existing evidence. The
[active example result](results/example-v1.0.1.json) and
[active verification receipt](../../docs/results/2026/11-16/measured-validation-v1.0.1-verification.json)
record this implementation's proof. Source/tests are isolated outside the
original frozen paths. No dependencies, environments, providers, deployment,
physical operation or publication are involved.

## Minor correction after review

Version 1.0.0 checked `math.isfinite` before the supported range, so an integer
such as `10**400` for `uncertainty_W` raised `OverflowError` while converting to
float. Version 1.0.1 checks type and finite numeric support bounds before that
conversion, rejecting oversized integers as invalid input. A regression covers
power, duration, metrology and threshold fields. This changes admission for
malformed inputs, not the retained valid fixture's physical calculations.

The original code, tests, example, first receipt and linked docs are preserved
in the bounded [v1.0.0 history archive](history/v1.0.0-source.tar.gz), with
[per-file byte hashes](history/v1.0.0-manifest.json). The original
[example](results/example.json) and
[first receipt](../../docs/results/2026/11-16/measured-validation-v1-verification.json)
also remain unchanged. Active `--check` selects the separate 1.0.1 result above;
this is a corrected replay of the same T2 inputs, not new measured evidence.
