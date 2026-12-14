"""Capture minimum-discharge LP proposals in the existing SciPy environment."""

import argparse
from math import floor
import gzip

import numpy
import scipy
from scipy.optimize import linprog
from scipy.sparse import coo_matrix

from run_directional import ARCHIVE, OUT, admit, bind, claim, compute, constraints, days, digest, encoded, need, runs


def propose(solver, case, raw, cap, step, target):
    row_indices, columns, coefficients, right = [], [], [], []
    for row_id, (terms, rhs) in enumerate(constraints(raw, step, case[2])):
        right.append(rhs/1000)
        for column, value in terms:
            row_indices.append(row_id)
            columns.append(column)
            coefficients.append(value)
    n = len(raw)
    matrix = coo_matrix((coefficients, (row_indices, columns)), shape=(len(right), 2*n)).tocsr()
    objective = numpy.r_[numpy.zeros(n), numpy.ones(n)]
    equality = coo_matrix((numpy.ones(n), (numpy.zeros(n, dtype=int), numpy.arange(n))), shape=(1, 2*n)).tocsr()
    config = solver["proposal_solver"]
    result = {"case": case, "status": "FAILED", "attempts": []}
    for method in config["methods"]:
        trial = linprog(objective, A_ub=matrix, b_ub=right, A_eq=equality, b_eq=[target/1000],
                        bounds=(0, cap/1000), method=method, options={"time_limit": config["seconds_per_attempt"]})
        result["attempts"].append({"method": method, "status": int(trial.status), "iterations": int(trial.nit)})
        if trial.success:
            scale = solver["dual_denominator"]
            result.update(status="PROPOSED", export_microwatts=[floor(v*10**6) for v in trial.x[:n]],
                          dual_weights=[max(0, round(-v*scale)) for v in trial.ineqlin.marginals],
                          equality_weight=round(-trial.eqlin.marginals[0]*scale))
            break
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    args = cli.parse_args()
    plan, solver, context, method = bind()
    versions = {"scipy": scipy.__version__, "numpy": numpy.__version__}
    need(all(solver["proposal_solver"][k] == v for k, v in versions.items()), "same installed solver")
    marker = admit(method, args.freeze_sha256)
    OUT.mkdir()
    claim(OUT / "first-attempt.json", marker)
    ramp, _, compact, clipping, *_ = context
    cases = []
    for fields in runs(plan, context, days(ramp, compact, clipping)):
        captured = propose(solver, *fields)
        print(*captured["case"], captured["status"], flush=True)
        cases.append(captured)
    proposals = {"study": plan["study"], "solver_versions": versions, "cases": cases}
    payload = gzip.compress(encoded(proposals), mtime=0)
    need(len(payload) <= plan["proposal_archive_limit_bytes"], "bounded first proposal capture")
    with ARCHIVE.open("xb") as out:
        out.write(payload)
    outcome = OUT / "study.json"
    claim(outcome, compute(plan, solver, context, proposals, marker))
    print(digest(ARCHIVE), digest(outcome))


if __name__ == "__main__":
    main()
