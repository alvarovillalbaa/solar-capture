"""Independently reconstruct matched support and clipped energies."""

from collections import Counter
import csv
from fractions import Fraction
import gzip
from hashlib import sha256
from itertools import groupby
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
SOURCE = HERE.with_name("pv-ten-second-ramps-v1") / "power.csv.gz"
SCALE_W = 90000
DIVISOR_WH = 32400000
SECONDS = (10, 60, 300, 900)


def check(condition, label):
    if not condition:
        raise ValueError(label)


def native_support(plan):
    records = {month: [] for month in plan["source_months"]}
    counts = Counter()
    days = Counter()
    complete_five = 0
    with gzip.open(SOURCE, "rt", encoding="ascii", newline="") as source:
        inputs = csv.DictReader(source)
        check(inputs.fieldnames == ["source_time", "signed_total_mW"], "projected source fields")
        previous = ""
        for date, rows in groupby(inputs, key=lambda r: r["source_time"][:10]):
            month = date[:7]
            minute_bins = {}
            for row in rows:
                label = row["source_time"]
                check(label > previous, "unique chronological tags")
                previous = label
                counts["projected_bins"] += 1
                if month not in records:
                    counts["out_of_cohort_bins"] += 1
                    continue
                raw = row["signed_total_mW"]
                if not raw:
                    counts["missing_phase_bins"] += 1
                    continue
                hour, minute, second = map(int, label[11:].split(":"))
                check(second % 10 == 0, "ten-second observation")
                power = int(raw)
                counts["negative_signed_bins"] += power < 0
                minute_bins[hour * 360 + minute * 6 + second // 10] = max(0, power)
            if month not in records:
                continue
            days[month] += 1
            complete_five += sum(all(i in minute_bins for i in range(j, j + 31)) for j in range(0, 8610, 30))
            for block in range(95):
                left = 90 * block
                if all(i in minute_bins for i in range(left, left + 91)):
                    records[month].append(tuple(minute_bins[i] for i in range(left, left + 90)))
    return records, days, counts, complete_five


def shape_histogram(blocks, step_seconds):
    hist = Counter()
    width = step_seconds // 10
    for row in blocks:
        # Zipping strides groups successive bins independently of the primary slices.
        for segment in zip(*(row[i::width] for i in range(width)), strict=True):
            mean = sum(segment) * (900 // step_seconds)
            hist[mean] += width
    return hist


def integrate(hist, knots):
    items = iter(sorted(hist.items()))
    current = next(items, None)
    below = 0
    above = sum(hist.values())
    for cap in knots:
        while current is not None and current[0] <= cap:
            power, n = current
            below += power * n
            above -= n
            current = next(items, None)
        yield below + cap * above


def main():
    plan = json.loads((HERE / "protocol.json").read_bytes())
    result = json.loads((HERE / "results/study.json").read_bytes())
    check(sha256(SOURCE.read_bytes()).hexdigest() == plan["projection_sha256"], "source digest")
    blocks, days, source_counts, complete_five = native_support(plan)
    check(source_counts == result["source_projection_counts"] and complete_five == result["inherited_complete_five_minutes"],
          "independent projection and five-minute cohort")
    months = plan["source_months"]
    check(set(result["periods"]) == {*months, "summer"} and result["primary_cap_W"] == plan["primary_cap_W"],
          "registered cohorts and primary cap")
    blocks["summer"] = [row for month in months for row in blocks[month]]
    days["summer"] = sum(days.values())
    checked = anchors = 0
    caps = {int(x) * SCALE_W: str(x) for x in plan["registered_caps_W"]}
    for period in (*months, "summer"):
        recorded = result["periods"][period]
        native_quarter_hours = len(blocks[period])
        check(recorded["days"] == days[period] and recorded["accepted_quarter_hours"] == native_quarter_hours
              and recorded["rejected_quarter_hours"] == days[period] * 95 - native_quarter_hours,
              "quarter-hour support")
        powers = [shape_histogram(blocks[period], step) for step in SECONDS]
        expected_points = native_quarter_hours * 90
        check(recorded["native_bins"] == expected_points and all(sum(h.values()) == expected_points for h in powers),
              "nested support identity")
        all_knots = sorted({0, *caps, *(power for h in powers for power in h)})
        check(len(all_knots) == recorded["union_knots_with_registered_caps"], "all clipping knots")
        best = [(-1, None, None)] * 3
        tapes = [sha256() for _ in range(3)]
        expected_anchors = {}
        realized = 0
        for c, fine, shortest, middle, longest in zip(all_knots, *(integrate(h, all_knots) for h in powers), strict=True):
            check(fine <= shortest <= middle <= longest, "coarse clipping direction")
            differences = (shortest - fine, middle - fine, longest - fine)
            if c in caps:
                expected_anchors[caps[c]] = {
                    "native_Wh": str(Fraction(fine, DIVISOR_WH)),
                    "bias_Wh": {str(step): str(Fraction(d, DIVISOR_WH))
                                for step, d in zip(SECONDS[1:], differences, strict=True)},
                }
            for i, d in enumerate(differences):
                peak, first, last = best[i]
                best[i] = (d, c, c) if d > peak else (peak, first, c if d == peak else last)
                tapes[i].update(("%d|%d\n" % (c, d)).encode("ascii"))
            realized = fine
            checked += 3
        check(recorded["at_caps"] == expected_anchors and set(expected_anchors) == set(caps.values()),
              "registered energy comparisons")
        anchors += len(expected_anchors)
        check(Fraction(recorded["native_uncapped_Wh"]) == Fraction(realized, DIVISOR_WH), "uncapped energy")
        for step, (value, lo, hi), tape in zip(SECONDS[1:], best, tapes, strict=True):
            check(recorded["maxima"][str(step)] == {"maximum_Wh": str(Fraction(value, DIVISOR_WH)),
                                                   "first_maximizing_cap_W": str(Fraction(lo, SCALE_W)),
                                                   "last_maximizing_cap_W_at_knots": str(Fraction(hi, SCALE_W)),
                                                   "curve_sha256": tape.hexdigest()},
                  "independent peak and full-curve digest")
    print(json.dumps({"status": "PASS", "independently_reconstructed_quarter_hours": len(blocks["summer"]),
                      "exact_knot_energies": checked, "registered_cap_blocks": anchors, "curve_digests": 12}))


if __name__ == "__main__":
    main()
