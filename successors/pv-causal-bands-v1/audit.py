"""Audit source-time cohorts and every held-out coverage or refusal flag."""

from collections import Counter
import csv
from fractions import Fraction
import gzip
from hashlib import sha256
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent


def audit():
    plan = json.loads((HERE / "protocol.json").read_bytes())
    result = json.loads((HERE / "results/study.json").read_bytes())
    source = HERE.parent / plan["source"] / "power.csv.gz"
    if sha256(source.read_bytes()).hexdigest() != result["source_projection_sha256"]:
        raise ValueError("different projection")
    tape = {day: [None] * 8640 for day in result["source_dispositions"]}
    with gzip.open(source, "rt", encoding="ascii", newline="") as stream:
        for row in csv.DictReader(stream):
            day, time = row["source_time"].split()
            if day in tape and row["signed_total_mW"]:
                h, m, s = map(int, time.split(":"))
                tape[day][360 * h + 6 * m + s // 10] = max(0, int(row["signed_total_mW"]))

    totals = Counter()
    cap_cases = {name: limit * 1000 if limit is not None else None for name, limit in plan["caps_W"].items()}
    max_output_mW = 0
    rating_exceeded_days = 0
    threshold = 1000 * plan["recent_range_W"]
    for day, measurements in tape.items():
        expected = result["source_dispositions"][day]
        allocations = Counter()
        day_peak = 0
        missing = {(arm, cap): [] for arm in result["fitted_widths_mW"] for cap in cap_cases}
        refused = {key: [] for key in missing}
        for block in range(1, 288):
            t = block * 30
            past, future = measurements[t - 30:t], measurements[t:t + 30]
            if None in past:
                allocations["missing_history"] += 1
                continue
            if None in future:
                allocations["missing_target_after_complete_history"] += 1
                continue
            allocations["complete_windows"] += 1
            if day not in result["heldout_day_scores"]:
                continue
            day_peak = max(day_peak, *future)
            anchor = past[-1]
            if max(past) - min(past) >= threshold:
                regime = "variable"
            else:
                regime = "quiet_generating" if anchor >= threshold else "quiet_low"
            for arm, families in result["fitted_widths_mW"].items():
                down, up = families.get("pooled", families.get(regime))
                k = Fraction(result["calibration"][arm]["multiplier"])
                n, d = k.numerator, k.denominator
                past_only_pass = all(
                    -a * n <= (y - anchor) * d <= b * n
                    for a, y, b in zip(down, future, up, strict=True)
                )
                for cap, limit in cap_cases.items():
                    totals["coverage_or_refusal_cases"] += 1
                    if limit is not None and limit < anchor:
                        refused[arm, cap].append(block * 300)
                    elif not past_only_pass or (limit is not None and limit < max(future)):
                        missing[arm, cap].append(block * 300)
        if any(expected[k] != allocations[k] for k in
               ("complete_windows", "missing_history", "missing_target_after_complete_history")):
            raise ValueError(f"timestamp cohort mismatch on {day}")
        totals["chronological_days"] += 1
        if day in result["heldout_day_scores"]:
            max_output_mW = max(max_output_mW, day_peak)
            rating_exceeded_days += day_peak > 1000 * plan["caps_W"]["nameplate"]
            for (arm, cap), misses in missing.items():
                item = result["heldout_day_scores"][day][arm][cap]
                if (item["miss_starts_s"] != misses or item["cap_refusal_starts_s"] != refused[arm, cap]
                        or item["fully_covered_windows"] != allocations["complete_windows"] - len(misses) - len(refused[arm, cap])):
                    raise ValueError((day, arm, cap, "coverage ledger mismatch"))
    return {"status": "PASS", **totals, "heldout_days_with_target_above_nameplate": rating_exceeded_days,
            "maximum_heldout_target_mW": max_output_mW}


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, sort_keys=True))
