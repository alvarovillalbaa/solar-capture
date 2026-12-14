"""Generate proposals with the existing SciPy solver and stream their exact adjudication."""

import argparse
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from itertools import islice
import gzip

import numpy
import scipy

from run_capped import ARCHIVE, OUT, admit, bind, claim, clipped, compute, days, digest, encoded, need, previous
from propose import proposal


def ordered_proposals(pool, plan, candidates, ratings, workers):
    pending = deque(pool.submit(proposal, plan, key, raw, ratings)
                    for key, raw, _, _ in islice(candidates, workers * 2))
    while pending:
        completed = pending.popleft().result()
        next_case = next(candidates, None)
        if next_case is not None:
            key, raw, _, _ = next_case
            pending.append(pool.submit(proposal, plan, key, raw, ratings))
        yield completed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    plan, inputs, freeze = bind()
    marker = admit(freeze, args.freeze_sha256)
    versions = plan["proposal_solver"]
    need(versions["numpy"] == numpy.__version__ and versions["scipy"] == scipy.__version__, "existing proposal runtime")
    need(1 <= args.workers <= plan["maximum_proposal_workers"], "registered worker limit")
    OUT.mkdir()
    claim(OUT / "first-attempt.json", marker)
    ramp, _, compact, clipping, stock, ratings, prior, _, _ = inputs
    observed = clipped(days(ramp, compact, clipping), ratings[0])
    candidates = previous.candidates(plan, observed, stock, prior, ratings)
    expected = sum(plan["expected_nonfull_runs_by_efficiency"].values())
    count = 0
    with ARCHIVE.open("xb") as output, gzip.GzipFile(filename="", fileobj=output, mode="wb", mtime=0) as archive:
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            for count, item in enumerate(ordered_proposals(pool, plan, candidates, ratings, args.workers), 1):
                archive.write(encoded(item))
                need(output.tell() <= plan["proposal_archive_limit_bytes"], "bounded compressed proposal capture")
                if count % 12 == 0 or item["status"] != "PROPOSED":
                    print(f"{count}/{expected}", *item["case"], item["status"], flush=True)
    need(count == expected and ARCHIVE.stat().st_size <= plan["proposal_archive_limit_bytes"], "complete bounded archive")
    claim(OUT / "study.json", compute(plan, inputs, marker))
    print(digest(ARCHIVE), digest(OUT / "study.json"))


if __name__ == "__main__":
    main()
