# Pilot and freeze decision

Last updated: 2026-10-31

The pilot ran all 12 factorial designs on three separate invented seven-day
2020 windows (36 scheduled computations). Annual outcomes are deliberately
absent for short windows; this is not an annual sample or a measured validation
dataset. It checks execution cost, numerical support, temperature response and
failure retention before outcomes in the final matrix exist.

The retained ledger is `results/pilot/study.json`; `resources.json` preserves
runtime, zero calls and zero purchased spend. All 36 executed short traces are
incomplete for annual scoring, as expected. The pilot and analytic tests make
the calculation feasible locally without installation. The final nine generated
site-years cover the source's three-by-three shape but do not give empirical
statistical power. There is no powered physical-performance hypothesis test.

The protocol registers 12 designs, four development and five holdout site-years,
eight weather/operation stresses and two correlated parameter corners. No
refinement or data-dependent stopping is allowed. The pilot does not select
the winning intervention. Code, recipe, configs and protocol will be committed
and hashed before final analysis; freeze evidence retains that Git revision
and UTC time. Replay is not a new sample.
