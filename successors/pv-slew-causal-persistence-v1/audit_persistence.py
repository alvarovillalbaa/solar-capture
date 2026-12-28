"""Rebuild causal persistence calibration and paths from literal source timestamps."""

from collections import Counter
from itertools import accumulate

from audit_slew import literal_days
from run_slew import digest, encoded, need


def affine_descent(available, step):
    indices = range(len(available) - 1, -1, -1)
    cones = accumulate((available[i] + step * i for i in indices), min)
    labels = [offset - step * i for i, offset in zip(indices, cones, strict=True)]
    return labels[::-1]


def cdf_margins(tapes, ranks):
    distributions = {"one_step": Counter(), "descent": Counter()}
    for _, _, available, down, _ in tapes:
        for i in range(1, len(available)):
            lag = available[i - 1]
            if lag > 0:
                distributions["one_step"][max(lag - available[i], 0)] += 1
                distributions["descent"][max(lag - down[i], 0)] += 1
    sizes = {name: counts.total() for name, counts in distributions.items()}
    margins = {"zero": None, "raw_persistence": 0}
    for name, counts in distributions.items():
        reached = 0
        pending = iter(ranks)
        rank = next(pending, None)
        for error, count in sorted(counts.items()):
            reached += count
            while rank is not None and 1000 * reached >= rank * sizes[name]:
                margins[f"{name}/{rank}"] = error
                rank = next(pending, None)
        need(rank is None, "complete empirical ranks")
    return margins, sizes


def projected_path(available, margin, step):
    prior = 0
    for i, realized_ceiling in enumerate(available):
        desired = 0
        if i and margin is not None:
            lag = available[i - 1]
            desired = lag - margin if lag > margin else 0
        floor = prior - step if prior > step else 0
        request = min(prior + step, max(floor, desired))
        prior = request if request <= realized_ceiling else realized_ceiling
        yield desired, request, prior, floor


def audit(plan, cap, step, source, compact, clipping, prior, marker, path, evaluate):
    observed = literal_days(source, compact, clipping)
    result = evaluate(plan, cap, step, observed, prior, marker, labels=affine_descent,
                      fit_margins=cdf_margins, decisions=projected_path)
    need(path.read_bytes() == encoded(result), "same tapes, June ranks and ordered dispatch paths")
    bins = sum(r["bins"] for r in result["runs"])
    policies = len(result["margins_mW"])
    return {"status": "PASS", "study_sha256": digest(path), "contiguous_runs_checked": len(result["runs"]),
            "native_bins_checked": bins, "path_positions_checked": bins * policies,
            "ordered_hashes_checked": policies,
            "source_projection_rows_checked": clipping["source_projection_counts"]["projected_bins"]}
