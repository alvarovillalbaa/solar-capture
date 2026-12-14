"""Verify exact day-deletion gains and losses with the independent PV reader."""

from collections import Counter, defaultdict
from fractions import Fraction as Q
import json

from independent_tri import matrix, samples, verify_gain
from run_calendar import BOOK, COHORTS, FULL, OWNER, encoded, require, summarize


def verify_score(total, size, models, result, measure="rows"):
    require(result[measure] == size, "same complete paired evaluation count")
    if not size:
        require(result["MAE_W"] == {} and result["leaders"] == [], "empty support remains unscored")
        return
    require(result["MAE_W"].keys() == set(models), "three complete matched model scores")
    for model in models:
        require(Q(result["MAE_W"][model])*size == total[model], "exact absolute residual sums by date")
    require(result["leaders"] == [m for m in models if total[m] == min(total.values())], "all exact leaders and ties")


def audit(source, lab, power, sparse, ranking, saved, marker):
    require(all(saved[k] == v for k, v in marker.items()) and saved["models"] == source["models"], "same frozen result")
    grid = matrix(BOOK, lab, power)
    months = {}
    seen = 0
    for month, filename in source["months"].items():
        points = list(samples(OWNER / filename, grid, month))
        require([[i, group] for i, _, _, group, _ in points] == sparse["runs"][month]["ledger"],
                "all source row dispositions independently reproduced")
        months[month] = points
        seen += len(points)
    fit, inquiry = source["fit_month"], source["score_month"]
    july, august = months[fit], months[inquiry]
    july_dates, august_dates = (sorted({f"{month}-{day:02d}" for _, day, _, _, _ in rows})
                               for month, rows in ((fit, july), (inquiry, august)))
    require(saved["july_dates"] == july_dates and saved["august_dates"] == august_dates, "same literal printed dates")
    require(saved["calibration"].keys() == saved["evaluations"].keys() == {FULL, *july_dates},
            "all July leave-one-date-out roles")
    names = source["models"]
    counts = Counter(source_rows=seen)
    for excluded, results in saved["evaluations"].items():
        require(results.keys() == {FULL, *august_dates}, "all August leave-one-date-out roles")
        fit_record = saved["calibration"][excluded]
        used = [row for row in july if f"{fit}-{row[1]:02d}" != excluded]
        require(fit_record["fit_rows"] == sum(row[3] == "rectangular" for row in used)
                and fit_record["gains"].keys() == set(names), "only retained July rectangular rows fit the gain")
        gains = [Q(fit_record["gains"][label]) for label in names]
        for i, gain in enumerate(gains):
            verify_gain(used, i, gain)
            counts["exact_gain_certificates"] += 1
        if excluded == FULL:
            require(gains == [Q(ranking["gains"][m]) for m in names], "archived full-July gain recovered")
        for cohort in COHORTS:
            errors = defaultdict(Counter)
            day_sizes = Counter()
            for _, day, y, role, points in august:
                if points is None or cohort not in ("all", role):
                    continue
                label = f"{inquiry}-{day:02d}"
                day_sizes[label] += 1
                for model, p, gain in zip(names, points, gains, strict=True):
                    errors[label][model] += abs(y-gain*p)
            for removed, score in results.items():
                require(set(score) == set(COHORTS), "same three support cohorts for each date")
                retained = [d for d in day_sizes if d != removed]
                size = sum(day_sizes[d] for d in retained)
                total = {m: sum(errors[d][m] for d in retained) for m in names}
                verify_score(total, size, names, score[cohort])
                counts["cohort_scores_checked"] += 1
            if excluded == FULL:
                total = {m: sum(errors[d][m]/day_sizes[d] for d in day_sizes) for m in names}
                verify_score(total, len(day_sizes), names, saved["equal_date_full_july"][cohort], measure="dates")
                require(results[FULL][cohort]["MAE_W"] == ranking["runs"][cohort]["MAE_W"],
                        "same certified original August MAE per reading")
                counts["equal_date_scores_checked"] += 1
        counts["july_fit_roles"] += 1
        counts["combined_fit_and_evaluation_roles"] += len(results)
    require(saved["summary"] == json.loads(encoded(summarize(saved["evaluations"], names))),
            "exact extrema and all leader changes reconciled")
    return {"status": "PASS", "counts": dict(counts)}
