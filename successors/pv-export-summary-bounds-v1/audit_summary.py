"""Rebuild range witnesses one slot at a time and integrate clipped energy."""

import argparse
from collections import Counter, defaultdict

from run_summary import admit, bind, collect, describe, encoded, need, recorded
from audit import integrate, native_support


def witnesses(samples, lo, hi):
    left, right = sum(samples), sum(samples)
    low, high = Counter(), Counter()
    for n in range(len(samples), 0, -1):
        take = min(hi, left - (n - 1) * lo)
        share = (right + n - 1) // n
        need(lo <= take <= hi and lo <= share <= hi, "independent compatible power witness")
        left -= take
        right -= share
        low[take] += 1
        high[share] += 1
    need(left == right == 0, "independent witnesses keep exact group sum")
    return low, high


def independent_summaries(block, cap, widths):
    yield "mean", witnesses(block, 0, cap), 0
    lo, hi = min(block), max(block)
    if lo == hi:
        fixed = Counter({lo: len(block)})
        yield "attained_extrema", (fixed, fixed), 0
        for w in widths:
            yield f"bands_{w // 1000}", (fixed, fixed), 0
    else:
        remaining = list(block)
        remaining.remove(lo)
        remaining.remove(hi)
        endpoints = Counter({lo: 1, hi: 1})
        yield "attained_extrema", tuple(endpoints + p for p in witnesses(remaining, lo, hi)), 0
        for width in widths:
            groups = defaultdict(list)
            for power in remaining:
                groups[(power // width) * width].append(power)
            lows, highs = endpoints.copy(), endpoints.copy()
            for start, samples in groups.items():
                a, b = max(lo, start), min(hi, start + width - 1)
                low, high = witnesses(samples, a, b)
                lows += low
                highs += high
            yield f"bands_{width // 1000}", (lows, highs), len(groups)


def audit(plan, old, earlier, actual, pin):
    native, days, source, complete_five = native_support(old)
    need(source == earlier["source_projection_counts"]
         and complete_five == earlier["inherited_complete_five_minutes"]
         and all(days[month] == earlier["periods"][month]["days"] for month in native),
         "independently admitted raw time support")
    tape = ((month, row) for month in old["source_months"] for row in native[month])
    histograms = collect(plan, tape, independent_summaries)
    expected = describe(plan, old, earlier, histograms, pin, integrate)
    need(encoded(actual) == encoded(expected), "independent exact export-summary result")
    return {"status": "PASS", "source_projected_records": source["projected_bins"],
            "source_native_records_checked": expected["native_bins"],
            "quarter_hours_checked": expected["accepted_quarter_hours"],
            "independent_bound_curve_points": expected["knots_checked"] * (2 * len(plan["summary_order"]) + 1)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    plan, old, _, earlier, freeze = bind()
    result = recorded(admit(freeze, args.freeze_sha256), args.study_sha256)
    checked = audit(plan, old, earlier, result, args.freeze_sha256)
    print(encoded(checked | {"study_sha256": args.study_sha256}).decode(), end="")


if __name__ == "__main__":
    main()
