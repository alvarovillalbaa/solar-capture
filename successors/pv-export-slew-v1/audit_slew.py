"""Read literal quarter supports and integrate one-sided affine cone minima."""

import argparse
from collections import Counter
import csv
from datetime import datetime
import gzip
from itertools import accumulate, groupby

from run_slew import admit, bind, case_keys, encoded, evaluate, need, recorded


def literal_days(path, compact, baseline):
    expected = dict(compact["dates"])
    months = {key[:7] for key in expected}
    counts = Counter()
    previous = None
    with gzip.open(path, "rt", encoding="ascii", newline="") as stream:
        raw = csv.DictReader(stream, strict=True)
        need(raw.fieldnames == ["source_time", "signed_total_mW"], "literal producer fields")
        for day, groups in groupby(raw, key=lambda row: row["source_time"][:10]):
            clock = [None] * 8640
            for row in groups:
                stamp = datetime.fromisoformat(row["source_time"])
                need(stamp.tzinfo is None and stamp.microsecond == 0 and stamp.second % 10 == 0
                     and (previous is None or stamp > previous), "unaltered source timestamps")
                previous = stamp
                counts["projected_bins"] += 1
                if day[:7] not in months:
                    counts["out_of_cohort_bins"] += 1
                    continue
                field = row["signed_total_mW"]
                if not field:
                    counts["missing_phase_bins"] += 1
                    continue
                p = int(field)
                counts["negative_signed_bins"] += p < 0
                pos = stamp.hour * 360 + stamp.minute * 6 + stamp.second // 10
                clock[pos] = max(0, p)
            if day[:7] not in months:
                continue
            masks = expected.pop(day)
            copied = []
            for start, required in zip(range(0, 8550, 90), masks, strict=True):
                first_to_anchor = clock[start:start + 91]
                need((None in first_to_anchor) == (required is None), "literal 91-label admission")
                block = first_to_anchor[:90]
                if required is not None:
                    need([sum(block), min(block), max(block)] == required[:3], "literal power sum and extrema")
                copied.append(tuple(block) if required is not None else None)
            yield day, copied
    need(not expected and counts == baseline["source_projection_counts"], "same literal calendar and source count")


def cones(ceiling, step):
    n = len(ceiling)
    past = list(accumulate((a - step * i for i, a in enumerate(ceiling)), min))
    ahead = list(accumulate((a + step * i for i, a in zip(range(n - 1, -1, -1), reversed(ceiling), strict=True)), min))
    upward = [a + step * i for i, a in enumerate(past)]
    both = [min(a, b - step * i) for i, (a, b) in enumerate(zip(upward, reversed(ahead), strict=True))]
    return upward, both


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    args = cli.parse_args()
    plan, _, source, compact, clipping, freeze = bind()
    marker = admit(freeze, args.freeze_sha256)
    saved = recorded(marker, args.study_sha256)
    verified = evaluate(plan, literal_days(source, compact, clipping), clipping, marker, cones)
    need(encoded(verified) == encoded(saved), "independent source supports and exact ordered envelope agreement")
    bins = verified["total_native_bins"]
    points_checked = sum(bins // (seconds // plan["native_seconds"]) for _, _, seconds in case_keys(plan))
    print(encoded({"status": "PASS", "study_sha256": args.study_sha256,
                   "source_projection_rows_checked": clipping["source_projection_counts"]["projected_bins"],
                   "accepted_quarters_checked": verified["periods"]["summer"]["admitted_quarters"],
                   "contiguous_runs_checked": verified["periods"]["summer"]["contiguous_runs"],
                   "native_source_bins_checked": bins,
                   "ordered_envelope_digests_checked": 2 * len(case_keys(plan)),
                   "ordered_envelope_positions_checked": 2 * points_checked}).decode(), end="")


if __name__ == "__main__":
    main()
