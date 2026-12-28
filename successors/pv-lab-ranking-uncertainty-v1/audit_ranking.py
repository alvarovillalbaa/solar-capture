"""Verify source geometry and ranking ties without the slope sweep."""

from bisect import bisect_left
from collections import Counter, defaultdict
import csv
from fractions import Fraction as Q
from itertools import accumulate, combinations, product

from run_ranking import BOOK, OWNER, rank_groups, tie_stats
from independent_tri import matrix, need, samples, verify_gain


def distance_sum(knots):
    values = sorted(knots)
    prefix = list(accumulate(values, initial=Q(0)))

    def evaluate(radius):
        i = bisect_left(values, radius)
        return (2*i-len(values))*radius+prefix[-1]-2*prefix[i]

    return evaluate


def vertex_tie(pairs, axes):
    a, b = zip(*[(x*s, y*s) for (x, y), s in zip(pairs, axes, strict=True)], strict=True)
    lhs, rhs = distance_sum(a), distance_sum(b)
    start = Q(0)
    first = lhs(start)-rhs(start)
    if first == 0:
        return start, 1
    steps = 1
    for stop in sorted({k for k in (*a, *b) if k > 0}):
        second = lhs(stop)-rhs(stop)
        steps += 1
        if first*second <= 0:
            tie = (start*second-stop*first)/(second-first)
            need(lhs(tie) == rhs(tie), "distance sums tie at the literal radius")
            return tie, steps
        start, first = stop, second
    need(first == sum(b)-sum(a), "verified constant tail after last positive knot")
    return None, steps


def audit_pair(pairs, reported, counts):
    delta = sum(abs(a)-abs(b) for a, b in pairs)
    need(Q(reported["delta_MAE_W"])*len(pairs) == delta, "literal starting MAE difference")
    # In the independent case choose the endpoint giving the smaller error
    # difference when the initial gap is positive, and the larger otherwise.
    axes = [1 if (a <= b) == (delta <= 0) else -1 for a, b in pairs]
    paths = ((axes, reported["per_reading_tie_W"]),
             ([1]*len(pairs), reported["common_tie_W"]["raise_reference"]),
             ([-1]*len(pairs), reported["common_tie_W"]["lower_reference"]))
    for directions, value in paths:
        tie, checks = vertex_tie(pairs, directions)
        need(tie == (None if value is None else Q(value)), "first tie at the independently reconstructed crossing")
        counts["evaluated_tie_vertices"] += checks
    counts["paired_cohort_comparisons"] += 1


def regime_rows(path, g_bins, t_bins):
    with path.open(newline="", encoding="ascii") as file:
        reader = csv.reader(file, delimiter=";", strict=True)
        header = [x.strip() for x in next(reader)]
        a, b = (header.index(key) for key in ("Gpoa", "Tbom"))
        for i, row in enumerate(reader, 2):
            values = [None if row[j].strip().lower() in ("", "na", "nan") else Q(row[j]) for j in (a, b)]
            if None in values:
                yield i, None
            else:
                g, t = values
                yield i, f"g{sum(g >= k for k in g_bins)}_t{sum(t >= k for k in t_bins)}"


def controls():
    counts = Counter()
    for v in product(range(-2, 3), repeat=4):
        pairs = ((Q(v[0]), Q(v[1])), (Q(v[2]), Q(v[3])))
        audit_pair(pairs, tie_stats(pairs), counts)
    # Opposite residual signs on the two rows cancel under a common shift.
    pairs = ((Q(0), Q(2)), (Q(0), Q(-2)))
    expect = {"delta_MAE_W": Q(-2), "per_reading_tie_W": Q(1),
              "common_tie_W": {"raise_reference": Q(2), "lower_reference": Q(2)}}
    need(tie_stats(pairs) == expect, "hand-computed independent and common radii")
    pairs = ((Q(1), Q(1)),)
    need(tie_stats(pairs)["per_reading_tie_W"] == 0, "degenerate exact tie")
    return counts["paired_cohort_comparisons"]+2


def audit(plan, source, lab, power, previous, saved, marker):
    need(all(saved[k] == v for k, v in marker.items()) and saved["gains"] == previous["gains"], "original capture with July gains")
    grid = matrix(BOOK, lab, power)
    models = source["models"]
    gains = [Q(saved["gains"][model]) for model in models]
    fit = source["fit_month"]
    july = list(samples(OWNER / source["months"][fit], grid, fit))
    need([[i, role] for i, _, _, role, _ in july] == previous["runs"][fit]["ledger"]
         and sum(role == "rectangular" for _, _, _, role, _ in july) == previous["gain_calibration_rows"],
         "same original July membership")
    for i, factor in enumerate(gains):
        verify_gain(july, i, factor)

    month = source["score_month"]
    path = OWNER / source["months"][month]
    parent_data = previous["runs"][month]
    august = list(samples(path, grid, month))
    need([[i, role] for i, _, _, role, _ in august] == parent_data["ledger"]
         and len(august) == saved["parent_total_rows"], "same original August dispositions")
    groups = defaultdict(list)
    for (i, _, y, role, predictions), (address, regime) in zip(
        august, regime_rows(path, plan["irradiance_breaks_W_m2"], plan["back_temperature_breaks_C"]), strict=True
    ):
        need(i == address, "same recorded source position")
        if predictions is not None:
            need(regime is not None, "scored row has complete covariates")
            differences = tuple(p*factor-y for p, factor in zip(predictions, gains, strict=True))
            for name in (regime, role, "all"):
                groups[name].append((i, differences))

    counts = Counter()
    need(saved["runs"].keys() == set(rank_groups(plan)), "full crossed group roster")
    for name, result in saved["runs"].items():
        rows = groups[name]
        need(result["source_rows"] == [i for i, _ in rows], "exact membership of each recorded group")
        if not rows:
            need(result.keys() == {"source_rows"}, "empty groups retained explicitly")
            continue
        need(result["MAE_W"].keys() == set(models), "all model scores")
        for j, model in enumerate(models):
            mae = sum(abs(values[j]) for _, values in rows)/len(rows)
            need(mae == Q(result["MAE_W"][model]), "measured residual sums by regime")
            if name in ("rectangular", "triangle_added"):
                need(mae == Q(parent_data["comparison"][name]["july_gain"][model]["MAE_W"]), "same published parent score")
        pairs = {f"{models[a]}-{models[b]}": (a, b) for a, b in combinations(range(len(models)), 2)}
        need(result["pairs"].keys() == pairs.keys(), "every unordered comparison published")
        for key, (a, b) in pairs.items():
            audit_pair([(values[a], values[b]) for _, values in rows], result["pairs"][key], counts)
        counts["group_memberships_checked"] += len(rows)
    return {"status": "PASS", "source_rows_checked": len(july)+len(august), "july_gain_conditions": len(gains),
            "toy_controls": controls(), **counts}
