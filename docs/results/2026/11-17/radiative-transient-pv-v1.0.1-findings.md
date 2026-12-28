# PV event-quadrature correction 1.0.1

The [versioned correction](../../../../successors/radiative-transient-pv-v1.0.1/README.md) passes all 256 energy-balance and 128 refinement checks. Its [first corrected capture](../../../../successors/radiative-transient-pv-v1.0.1/results/study.json) completed all 256 scheduled runs without errors. The [original failed version](radiative-transient-pv-v1-findings.md) remains unchanged, including its false overall numerical-acceptance status.

The defect was quadrature across a convection-zero crossing: absolute convection in the thermal-throughput diagnostic has a kink. Version 1.0.1 splits accepted RK4 state and energy quadrature intervals at relevant temperature thresholds, retaining the original maximum outer steps. Every energy channel uses the same stages; temperature is never snapped to an event. The [deviation record](../../../../successors/radiative-transient-pv-v1.0.1/deviation.md) states that this correction was designed after inspecting the earlier result. The conditions are reused, with no new independent confirmation.

| Registered check | Original v1 | Corrected v1.0.1 |
|---|---:|---:|
| Completed runs / scheduled | 256 / 256 | 256 / 256 |
| Energy balances passed | 256 / 256 | 256 / 256 |
| Refinement checks passed | 127 / 128 | 128 / 128 |
| Previously failing case: maximum gross energy difference | 1.6874748248482322e-6 | 2.1704294899864632e-10 |
| Unchanged energy-refinement support | 1e-6 | 1e-6 |

The worst corrected energy-refinement difference over the full matrix is 1.7028320153798446e-9; the worst temperature-refinement difference is 1.5858631741139106e-8 K. Maximum normalized balance residual is 5.3673865903490433e-14. These are numerical arithmetic measures, not physical uncertainty or instrument precision.

Static checks establish exact equality of all 32 card/forcing cases, base-card bytes and 26 scientific protocol fields. Physical equation/domain/balance functions and the independent reference functions are unchanged. The input hashes match in all 256 old/new slots. Accepted integration work changes from 322,560 outer intervals to 322,626 internal intervals, with 66 convection-zero labels. These counters exclude trial root evaluations and are not a runtime benchmark or physical event count. Clipping and DC-floor events remain inactive in this particular matrix; authored fixtures exercise clipping crossings.

The [independent report](../../../../successors/radiative-transient-pv-v1.0.1/results/independent.json) retains the separate fixed-0.25 s Heun method, without primary event alignment. It reconstructs 128 logical arms, passing 1,472 temperature and 9,408 energy comparisons. Maximum discrepancies are 1.1705433848874236e-6 K and 6.0294751352757e-8 on the registered gross-energy scale. Both primary and independent reports replay byte-for-byte on Python 3.12.14 and 3.11.16, with exit 0.

The [data-only version comparison](../../../../successors/radiative-transient-pv-v1.0.1/results/correction-comparison.json) checks 21,760 fields, 4,000 paired-subtraction fields and 32 night annotations without importing or rerunning either model. Fine-grid net AC changes by at most 9.313225746154785e-10 J. This supports a numerical correction to the diagnostic integration rather than a changed physical model or a new yield result.

Verification includes 26 core tests, eight external authored driver checks and 64 independent self-checks on both runtimes, plus a disjoint eight-arm adapter comparison. The original 20 native tests were rerun once; the unchanged original full-study/FND baseline was reused after checking its source bindings, rather than rerun. One new FND artifact and three tamper refusals pass. Ten source/input files were frozen before the first corrected matrix capture; all earlier first results and original 34 source/evidence file hashes, sizes and mtimes remain preserved.

Physical calibration, independent observations, annual gains, coating feasibility and operating authority remain unestablished. Numerical agreement cannot close those boundaries. Gitless source-export execution remains pending under Storage Guard: 5.4 GiB free against its 30 GiB reserve. This correction created no environment, dependency, hardware action, commit or publication.
