"""Use the existing numerical solver to propose revised export paths and multipliers."""

import argparse
from fractions import Fraction as Q
import gzip
import math

import numpy as np
import scipy
from scipy.optimize import linprog
from scipy.sparse import coo_matrix

from run_reopt import (OUT, WH, adjudicate, bind, box, claim, compute, digest, encoded,
                       marker, measured, need, system, target, variables)


def optimize(plan, deck, ratings, eta, upper):
    a, b, d = ratings[:3]
    guard = Q(plan["proposal_rounding_reserve_Wh_per_run"])*WH
    guarded = [(name, raw, floor+guard) for name, raw, floor in deck]
    coords = box(deck, a, d, upper)
    rows, cols, coeff, rhs = [], [], [], []
    for r, (terms, bound) in enumerate(system(guarded, a, b, d, eta)):
        rhs.append(float(bound/1000))
        for j, v in terms:
            rows.append(r)
            cols.append(j)
            coeff.append(v)
    matrix = coo_matrix((coeff, (rows, cols)), shape=(len(rhs), len(coords))).tocsr()
    obj = np.zeros(len(coords))
    obj[1] = 1
    solver = plan["proposal_solver"]
    result = linprog(obj, A_ub=matrix, b_ub=rhs, bounds=[(0, float(Q(x, 1000))) for x in coords],
                     method=solver["method"], options={"time_limit": plan["solver_time_limit_s"]})
    record = {"selected": [name for name, _, _ in deck], "solver_status": int(result.status),
              "iterations": int(result.nit), "message": str(result.message)}
    if result.success:
        grid = plan["export_integer_scale_per_mW"]*1000
        scale = plan["dual_integer_scale"]
        record["export_microwatts"] = [[math.floor(v*grid)-1 for v in result.x[start:start+len(raw)]]
                                       for _, raw, _, start, _ in variables(deck)]
        record["dual_integers"] = [max(0, round(-v*scale)) for v in result.ineqlin.marginals]
    return record


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    args = cli.parse_args()
    plan, inputs, base, upper, freeze = bind()
    mark = marker(plan, freeze, args.freeze_sha256)
    solver = plan["proposal_solver"]
    need(scipy.__version__ == solver["scipy"] and np.__version__ == solver["numpy"],
         "registered existing numerical solver")
    OUT.mkdir()
    claim(OUT / "first-attempt.json", mark)
    raw = measured(inputs)
    rows = {(r["date"], r["start_quarter"]): r for r in base["rows"]}
    ratings, eta = inputs[6], inputs[-1]
    chosen = [max(rows, key=lambda k: Q(rows[k]["ratings"]["inherited"]["range_floor_Wh"]))]
    capture = {"study": plan["study"], "proposal_solver": solver, "proposals": []}
    for i in range(plan["candidate_rounds"]):
        deck = [(k, raw[k], target(plan, rows[k], raw[k], ratings[0])[1]) for k in sorted(chosen)]
        record = optimize(plan, deck, ratings, eta, upper)
        with (OUT / f"proposal-round-{i+1}.json.gz").open("xb") as file:
            file.write(gzip.compress(encoded(record), mtime=0))
        need(record["solver_status"] == 0, "registered solver did not return a proposal")
        capture["proposals"].append(record)
        result = adjudicate(plan, base, raw, ratings, eta, upper, record)
        a, b = result["lower_capacity_Wh"], result["witness_capacity_Wh"]
        print(f"Round {i+1} {sorted(chosen)} [{float(a):.9f}, {float(b):.9f}] Wh", flush=True)
        add = set(result["binding_witness_runs"])-set(chosen)
        if b-a <= Q(plan["capacity_bracket_goal_Wh"]) or not add:
            break
        chosen.extend(sorted(add))
    path = OUT / "proposals.json.gz"
    with path.open("xb") as file:
        file.write(gzip.compress(encoded(capture), mtime=0))
    result = compute(plan, inputs, base, upper, capture, mark)
    claim(OUT / "study.json", result)
    print(digest(path), digest(OUT / "study.json"), flush=True)


if __name__ == "__main__":
    main()
