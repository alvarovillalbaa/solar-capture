"""Create the first bounded proposal archive with the installed solver."""

import argparse
import gzip

import numpy
import scipy
from run_ablation import ARCHIVE, OUT, admit, affected, bind, claim, days, digest, encoded, evaluate, need
from propose import proposal


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    args = parser.parse_args()
    plan, parent, context, method = bind()
    versions = {"scipy": scipy.__version__, "numpy": numpy.__version__}
    need(all(versions[k] == parent["proposal_solver"][k] for k in versions), "same installed solver versions")
    marker = admit(method, args.freeze_sha256)
    OUT.mkdir()
    claim(OUT / "first-attempt.json", marker)
    ramp, _, compact, clipping, *_ = context
    trials = []
    for case, raw, ratings, *_ in affected(plan, context, days(ramp, compact, clipping)):
        result = proposal(parent, case, raw, ratings)
        trials.append(result)
        print(*case, result["status"], flush=True)
    need(len(trials) == sum(plan["expected_exclusions"].values()) * len(plan["arms"]), "complete proposal denominator")
    captured = {"study": plan["study"], "solver_versions": versions, "cases": trials}
    archive = gzip.compress(encoded(captured), mtime=0)
    need(len(archive) <= plan["proposal_archive_limit_bytes"], "bounded first proposal archive")
    with ARCHIVE.open("xb") as file:
        file.write(archive)
    outcome = OUT / "study.json"
    claim(outcome, evaluate(plan, parent, context, captured, marker))
    print(digest(ARCHIVE), digest(outcome))


if __name__ == "__main__":
    main()
