"""Reproduce the PV rankings with whole calibration and evaluation days withheld."""

import argparse
from collections import Counter, defaultdict
from fractions import Fraction as Q
from itertools import combinations
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pv-lab-ranking-uncertainty-v1")
RECEIPT = OWNER / "docs/results/2026/12-02/pv-lab-ranking-uncertainty-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
COHORTS = ("all", "rectangular", "triangle_added")
FULL = "full"

sys.path.insert(0, str(PARENT))
import run_ranking as prior
from run_ranking import BOOK, card, digest, encoded, load, read_grid, records, require, save, screen
from triangle import gain_fit


def bind():
    plan = load(HERE / "protocol.json")
    receipt = load(RECEIPT)
    pin = plan["ranking_receipt_sha256"]
    require(pin == digest(RECEIPT) and receipt["exact_replay"] and
            receipt["status"] == receipt["independent_audit"]["status"] == "PASS", "pinned original August ranking")
    paths = receipt["files_sha256"] | {str(RECEIPT.relative_to(OWNER)): pin}
    for path, expected in paths.items():
        src = OWNER / path
        require(src.resolve() == src and src.is_relative_to(OWNER) and digest(src) == expected, "confined verified input")
    _, source, lab, power, sparse, method = prior.bind()
    before = PARENT / "results/study.json"
    require(digest(before) == receipt["study_sha256"] and digest(prior.FREEZE) == receipt["freeze_sha256"]
            and load(prior.FREEZE) == method, "same audited August comparison")
    files = ("protocol.json", "README.md", "run_calendar.py", "audit_calendar.py")
    study = {"study": plan["study"], "source_sha256": paths,
             "files_sha256": {name: digest(HERE / name) for name in files}}
    return source, lab, power, sparse, load(before), study


def calendar(points):
    dates = defaultdict(list)
    for address, stamp, role, y, predicted in points:
        dates[stamp.date().isoformat()].append((address, role, y, predicted))
    return dict(sorted(dates.items()))


def score_card(total, count, names):
    if not count:
        return {"rows": 0, "MAE_W": {}, "leaders": []}
    scores = {model: x/count for model, x in zip(names, total, strict=True)}
    return {"rows": count, "MAE_W": scores, "leaders": [m for m in names if scores[m] == min(scores.values())]}


def weigh(gains, models, august):
    columns = len(models)
    days = {}
    for day, rows in august.items():
        partial = {cohort: [[Q(0)]*columns, 0] for cohort in COHORTS}
        for _, role, y, vector in rows:
            if vector is None:
                continue
            errors = tuple(abs(y-p*s) for p, s in zip(vector, gains, strict=True))
            for label in ("all", role):
                total, number = partial[label]
                partial[label] = [[x+e for x, e in zip(total, errors, strict=True)], number+1]
        days[day] = partial
    results = defaultdict(dict)
    equal_dates = {}
    for label in COHORTS:
        total = [sum(col) for col in zip(*(p[label][0] for p in days.values()), strict=True)]
        counts = sum(p[label][1] for p in days.values())
        results[FULL][label] = score_card(total, counts, models)
        populated = [p[label] for p in days.values() if p[label][1]]
        daily = [sum(sums[i]/n for sums, n in populated) for i in range(columns)]
        date_score = score_card(daily, len(populated), models)
        date_score["dates"] = date_score.pop("rows")
        equal_dates[label] = date_score
        for day, partial in days.items():
            removed, number = partial[label]
            remaining = [a-b for a, b in zip(total, removed, strict=True)]
            results[day][label] = score_card(remaining, counts-number, models)
    return dict(results), equal_dates


def summarize(results, names):
    summary = {}
    for cohort in COHORTS:
        original = results[FULL][FULL][cohort]["leaders"]
        counts = {}
        pairwise = {f"{a}-{b}": [] for a, b in combinations(names, 2)}
        for july, rows in results.items():
            for august, claims in rows.items():
                score = claims[cohort]
                if not score["rows"]:
                    continue
                key = "baseline" if july == FULL and august == FULL else (
                    "july_only" if august == FULL else "august_only" if july == FULL else "both")
                card = counts.setdefault(key, Counter())
                card["cases"] += 1
                card["changed_leader_set"] += score["leaders"] != original
                for model in score["leaders"]:
                    card[f"leads_{model}"] += 1
                for a, b in combinations(names, 2):
                    pairwise[f"{a}-{b}"].append((Q(score["MAE_W"][a])-Q(score["MAE_W"][b]), july, august))
        extrema = {}
        for pair, all_values in pairwise.items():
            low, high = min(all_values), max(all_values)
            extrema[pair] = {"minimum": low, "maximum": high}
        summary[cohort] = {"counts": counts, "pairwise_MAE_W_extrema": extrema}
    return summary


def build(source, lab, power, sparse, ranking, marker):
    grid = read_grid(BOOK, power["workbook_sheet"], lab["matrix_cells"], lab["published_blank_cells"])
    days = {}
    for month, filename in source["months"].items():
        rows = screen(records(OWNER / filename, month), grid, card(power))
        require([[i, c] for i, _, c, _, _ in rows] == sparse["runs"][month]["ledger"], "same dated source dispositions")
        days[month] = calendar(rows)
    july, august = (days[source[k]] for k in ("fit_month", "score_month"))
    models = source["models"]
    calib, results, daily_reference = {}, {}, {}
    for omit in (FULL, *july):
        samples = [(y, p) for day, rows in july.items() if day != omit for _, group, y, p in rows if group == "rectangular"]
        gains = [gain_fit((y, w[i]) for y, w in samples) for i in range(len(models))]
        calib[omit] = {"fit_rows": len(samples), "gains": dict(zip(models, gains, strict=True))}
        results[omit], daily = weigh(gains, models, august)
        if omit == FULL:
            require(gains == [Q(sparse["gains"][m]) for m in models] and len(samples) == sparse["gain_calibration_rows"],
                    "same all-July gains")
            for cohort, score in results[omit][FULL].items():
                require(score["MAE_W"] == {m: Q(val) for m, val in ranking["runs"][cohort]["MAE_W"].items()},
                        "same previously observed August MAEs")
            daily_reference = daily
    return marker | {"models": models, "july_dates": list(july), "august_dates": list(august), "calibration": calib,
                     "evaluations": results, "equal_date_full_july": daily_reference,
                     "summary": summarize(results, models)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, method = bind()
    if args.action == "seal":
        require(not OUT.exists(), "fresh calendar deletion study")
        save(FREEZE, method)
        print(digest(FREEZE))
        return
    require(load(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned PV calendar method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, study = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        save(first, marker)
        payload = encoded(build(*inputs, marker))
        with study.open("xb") as file:
            file.write(payload)
        print(digest(study))
        return
    require(load(first) == marker and digest(study) == args.study_sha256, "pinned PV calendar outcome")
    if args.action == "replay":
        require(study.read_bytes() == encoded(build(*inputs, marker)), "byte-identical PV calendar replay")
        print(args.study_sha256)
    else:
        from audit_calendar import audit
        sys.stdout.buffer.write(encoded(audit(*inputs, load(study), marker) | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
