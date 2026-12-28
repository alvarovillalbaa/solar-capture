"""Independently reconstruct the irradiance tape and weight selection."""

from collections import defaultdict
import csv
from datetime import date
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
from itertools import pairwise
import json
from pathlib import Path
from statistics import median


HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text())


def verify():
    plan = read(HERE / "protocol.json")
    study = read(HERE / "results/study.json")
    transfer = HERE.with_name("pv-cyprus-transfer-v1")
    source = read(transfer / "acquisition.json")
    path = transfer / source["raw_path"]
    assert sha256(path.read_bytes()).hexdigest() == source["raw_sha256"]
    screens = read(transfer / "protocol.json")["screens"]
    power_plan = read(HERE.with_name("pv-cyprus-dc-v1") / "protocol.json")
    start, selection_start, selection_stop = (
        date.fromisoformat(plan[key]).toordinal()
        for key in ("profile_start", "selection_start", "selection_end_exclusive")
    )
    low, high = map(Decimal, screens["Gpoa"])

    rows, samples, available = [], defaultdict(list), {}
    with path.open(newline="", encoding="utf-8-sig") as stream:
        for row_id, row in enumerate(csv.DictReader(stream, strict=True)):
            day, clock = row["time_stamp"].split()
            day = date.fromisoformat("-".join(day.split("-")[::-1])).toordinal()
            hour, minute, second = map(int, clock.split(":"))
            assert not second and minute % 15 == 0
            slot = hour * 4 + minute // 15
            numbers = {field: Decimal(row[field] or "NaN") for field in screens}
            g = numbers["Gpoa"]
            if g.is_finite() and low <= g <= high:
                available[day, slot] = g
                if start <= day < selection_start:
                    samples[slot].append(g)
            eligible = all(value.is_finite() and screens[field][0] <= value <= screens[field][1]
                           for field, value in numbers.items())
            rows.append((row_id, day, slot, g, eligible))
    profile = {slot: median(values) for slot, values in samples.items()
               if len(values) >= plan["minimum_bin_observations"]}
    canonical = {f"{slot // 4:02d}:{slot % 4 * 15:02d}:00": [str(Fraction(g)), len(samples[slot])]
                 for slot, g in profile.items()}
    assert canonical == study["clock_profile"]

    def raw(value):
        return str(Fraction(value))

    def clipped(value):
        if value <= low:
            return int(low)
        if value >= high:
            return int(high)
        return raw(value)

    trials = {(Fraction(a), Fraction(b)): [] for a in plan["level_weights"] for b in plan["slope_weights"]}
    saved = study["selected_parameters"]
    chosen = Fraction(saved["level_weight"]), Fraction(saved["slope_weight"])
    tape, evaluation, selection = [], 0, 0
    for (i, day, slot, g, ok), (j, end_day, target, measured, valid) in pairwise(rows):
        if not (ok and valid and day == end_day and target == slot + 1
                and g >= power_plan["minimum_origin_Gpoa_W_m2"]):
            continue
        holdout = date.fromordinal(day).isoformat()[:7] in power_plan["test_months"]
        if not holdout and not selection_start <= day < selection_stop:
            continue
        previous = available.get((day, slot - 1))
        supported = previous is not None and all(k in profile for k in (slot - 1, slot, target))

        def predict(a, b):
            if not supported:
                return raw(g)
            # Expand the two anomalies into three clock terms and two measurements.
            a, b = (Decimal(w.numerator) / w.denominator for w in (a, b))
            return clipped(profile[target] + (a + b) * (g - profile[slot])
                           + b * (profile[slot - 1] - previous))

        if holdout:
            evaluation += 1
            tape.append([i, j, {"origin": raw(g), "measured_end": raw(measured),
                               "trend": raw(g) if previous is None else clipped(g + g - previous),
                               "profile_only": predict(1, 0), "selected": predict(*chosen)}])
        else:
            selection += 1
            for (a, b), errors in trials.items():
                errors.append(abs(Fraction(predict(a, b)) - Fraction(measured)))
    actual_trials = {weights: sum(errors) / selection for weights, errors in trials.items()}
    expected = {(Fraction(x["level_weight"]), Fraction(x["slope_weight"])): Fraction(x["MAE_W_m2"])
                for x in study["selection_scores"]}
    assert actual_trials == expected
    a, b = min(trials, key=lambda w: (actual_trials[w], -w[0], abs(w[1]), w[1]))
    assert (a, b) == chosen and str(actual_trials[chosen]) == saved["MAE_W_m2"]
    serial = (json.dumps(tape, sort_keys=True, separators=(",", ":")) + "\n").encode()
    assert sha256(serial).hexdigest() == study["evaluation_tape_sha256"]
    assert evaluation == study["evaluation_links"] and selection == study["selection_links"]
    return {"status": "PASS", "clock_bins": len(profile), "literal_rows": len(rows),
            "selection_candidate_predictions": len(trials) * selection, "exact_tape_links": evaluation,
            "exact_tape_irradiance_values": len(tape[0][2]) * evaluation}


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True))
