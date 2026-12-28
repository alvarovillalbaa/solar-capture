"""Replay robust export decisions with bounded exact preview."""

import argparse
from collections import Counter, deque
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pv-export-slew-v1")
FAILED = HERE.with_name("pv-slew-finite-preview-v1")
FAILED_RECONCILIATION = HERE.with_name("pv-slew-finite-preview-v1.0.1")
RECEIPT = OWNER / "docs/results/2026/11-28/pv-export-slew-verification.json"
EXPORT = PARENT / "results/export-manifest.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("README.md", "protocol.json", "run_preview.py", "audit_preview.py", "tests/test_preview.py")
TARGETS = (90, 95, 99, 100)

sys.path.insert(0, str(PARENT))
import run_slew as parent
from run_slew import add_path, claim, digest, encoded, load, need, runs


def decisions(availability, length, step, horizon):
    """Consume only the values in the current information window."""
    incoming = iter(availability)
    window = deque()
    right = -1
    symmetric = None
    hidden_bound = (horizon + 1) * step
    for i in range(length):
        while window and window[0][0] < i:
            window.popleft()
        limit = min(i + horizon, length - 1)
        while right < limit:
            right += 1
            available = next(incoming)
            bound = available + right * step
            while window and window[-1][1] >= bound:
                window.pop()
            window.append((right, bound))
        down = window[0][1] - i * step
        if limit < length - 1:
            down = min(down, hidden_bound)
        symmetric = down if symmetric is None else min(down, symmetric + step)
        yield down, symmetric


def upward(availability, step):
    values = [availability[0]]
    for current in availability[1:]:
        values.append(min(current, values[-1] + step))
    return values


def forecast_paths(ceiling, step, last):
    yield upward(ceiling, step)
    for horizon in range(last + 1):
        yield tuple(zip(*decisions(ceiling, len(ceiling), step, horizon), strict=True))


