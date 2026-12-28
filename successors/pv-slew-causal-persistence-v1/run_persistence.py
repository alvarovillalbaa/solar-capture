"""Fit persistence margins in June and replay decisions using completed measurements."""

import argparse
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ROOT = OWNER.parent
PREVIOUS = HERE.with_name("pv-slew-finite-preview-v1.0.2")
RECEIPT = OWNER / "docs/results/2026/12-02/pv-slew-finite-preview-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("README.md", "protocol.json", "run_persistence.py", "audit_persistence.py", "tests/test_persistence.py")
LABELS = ("one_step", "descent")

sys.path.insert(0, str(PREVIOUS))
import run_preview as parent
from run_preview import add_path, claim, digest, encoded, load, need, runs


def descent_labels(availability, step):
    values = list(availability)
    for i in range(len(values) - 2, -1, -1):
        values[i] = min(values[i], values[i + 1] + step)
    return values


def residuals(tapes, label):
    for _, _, available, descent, _ in tapes:
        observed = available if label == "one_step" else descent
        yield from (max(0, lag - value) for lag, value in zip(available, observed[1:]) if lag > 0)


def fit(tapes, ranks):
    margins = {"zero": None, "raw_persistence": 0}
    sizes = {}
    for label in LABELS:
        errors = sorted(residuals(tapes, label))
        sizes[label] = len(errors)
        need(errors, "nonempty June calibration support")
        for rank in ranks:
            i = (rank * len(errors) + 999) // 1000 - 1
            margins[f"{label}/{rank}"] = errors[i]
    return margins, sizes


def dispatch(available, margin, step):
    """Issue a request before observing the next interval's availability."""
    incoming = iter(available)
    previous_available = previous_export = 0
    while True:
        target = 0 if margin is None else max(0, previous_available - margin)
        floor = max(0, previous_export - step)
        request = max(floor, min(target, previous_export + step))
        current = next(incoming, None)
        if current is None:
            return
        actual = min(request, current)
        yield target, request, actual, floor
        previous_available, previous_export = current, actual


