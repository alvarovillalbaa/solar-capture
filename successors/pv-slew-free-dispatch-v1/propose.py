"""Capture floating proposals using the pre-existing SciPy installation."""

import argparse
from fractions import Fraction as Q
import gzip
import math

import numpy as np
import scipy
from scipy.optimize import linprog
from scipy.sparse import coo_matrix

from certificates import box, rows
from run_dispatch import OUT, bind, candidates, claim, compute, days, digest, encoded, marker, need


def proposal(plan, key, raw, ratings):
    row_ids,columns,coefficients,right = [],[],[],[]
    for k,(terms,rhs) in enumerate(rows(raw,ratings,Q(key[2]))):
        right.append(rhs/1000)
        for j,weight in terms:
            row_ids.append(k)
            columns.append(j)
            coefficients.append(weight)
    n = len(raw)
    matrix = coo_matrix((coefficients,(row_ids,columns)),shape=(len(right),2*n+1)).tocsr()
    bounds = [(l/1000,u/1000) for l,u in box(raw,ratings)]
    objective = np.zeros(2*n+1)
    objective[:n] = -1
    record = {"case":key,"status":"FAILED","attempts":[]}
    for method in plan["proposal_solver"]["methods"]:
        result = linprog(objective,A_ub=matrix,b_ub=right,bounds=bounds,method=method,
                         options={"time_limit":plan["proposal_solver"]["seconds_per_attempt"]})
        record["attempts"].append({"method":method,"status":int(result.status),"iterations":int(result.nit)})
        if result.success:
            factor = plan["dual_denominator"]
            record.update(status="PROPOSED",
                          export_microwatts=[math.floor(v*10**6) for v in result.x[:n]],
                          dual_integers=[max(0,round(-v*factor)) for v in result.ineqlin.marginals])
            break
    return record


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256",required=True)
    args = cli.parse_args()
    plan,ramp,_,compact,clipping,stock,ratings,prior,corrected,freeze = bind()
    solver = plan["proposal_solver"]
    need(solver["scipy"]==scipy.__version__ and solver["numpy"]==np.__version__,
         "same existing proposal-generator versions")
    claim_marker = marker(freeze,args.freeze_sha256)
    OUT.mkdir()
    claim(OUT/"first-attempt.json",claim_marker)
    cases = []
    for key,raw,_,_ in candidates(plan,days(ramp,compact,clipping),stock,prior,ratings):
        suggested = proposal(plan,key,raw,ratings)
        print(*key,suggested["status"],suggested["attempts"],flush=True)
        cases.append(suggested)
    suggestions = {"study":plan["study"],"solver_versions":{"scipy":scipy.__version__,"numpy":np.__version__},
                   "cases":cases}
    path = OUT/"proposals.json.gz"
    with path.open("xb") as out:
        out.write(gzip.compress(encoded(suggestions),mtime=0))
    result = compute(plan,days(ramp,compact,clipping),stock,ratings,prior,corrected,suggestions,claim_marker)
    claim(OUT/"study.json",result)
    print(digest(path),digest(OUT/"study.json"))


if __name__=="__main__":
    main()