def bind():
    plan = load(HERE / "protocol.json")
    failure = FAILED / "results/failure.json"
    need(digest(failure) == plan["first_failure_sha256"], "pinned first audit failure")
    previous = load(failure)
    old_freeze = FAILED / "freeze.json"
    old_capture = FAILED / "results/study.json"
    need(digest(old_freeze) == previous["freeze_sha256"] and digest(old_capture) == previous["study_sha256"],
         "pinned first finite-preview method and capture")
    need(all(digest(FAILED / p) == h for p, h in load(old_freeze)["files_sha256"].items()),
         "unchanged first finite-preview method")
    old_result = load(old_capture)
    old_marker = load(FAILED / "results/first-attempt.json")
    need(old_marker == {"study": previous["study"], "freeze_sha256": previous["freeze_sha256"],
                        "exclusive_first_capture": True}, "retained first finite-preview attempt")
    second_failure = FAILED_RECONCILIATION / "results/failure.json"
    need(digest(second_failure) == plan["reconciliation_failure_sha256"], "pinned reconciliation failure")
    second = load(second_failure)
    second_freeze = FAILED_RECONCILIATION / "freeze.json"
    need(second["first_capture_sha256"] == previous["study_sha256"]
         and digest(second_freeze) == second["freeze_sha256"]
         and digest(FAILED_RECONCILIATION / "results/first-attempt.json") == second["first_attempt_sha256"]
         and not (FAILED_RECONCILIATION / "results/study.json").exists(), "same stopped reconciliation attempt")
    need(all(digest(FAILED_RECONCILIATION / p) == h for p, h in load(second_freeze)["files_sha256"].items()),
         "unchanged reconciliation method")
    need(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned predecessor receipt")
    receipt = load(RECEIPT)
    need(receipt["status"] == "PASS" and receipt["checks"]["independent_audit"]["status"] == "PASS",
         "verified predecessor")
    need(digest(EXPORT) == receipt["files_sha256"][str(EXPORT.relative_to(OWNER))], "pinned predecessor export")
    manifest = load(EXPORT)["files_sha256"]
    need(all(digest(OWNER / p) == h for p, h in manifest.items()), "unchanged predecessor export files")
    study = load(PARENT / "results/study.json")
    prior_plan, ramp, source, compact, clipping, _ = parent.bind()
    cap = plan["cap_W"] * 1000
    step, residual = divmod(plan["slew_W_per_min"] * 1000 * plan["native_seconds"], 60)
    need(residual == 0 and step > 0 and cap > 0 and plan["native_seconds"] == prior_plan["native_seconds"],
         "positive integer cap and step at the predecessor's native cadence")
    freeze = {"study": plan["study"], "parent_receipt_sha256": plan["parent_receipt_sha256"],
              "parent_export_sha256": digest(EXPORT),
              "first_failure_sha256": plan["first_failure_sha256"],
              "reconciliation_failure_sha256": plan["reconciliation_failure_sha256"],
              "files_sha256": {p: digest(HERE / p) for p in FILES}}
    return plan, cap, step, ramp, source, compact, clipping, study, old_result, freeze


def summarize(rows, last):
    directions = {}
    for i, name in enumerate(("downward_only", "symmetric")):
        totals = [sum(row["by_horizon_mW_bins"][h][i] for row in rows) for h in range(last + 1)]
        exact = Counter(next(h for h, row in enumerate(run["by_horizon_mW_bins"])
                             if row[i] == run["by_horizon_mW_bins"][-1][i]) for run in rows)
        directions[name] = {
            "by_horizon_mW_bins": totals,
            "first_horizon_at_percent": {str(p): next(h for h, e in enumerate(totals)
                                                     if 100 * e >= p * totals[-1]) for p in TARGETS},
            "runs_by_first_exact_horizon": dict(sorted(exact.items())),
        }
    return directions


def evaluate(plan, cap, step, source, prior, marker, compute=forecast_paths):
    last = (cap - 1) // step
    rows = []
    upward_digest = sha256()
    traces = [(sha256(), sha256()) for _ in range(last + 1)]
    key = parent.name((plan["cap_W"], plan["slew_W_per_min"], plan["native_seconds"]))
    source_days = []
    for day, quarters in source:
        energy = [0, 0, 0]
        run_count = 0
        for start, raw in runs(quarters):
            ceiling = tuple(min(p, cap) for p in raw)
            header = f"{day}|{start}|{len(ceiling)}\n".encode("ascii")
            paths = iter(compute(ceiling, step, last))
            up = next(paths)
            upward_digest.update(header)
            add_path(upward_digest, up)
            totals = []
            for digests, (down, symmetric) in zip(traces, paths, strict=True):
                for state, path in zip(digests, (down, symmetric), strict=True):
                    state.update(header)
                    add_path(state, path)
                totals.append([sum(down), sum(symmetric)])
            capped, upward_sum = sum(ceiling), sum(up)
            need(capped >= upward_sum >= totals[-1][1] and all(d >= s for d, s in totals)
                 and all(a <= b and c <= d for (a, c), (b, d) in zip(totals, totals[1:])),
                 "nested preview energy and directional limits")
            energy[0] += capped
            energy[1] += upward_sum
            energy[2] += totals[-1][1]
            run_count += 1
            rows.append({"date": day, "start_quarter": start, "bins": len(ceiling), "cap_mW_bins": capped,
                         "upward_mW_bins": upward_sum, "by_horizon_mW_bins": totals})
        observed = prior["dates"][day]
        need(energy == observed["energy_mW_bins"][key] and run_count == observed["runs"],
             "daily predecessor controls")
        source_days.append(day)
    bins = sum(row["bins"] for row in rows)
    need(source_days == sorted(prior["dates"]) and bins == prior["total_native_bins"]
         and len(rows) == prior["periods"]["summer"]["contiguous_runs"], "exact predecessor support")
    control = prior["ordered_sha256"][key]
    need(upward_digest.hexdigest() == control["upward_only"]
         and traces[-1][1].hexdigest() == control["symmetric"], "exact predecessor ordered export")
    return {
        **marker, "step_mW": step, "native_seconds": plan["native_seconds"], "total_bins": bins,
        "energy_fields_by_horizon": ["downward_only", "symmetric"],
        "cap_mW_bins": sum(row["cap_mW_bins"] for row in rows),
        "upward_mW_bins": sum(row["upward_mW_bins"] for row in rows),
        "universal_exact_horizon": last,
        "directions": summarize(rows, last), "runs": rows,
        "ordered_upward_sha256": upward_digest.hexdigest(),
        "ordered_sha256_by_horizon": [[d.hexdigest(), s.hexdigest()] for d, s in traces],
    }


def reconcile(result, first):
    rebound = {**first, "study": result["study"], "freeze_sha256": result["freeze_sha256"]}
    need(json.loads(encoded(result)) == rebound, "identical first capture apart from method identity")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan, cap, step, ramp, source, compact, clipping, prior, old_result, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh finite-preview study")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    need(digest(FREEZE) == args.freeze_sha256 and load(FREEZE) == freeze, "pinned finite-preview method")
    marker = {"study": freeze["study"], "freeze_sha256": args.freeze_sha256, "exclusive_first_capture": True}
    path = OUT / "study.json"
    first = OUT / "first-attempt.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
    else:
        need(load(first) == marker and digest(path) == args.study_sha256, "pinned finite-preview capture")
    if args.action == "audit":
        from audit_preview import audit
        reconcile(load(path), old_result)
        print(encoded(audit(plan, cap, step, source, compact, clipping, prior, marker, path, evaluate)).decode(), end="")
        return
    result = evaluate(plan, cap, step, parent.days(ramp, compact, clipping), prior, marker)
    reconcile(result, old_result)
    if args.action == "capture":
        claim(path, result)
    else:
        need(path.read_bytes() == encoded(result), "byte-identical finite-preview replay")
    print(digest(path))


if __name__ == "__main__":
    main()