def bind():
    plan = load(HERE / "protocol.json")
    need(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned finite-preview receipt")
    receipt = load(RECEIPT)
    need(receipt["status"] == receipt["independent_audit"]["status"] == "PASS"
         and receipt["byte_identical_replay"], "verified finite-preview predecessor")
    need(all(digest(ROOT / p) == h for p, h in receipt["files_sha256_from_research_root"].items()),
         "same predecessor export and evidence")
    prior_plan, cap, step, ramp, source, compact, clipping, _, _, _ = parent.bind()
    need(plan["cap_W"] == prior_plan["cap_W"] and plan["slew_W_per_min"] == prior_plan["slew_W_per_min"]
         and plan["native_seconds"] == prior_plan["native_seconds"], "same cap, ramp and cadence")
    dates = [plan["calibration_month"], *plan["evaluation_months"]]
    ranks = plan["calibration_ranks_per_mille"]
    need(dates == sorted(set(dates)) and ranks == sorted(set(ranks)) and all(0 < r <= 1000 for r in ranks),
         "ordered disjoint months and integer ranks")
    prior_path = PREVIOUS / "results/study.json"
    need(digest(prior_path) == receipt["study_sha256"], "pinned finite-preview study")
    freeze = {"study": plan["study"], "parent_receipt_sha256": plan["parent_receipt_sha256"],
              "files_sha256": {p: digest(HERE / p) for p in FILES}}
    return plan, cap, step, ramp, source, compact, clipping, load(prior_path), freeze


def make_tapes(source, cap, step, prior, labels):
    expected = iter(prior["runs"])
    symmetric = prior["energy_fields_by_horizon"].index("symmetric")
    for date, quarters in source:
        for start, raw in runs(quarters):
            reference = next(expected)
            available = tuple(min(p, cap) for p in raw)
            down = labels(available, step)
            perfect = 0
            previous = down[0]
            for bound in down:
                previous = min(bound, previous + step)
                perfect += previous
            need((date, start, len(available), sum(available), sum(down), perfect)
                 == (reference["date"], reference["start_quarter"], reference["bins"], reference["cap_mW_bins"],
                     reference["by_horizon_mW_bins"][-1][0], reference["by_horizon_mW_bins"][-1][symmetric]),
                 "same ordered tape and perfect-preview energies")
            yield date, start, available, down, perfect
    need(next(expected, None) is None, "every predecessor tape retained")


def ledger(available, down, path, step, state):
    fields = ("export_mW_bins", "requested_mW_bins", "positive_lag_bins", "one_step_target_misses",
              "descent_target_misses", "clipped_bins", "downward_violations", "ramp_floor_deficit_mW_bins",
              "max_downward_excess_mW")
    totals = dict.fromkeys(fields, 0)
    previous_available = previous_export = 0
    flattened = []
    for p, b, values in zip(available, down, path, strict=True):
        target, request, actual, floor = values
        need(0 <= actual <= p and floor <= request <= previous_export + step
             and floor == max(0, previous_export - step) and actual == min(request, p),
             "ramp-constrained request and availability-clipped realization")
        deficit = max(0, floor - actual)
        totals["export_mW_bins"] += actual
        totals["requested_mW_bins"] += request
        totals["positive_lag_bins"] += previous_available > 0
        totals["one_step_target_misses"] += target > p
        totals["descent_target_misses"] += target > b
        totals["clipped_bins"] += actual < request
        totals["downward_violations"] += deficit > 0
        totals["ramp_floor_deficit_mW_bins"] += deficit
        totals["max_downward_excess_mW"] = max(totals["max_downward_excess_mW"], deficit)
        flattened.extend((target, request, actual))
        previous_available, previous_export = p, actual
    add_path(state, flattened)
    return totals


def summarize(rows, cases):
    policies = {}
    for name in cases:
        records = [row["policies"][name] for row in rows]
        policies[name] = {field: (max if field == "max_downward_excess_mW" else sum)(r[field] for r in records)
                          for field in records[0]}
        policies[name]["runs_with_downward_violations"] = sum(r["downward_violations"] > 0 for r in records)
    return {"runs": len(rows), "dates": len({r["date"] for r in rows}),
            "bins": sum(r["bins"] for r in rows), "perfect_mW_bins": sum(r["perfect_mW_bins"] for r in rows),
            "policies": policies}


def evaluate(plan, cap, step, source, prior, marker, labels=descent_labels, fit_margins=fit, decisions=dispatch):
    months = (plan["calibration_month"], *plan["evaluation_months"])
    cohort = {month: [] for month in months}
    for tape in make_tapes(source, cap, step, prior, labels):
        cohort[tape[0][:7]].append(tape)
    need(all(cohort.values()), "all calibration and evaluation months represented")
    margins, sizes = fit_margins(cohort[months[0]], plan["calibration_ranks_per_mille"])
    traces = {case: sha256() for case in margins}
    rows = []
    for date, start, available, down, perfect in (tape for month in months for tape in cohort[month]):
        policies = {}
        header = f"{date}|{start}|{len(available)}\n".encode("ascii")
        for name, margin in margins.items():
            state = traces[name]
            state.update(header)
            result = ledger(available, down, decisions(available, margin, step), step, state)
            need(result["downward_violations"] or result["export_mW_bins"] <= perfect,
                 "ramp-feasible export bounded by perfect preview")
            policies[name] = result
        rows.append({"date": date, "start_quarter": start, "bins": len(available),
                     "perfect_mW_bins": perfect, "policies": policies})
    periods = {month: summarize([r for r in rows if r["date"].startswith(month)], margins) for month in months}
    periods["evaluation"] = summarize([r for r in rows if r["date"][:7] in plan["evaluation_months"]], margins)
    june = periods[months[0]]["policies"]
    for label in LABELS:
        for rank in plan["calibration_ranks_per_mille"]:
            record = june[f"{label}/{rank}"]
            n = sizes[label]
            need(record["positive_lag_bins"] == n and (n - record[f"{label}_target_misses"]) * 1000 >= n * rank,
                 "June empirical target coverage at fixed rank")
    need(periods["evaluation"]["policies"]["zero"]["export_mW_bins"] == 0
         and periods["evaluation"]["policies"]["zero"]["downward_violations"] == 0, "zero-export control")
    return {**marker, "step_mW": step, "native_seconds": plan["native_seconds"],
            "calibration_month": months[0], "evaluation_months": list(months[1:]),
            "calibration_sizes": sizes, "margins_mW": margins, "periods": periods, "runs": rows,
            "trace_fields": ["target_mW", "request_mW", "realized_mW"],
            "ordered_sha256": {name: state.hexdigest() for name, state in traces.items()}}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan, cap, step, ramp, source, compact, clipping, prior, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh causal-persistence study")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    need(digest(FREEZE) == args.freeze_sha256 and load(FREEZE) == freeze, "pinned causal-persistence method")
    marker = {"study": freeze["study"], "freeze_sha256": args.freeze_sha256, "exclusive_first_capture": True}
    result_path = OUT / "study.json"
    first = OUT / "first-attempt.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
    else:
        need(load(first) == marker and digest(result_path) == args.study_sha256, "pinned causal-persistence capture")
    if args.action == "audit":
        from audit_persistence import audit
        result = audit(plan, cap, step, source, compact, clipping, prior, marker, result_path, evaluate)
        print(encoded(result).decode(), end="")
        return
    observed = parent.parent.days(ramp, compact, clipping)
    result = evaluate(plan, cap, step, observed, prior, marker)
    if args.action == "capture":
        claim(result_path, result)
    else:
        need(result_path.read_bytes() == encoded(result), "byte-identical causal-persistence replay")
    print(digest(result_path))


if __name__ == "__main__":
    main()
