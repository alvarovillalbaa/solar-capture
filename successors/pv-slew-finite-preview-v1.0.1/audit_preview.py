"""Verify preview paths with literal timestamps and independent affine minima."""

from itertools import accumulate

from audit_slew import literal_days
from run_slew import digest, encoded, need


def prefix_cones(bounds, step):
    offsets = (bound - i * step for i, bound in enumerate(bounds))
    return [bound + i * step for i, bound in enumerate(accumulate(offsets, min))]


def audit_paths(ceiling, step, last):
    n = len(ceiling)
    upward = prefix_cones(ceiling, step)
    need(all(0 <= x <= a for x, a in zip(upward, ceiling, strict=True))
         and all(y <= x + step for x, y in zip(upward, upward[1:])), "feasible upward control")
    yield upward

    indices = range(n - 1, -1, -1)
    offsets = (ceiling[i] + i * step for i in indices)
    backward = [bound - i * step for i, bound in zip(indices, accumulate(offsets, min), strict=True)]
    full = backward[::-1]
    for horizon in range(last + 1):
        bound = (horizon + 1) * step
        hidden = max(0, n - horizon - 1)
        down = [min(x, bound) for x in full[:hidden]] + full[hidden:]
        sym = prefix_cones(down, step)
        need(all(0 <= s <= d <= a for s, d, a in zip(sym, down, ceiling, strict=True))
             and all(x <= y + step for x, y in zip(down, down[1:]))
             and all(abs(x - y) <= step for x, y in zip(sym, sym[1:]))
             and all(x <= bound for x in down[:hidden]), "feasible directed ramps and worst unseen drop")
        yield tuple(down), tuple(sym)


def audit(plan, cap, step, source, compact, clipping, prior, marker, path, evaluate):
    observed = literal_days(source, compact, clipping)
    result = evaluate(plan, cap, step, observed, prior, marker, compute=audit_paths)
    need(path.read_bytes() == encoded(result), "same finite-preview totals and ordered path hashes")
    last = result["universal_exact_horizon"]
    return {
        "status": "PASS", "study_sha256": digest(path), "contiguous_runs_checked": len(result["runs"]),
        "source_projection_rows_checked": clipping["source_projection_counts"]["projected_bins"],
        "native_bins_checked": result["total_bins"],
        "ordered_export_positions_checked": (1 + 2 * (last + 1)) * result["total_bins"],
        "ordered_export_hashes_checked": 1 + 2 * (last + 1),
    }
