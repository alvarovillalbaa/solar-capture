# Radiative and transient PV sensitivity: retained numerical limit

The new [four-arm model](../../../../successors/radiative-transient-pv-v1/README.md) adds two-face long-wave exchange and thermal storage to EN01's sensitivity work. **Overall registered numerical acceptance is not achieved:** all 256 scheduled runs and energy-balance checks completed, but one of 128 coarse-refinement checks failed. The complete [first result](../../../../successors/radiative-transient-pv-v1/results/study.json) is preserved. No parameter, matrix, gate or frozen source was changed after this result.

The [reference](../../../../successors/radiative-transient-pv-v1/reference.md) documents the nonlinear heat balance, Kelvin fourth powers and [Barry2020 Appendix A1](https://asr.copernicus.org/articles/17/165/2020/asr-17-165-2020.html) basis. This is our declared isothermal module implementation, not the paper's fitted smoothing model or a reproduction of its validation results. Every module, convection and forcing value is authored. Convection is explicitly radiation-free; adding radiation to a fitted aggregate coefficient would risk double counting.

Thirty-two conditions cross four one-hour profiles, two convection coefficients, two sky temperatures and two heat capacities. Each condition has steady/transient and radiation-on/off arms. Transient runs use 5, 2.5 and 1.25 s steps; steady runs solve a bracketed equilibrium. The matrix contains 128 logical arms and 256 numerical runs, not 256 independent physical samples. No observational dataset was admitted.

## Conditional mechanism results

The following post-capture explanatory example uses 10 m2 aperture, h=10 W/(m2 K), C_A=4000 J/(m2 K), initial/air/ground 293.15 K and effective sky 273.15 K. Values are derived from retained results and rounded to six decimals for numerical navigation, not measurement precision. Transient rows use the registered 1.25 s result.

| Arm | Night final K | Grouped-pulse net AC Wh | Split-pulse net AC Wh | Split minus grouped Wh | Split minus grouped end storage J |
|---|---:|---:|---:|---:|---:|
| Steady convection | 293.150000 | 392.402051 | 392.402051 | 0.000000 | 0.000000 |
| Steady radiative | 288.736985 | 465.865719 | 465.865719 | 0.000000 | 0.000000 |
| Transient convection | 293.150000 | 432.356002 | 451.154341 | 18.798339 | 69429.276849 |
| Transient radiative | 288.736985 | 474.458878 | 482.058538 | 7.599660 | 2672.642077 |

Explicit exchange with the colder sky permits below-ambient night temperature; the no-radiation arms stay at ambient in this case. Both pulse histories deliver 9,600,000 J incident shortwave to the aperture. Instantaneous steady arms have identical integrated electrical energy for the two histories. Across all eight matching parameter combinations, split minus grouped net AC is 4.169495–18.798339 Wh for transient convection and 2.287082–7.599660 Wh for transient radiation. These are finite authored responses, without a population interval or physical superiority claim.

Terminal stored heat differs, as the example shows. Equal irradiation is therefore not matched terminal thermal state, an annual-yield comparison or a complete-cycle design benefit. Gross radiation, signed convection, DC extraction and thermal storage remain in the ledger. Inverter clipping is zero throughout this particular matrix; its implementation is exercised only by authored unit fixtures here. Potential DC is still extracted under downstream AC clipping in the declared model, so open-circuit thermal behavior remains absent.

## Numerical verification and the failed check

The [independent checker](../../../../successors/radiative-transient-pv-v1/results/independent.json) imports no implementation. Separate equilibrium roots and Heun integration at 0.25 s reconstructed all 128 logical arms: 1,472 temperature and 9,408 energy comparisons passed. Maximum differences were 1.1705433848874236e-6 K and 2.402457035240899e-7 against the registered gross energy scale. These are numerical comparisons, not physical error bounds. All 256 primary energy balances pass, with maximum normalized residual 5.3673865903490433e-14.

The retained failure is `split_sun-h30-skyclear-C4000`, transient radiative, 5 s versus 1.25 s. In segment 1 (600–1200 s), `thermal_throughput_J` differs by -26.651548706 J over a 15,793,745.965005472 J gross normalizer: 1.6874748248482322e-6 exceeds the unchanged 1e-6 support. The trajectory crosses ambient, producing a kink in the integrated absolute convection used by this diagnostic. Other energy-channel differences in that segment are at most 3.94e-11 normalized; net AC differs by about 2.19e-6 J. The [data-only diagnosis](../../../../successors/radiative-transient-pv-v1/results/refinement-failure.json) preserves the exact values. This localization does not erase the failed registered gate.

First-result replay is byte-identical on Python 3.12.14 and 3.11.16. Both commands return exit 1 because they reproduce the retained numerical failure. The independent reports also match exactly and return exit 1: arithmetic reconstruction passes, while primary numerical gates do not all pass. A data-only audit checks all 160 paired subtractions (4,000 fields) and 32 night annotations. Generic FND validation passes one new artifact envelope and three tamper refusals; it supplies neither numerical acceptance nor physical validation.

Before freezing, 18 core tests, seven external authored driver checks and 61 independent self-checks passed on each interpreter. Eight authored adapter arms passed 92 temperature and 588 energy comparisons. The [development events](radiative-pv-development-events.json) retain earlier fixture and coarse-refinement failures. The [native baseline](radiative-pv-native-baseline.json) preserves the original 20 tests, 254 study rows, 18 annual integrations and 17 FND envelopes; its 34 source/evidence file hashes, sizes and nanosecond mtimes remain unchanged.

## Next scientific and numerical boundaries

A versioned numerical correction should split integration/quadrature steps at convection-zero crossings, with analogous treatment for electrical clipping boundaries. It must retain this first version and its failed gate; reused conditions would not become independent confirmation. No correction or new run is claimed by this report.

The physical model still lacks calibrated convection/heat capacity/emissivity, independent module observations, cell-to-back gradients, mounting conduction and humidity/condensation behavior. A cooler simulated module or larger simulated net AC does not establish accuracy, coating feasibility, annual gains or operating authority. Candidate SLTE measurement rights, resources and uncertainty remain unresolved; no data was downloaded. Gitless source export is pending because Storage Guard found 6.4 GiB free against its 30 GiB reserve. No dependency, environment, hardware action, commit or publication was introduced.
