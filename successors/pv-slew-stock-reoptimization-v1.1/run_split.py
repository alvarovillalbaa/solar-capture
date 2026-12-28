"""Verify split feasibility and retain the strongest joint capacity certificate."""

import argparse
from fractions import Fraction as Q
import gzip
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PRIOR = HERE.with_name("pv-slew-stock-reoptimization-v1")
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
sys.path.insert(0, str(PRIOR))
import run_reopt as joint
from run_reopt import FLOORS, WH, claim, digest, encoded, greatest, load, need, stock_cut, target
from audit_reopt import cuts, literal_dual
from audit_lossy_stock import close
from run_stock import cones


def decompress(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def bind():
    plan = load(HERE / "protocol.json")
    p, inputs, base, upper, first = joint.bind()
    need(all(digest(PRIOR / name) == pin for name, pin in plan["prior_files_sha256"].items())
         and load(PRIOR / "freeze.json") == first
         and load(PRIOR / "results/first-attempt.json")["freeze_sha256"] == digest(PRIOR / "freeze.json"),
         "pinned first joint attempt and failure")
    a, b, failed = (decompress(PRIOR / f"results/proposal-round-{i}.json.gz") for i in (1, 2, 3))
    need(a["solver_status"] == b["solver_status"] == 0 and failed["solver_status"] == 1
         and "Time limit" in failed["message"], "two completed proposals and the retained timeout")
    method = {"study": plan["study"], "parent_receipt_sha256": first["parent_receipt_sha256"],
              "prior_files_sha256": plan["prior_files_sha256"],
              "prior_method_files_sha256": first["files_sha256"],
              "files_sha256": {f: digest(HERE/f) for f in ("protocol.json", "README.md", "run_split.py")}}
    return p | plan, inputs, base, upper, [a, b], failed, method


class Analysis:
    def __init__(self, plan, inputs, base, upper, existing, literal=False):
        self.plan, self.inputs, self.base, self.upper = plan, inputs, base, upper
        self.cap, self.ramp, self.power = inputs[6][:3]
        self.eta = inputs[-1]
        self.quantum = plan["export_integer_scale_per_mW"]
        self.literal = literal
        self.raw = joint.measured(inputs, literal=literal)
        self.baseline = {(r["date"], r["start_quarter"]): r for r in base["rows"]}
        self.rows = {k: r["ratings"]["inherited"] for k, r in self.baseline.items()}
        self.energy = {k: target(plan, r, self.raw[k], self.cap) for k, r in self.baseline.items()}
        self.paths = {}
        self.lower = Q(0)
        for proposal in existing:
            keys = [tuple(k) for k in proposal["selected"]]
            floor = {k: self.energy[k][1] for k in keys}
            weight, unit = proposal["dual_integers"], plan["dual_integer_scale"]
            if literal:
                bound = literal_dual(self.raw, keys, floor, weight, unit,
                                     self.cap, self.ramp, self.power, self.eta, upper)
            else:
                deck = [(k, self.raw[k], floor[k]) for k in keys]
                bound = joint.lower_bound(deck, inputs[6], self.eta, upper, weight, unit)
            self.lower = max(self.lower, bound)
            self.install(proposal["selected"], proposal["export_microwatts"])
        self.initial_capacity = joint.summary(self.rows)[0]
        need(0 <= self.lower <= self.initial_capacity <= upper, "certified joint starting bracket")

    def checked(self, k, path):
        q = self.quantum
        g = self.raw[k]
        limits = [max(0, min(self.cap*q, (v+self.power)*q, e)) for v, e in zip(g, path, strict=True)]
        export = (cones if self.literal else greatest)(limits, self.ramp*q)[1]
        need(all(0 <= x <= self.cap*q for x in export) and all(abs(x-y) <= self.ramp*q for x, y in zip(export, export[1:])),
             "literal export cap and both ramp directions")
        energy = Q(sum(export), q)
        if energy < self.energy[k][1]:
            return None
        gaps = [v*q-e for v, e in zip(g, export, strict=True)]
        need(min(gaps) >= -self.power*q, "exact discharge rating")
        m, inc, scale = cuts(gaps, q, self.eta, self.power)
        if m[-1] < 0:
            return None
        card = (dict(zip(FLOORS, m[:3], strict=True)) if self.literal else
                stock_cut(gaps, q, self.eta, Q(self.power, 1000)))
        return card, inc, scale, (self.energy[k][0]-energy)/WH

    def install(self, keys, paths):
        rows = self.rows.copy()
        changed = {}
        for key, path in zip(keys, paths, strict=True):
            k = tuple(key)
            proof = self.checked(k, path)
            need(proof is not None, "viable jointly proposed path")
            rows[k], *changed[k] = proof
        if joint.summary(rows)[0] < joint.summary(self.rows)[0]:
            self.rows = rows
            self.paths.update(changed)

    def fits(self, row, capacity, opening):
        origin, headroom, depth = (Q(row[f]) for f in FLOORS)
        return origin <= opening and headroom <= capacity-opening and depth <= capacity

    def missing(self, capacity, opening):
        return sorted(k for k, row in self.rows.items() if not self.fits(row, capacity, opening))

    def incorporate(self, trial, records):
        capacity, opening = trial
        missing = self.missing(capacity, opening)
        need([tuple(r["case"]) for r in records] == missing, "only unrepaired boundary failures enter the split solver")
        previous_rows, previous_paths = self.rows.copy(), self.paths.copy()
        previous_capacity = joint.summary(previous_rows)[0]
        retained = 0
        for k, record in zip(missing, records, strict=True):
            if record["solver_status"] == 0:
                proof = self.checked(k, record["export_microwatts"])
                if proof is not None and self.fits(proof[0], capacity, opening):
                    self.rows[k], *self.paths[k] = proof
                    retained += 1
        possible, common, binding = joint.summary(self.rows)
        if possible > previous_capacity:
            self.rows, self.paths = previous_rows, previous_paths
            possible, common, binding = joint.summary(self.rows)
            retained = 0
        need(self.lower <= possible, "ordered capacity enclosure")
        return {"optimizations_attempted": len(missing), "new_paths_retained": retained,
                "candidate_capacity_Wh": capacity, "candidate_opening_Wh": opening,
                "solver_successes": sum(r["solver_status"] == 0 for r in records),
                "candidate_feasible": not self.missing(capacity, opening),
                "supported_capacity_Wh": possible, "opening_interval_Wh": common, "binding_runs": binding}

    def result(self, mark, rounds, failed):
        upper, common, binders = joint.summary(self.rows)
        deficits = [max(Q(0), signed) for _, _, signed in self.paths.values()]
        return mark | {"minimum_capacity_Wh": [self.lower, upper], "common_opening_interval_Wh": common,
                       "binding_witness_runs": binders, "reoptimized_runs": sorted(self.paths),
                       "after_joint_attempts_Wh": self.initial_capacity, "frozen_capacity_Wh": self.upper,
                       "AC_converter_W": Q(self.power, 1000), "round_trip_efficiency": self.eta,
                       "stock_boundary": "AC_deliverable", "runs": len(self.rows),
                       "maximum_run_shortfall_Wh": max(deficits, default=Q(0)),
                       "sum_positive_shortfalls_Wh": sum(deficits, Q(0)),
                       "retained_joint_failure": failed, "split_trials": rounds}

    def close_all(self, result):
        capacity = result["minimum_capacity_Wh"][1]
        steps = runs = 0
        for k, _, den, gaps, loss in joint.fixed.profiles(self.inputs, independently=True):
            expected = sum(min(self.cap, g) for g in self.raw[k])-loss*WH
            need(expected == self.energy[k][0] and min(gaps) >= -self.power*den, "retained trace identity")
            if k in self.paths:
                inc, scale, _ = self.paths[k]
            else:
                m, inc, scale = cuts(gaps, den, self.eta, self.power)
                need(m[-1] >= 0 and m[:3] == [Q(self.rows[k][f]) for f in FLOORS], "literal unchanged stock cuts")
            for opening in result["common_opening_interval_Wh"]:
                close(inc, scale, opening, capacity)
            steps += 2*len(inc)
            runs += 1
        need(runs == result["runs"] == 100, "full physical closing roster")
        return steps


def suggest(analysis, k, capacity, opening):
    import math
    import numpy as np
    import scipy
    from scipy.optimize import linprog
    from scipy.sparse import coo_matrix

    plan = analysis.plan
    need(scipy.__version__ == plan["proposal_solver"]["scipy"] and np.__version__ == plan["proposal_solver"]["numpy"],
         "existing registered solver")
    raw = analysis.raw[k]
    guard = Q(plan["proposal_rounding_reserve_Wh_per_run"])*WH
    deck = [(k, raw, analysis.energy[k][1]+guard)]
    cap, ramp, p = analysis.cap, analysis.ramp, analysis.power
    box = joint.box(deck, cap, p, capacity)
    rows, cols, coeff, rhs = [], [], [], []
    for r, (terms, bound) in enumerate(joint.system(deck, cap, ramp, p, analysis.eta)):
        rhs.append(float(bound/1000))
        for j, v in terms:
            rows.append(r)
            cols.append(j)
            coeff.append(v)
    matrix = coo_matrix((coeff, (rows, cols)), shape=(len(rhs), len(box))).tocsr()
    bounds = [(0, float(Q(x, 1000))) for x in box]
    bounds[:2] = [(float(s*WH/1000),)*2 for s in (opening, capacity)]
    solved = linprog(np.zeros(len(box)), A_ub=matrix, b_ub=rhs, bounds=bounds,
                     method=plan["proposal_method"], options={"time_limit": plan["proposal_seconds_per_run"]})
    record = {"case": k, "solver_status": int(solved.status), "iterations": int(solved.nit), "message": str(solved.message)}
    if solved.success:
        record["export_microwatts"] = [math.floor(v*analysis.quantum*1000)-1 for v in solved.x[2:2+len(raw)]]
    return record


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    cli.add_argument("--proposal-sha256")
    args = cli.parse_args()
    plan, inputs, base, upper, previous, failed, method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh split feasibility study")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(load(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned split method")
    mark = {"study": plan["study"], "freeze_sha256": args.freeze_sha256}
    path, first, proposals = (OUT / f for f in ("study.json", "first-attempt.json", "proposals.json.gz"))
    if args.action == "capture":
        OUT.mkdir()
        claim(first, mark)
        capture = []
    else:
        need(load(first) == mark and digest(path) == args.study_sha256 and digest(proposals) == args.proposal_sha256,
             "pinned first split result and proposals")
        capture = decompress(proposals)
    analysis = Analysis(plan, inputs, base, upper, previous, literal=args.action == "audit")
    rounds = []
    trials = [tuple(map(Q, trial)) for trial in plan["capacity_and_opening_Wh"]]
    for i, t in enumerate(trials):
        if args.action == "capture":
            records = []
            for k in analysis.missing(*t):
                record = suggest(analysis, k, *t)
                records.append(record)
                print(i+1, k, record["solver_status"], flush=True)
            capture.append(records)
            with (OUT / f"trial-{i+1}.json.gz").open("xb") as writer:
                writer.write(gzip.compress(encoded(records), mtime=0))
        else:
            records = capture[i]
        rounds.append(analysis.incorporate(t, records))
    result = analysis.result(mark, rounds, failed)
    if args.action == "capture":
        with proposals.open("xb") as writer:
            writer.write(gzip.compress(encoded(capture), mtime=0))
        claim(path, result)
        print(digest(proposals), digest(path))
    else:
        need(len(capture) == len(trials) and path.read_bytes() == encoded(result), "same audited capacity enclosure")
        if args.action == "replay":
            print(args.study_sha256)
        else:
            print(encoded({"status": "PASS", "study_sha256": args.study_sha256, "runs_checked": result["runs"],
                           "minimum_capacity_Wh": result["minimum_capacity_Wh"], "first_joint_dual_bounds_checked": 2,
                           "closing_stock_steps_checked": analysis.close_all(result)}).decode(), end="")


if __name__ == "__main__":
    main()
