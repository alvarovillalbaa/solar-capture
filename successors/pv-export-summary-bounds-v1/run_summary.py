"""Pin the matched Tallinn cohort and bound cap energy from lossy summaries."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pv-export-cap-bias-v1")
sys.path.insert(0, str(PARENT))
import run as parent
from run import digest, encoded, load, need

RECEIPT = OWNER / "docs/results/2026/11-25/pv-export-cap-bias-verification.json"
METHOD = ("README.md", "protocol.json", "summaries.py", "run_summary.py", "audit_summary.py",
          "tests/test_summaries.py")
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
WH_SCALE = 360000


def bind():
    plan = load(HERE / "protocol.json")
    need(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned export-cap receipt")
    receipt = load(RECEIPT)
    need(receipt["status"] == "PASS" and all(digest(OWNER / p) == h for p, h in receipt["files_sha256"].items()),
         "accepted export-cap evidence")
    method = load(PARENT / "freeze.json")
    need(all(digest(PARENT / p) == h for p, h in method["files_sha256"].items()), "unchanged export-cap method")
    old = load(PARENT / "protocol.json")
    ramp_receipt, ramp = parent.bind(old)
    study = load(PARENT / "results/study.json")
    need(study["study"] == old["study"] == receipt["study"]
         and study["freeze_sha256"] == digest(PARENT / "freeze.json")
         and old["projection_sha256"] == receipt["source"]["projection_sha256"] == ramp_receipt["projection_sha256"]
         and old["primary_cap_W"] == plan["primary_cap_W"] and old["native_seconds"] == 10,
         "same complete power cohort and cap register")
    freeze = {"study": plan["study"], "parent_receipt_sha256": plan["parent_receipt_sha256"],
              "projection_sha256": old["projection_sha256"], "files_sha256": {p: digest(HERE / p) for p in METHOD}}
    return plan, old, ramp, study, freeze


def claim(path, record):
    with path.open("xb") as stream:
        stream.write(encoded(record))


def admit(freeze, pin):
    need(digest(FREEZE) == pin and load(FREEZE) == freeze, "externally pinned export-summary method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    need(load(OUT / "first-attempt.json") == marker, "original export-summary capture")
    need(digest(path) == pin, "externally pinned export-summary result")
    return load(path)


def blocks(plan, ramp, previous):
    raw, counts = ramp.read_projection(plan)
    need(counts == previous["source_projection_counts"], "unchanged signed projection and missingness")
    support = ramp.groups(plan, raw)
    for day, _, _, windows in support:
        by_origin = {w.second: w.bins for w in windows}
        for t in range(0, 85500, 900):
            parts = [by_origin.get(t + offset) for offset in (0, 300, 600)]
            if all(p is not None for p in parts):
                need(parts[0][-1] == parts[1][0] and parts[1][-1] == parts[2][0], "adjacent recorded power tags")
                yield day[:7], tuple(x for w in parts for x in w[:-1])


def sweep(counter, knots):
    slope, value, last = sum(counter.values()), 0, 0
    for c in knots:
        value += (c - last) * slope
        yield value
        slope -= counter[c]
        last = c


def collect(plan, data, box_summary):
    reference = Counter()
    arms = {name: (Counter(), Counter()) for name in plan["summary_order"]}
    occupied, counts, largest = Counter(), Counter(), Counter()
    modeled_limit = plan["modeled_maximum_W"] * 1000
    widths = [w * 1000 for w in plan["histogram_band_widths_W"]]
    for month, group in data:
        need(len(group) == 90, "equal 90-sample quarter-hours")
        reference.update(group)
        counts[month] += 1
        generated = list(box_summary(group, modeled_limit, widths))
        need([x[0] for x in generated] == plan["summary_order"], "matched nested summary definitions")
        for name, (lo, hi), n in generated:
            arms[name][0].update(lo)
            arms[name][1].update(hi)
            occupied[name] += n
            largest[name] = max(largest[name], n)
    return reference, arms, occupied, counts, largest


def describe(plan, old, earlier, histograms, pin, reader_sweep):
    reference, arms, occupied, counts, largest = histograms
    cases = plan["summary_order"]
    samples = sum(reference.values())
    total = sum(p * n for p, n in reference.items())
    old_periods = earlier["periods"]
    need(dict(counts) == {m: old_periods[m]["accepted_quarter_hours"] for m in old["source_months"]}
         and samples == old_periods["summer"]["native_bins"]
         and Q(total, WH_SCALE) == Q(old_periods["summer"]["native_uncapped_Wh"]),
         "exact original summer quarter-hours and energy")
    all_hist = [reference, *(h for pair in arms.values() for h in pair)]
    need(all(sum(h.values()) == samples and sum(p*n for p, n in h.items()) == total for h in all_hist),
         "attaining bounds preserve sample count and total power")
    fixed_caps = {1000 * w: str(w) for w in old["registered_caps_W"]}
    knots = sorted({0, 1000 * plan["modeled_maximum_W"], *fixed_caps}.union(*(h.keys() for h in all_hist)))
    tape = sha256()
    anchors = {}
    maxima = {k: (-1, None) for k in cases}
    for c, data in zip(knots, zip(*(reader_sweep(h, knots) for h in all_hist), strict=True), strict=True):
        ref, *bands = data
        lows, highs = bands[::2], bands[1::2]
        need(all(a <= b for a, b in zip(lows, [*lows[1:], ref], strict=True))
             and all(a >= b for a, b in zip(highs, [*highs[1:], ref], strict=True)),
             "nested attainable envelopes contain the reference")
        for k, lo, hi in zip(cases, lows, highs, strict=True):
            if hi - lo > maxima[k][0]:
                maxima[k] = (hi - lo, c)
        if c in fixed_caps:
            cap = fixed_caps[c]
            anchor = old_periods["summer"]["at_caps"][cap]
            need(Q(ref, WH_SCALE) == Q(anchor["native_Wh"])
                 and Q(highs[0]-ref, WH_SCALE) == Q(anchor["bias_Wh"]["900"]),
                 "exact original native energy and mean-only upper bound")
            anchors[cap] = {"native_Wh": Q(ref, WH_SCALE), "summary_envelopes_Wh": {
                k: [Q(a, WH_SCALE), Q(b, WH_SCALE)] for k, a, b in zip(cases, lows, highs, strict=True)}}
        tape.update(("|".join(map(str, (c, *data))) + "\n").encode("ascii"))
    return {"study": plan["study"], "freeze_sha256": pin, "accepted_quarter_hours": sum(counts.values()),
            "native_bins": samples, "accepted_by_month": dict(counts), "native_uncapped_Wh": Q(total, WH_SCALE),
            "knots_checked": len(knots), "curves_sha256": tape.hexdigest(), "at_caps_W": anchors, "summaries": {
                k: {"largest_width_Wh": Q(w, WH_SCALE), "first_maximizing_cap_W": Q(c, 1000),
                    "occupied_band_records": occupied[k], "maximum_occupied_bands_per_block": largest[k]}
                for k, (w, c) in maxima.items()}}


def main():
    from summaries import summaries

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    plan, old, ramp, earlier, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh export-summary study")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    stocks = collect(plan, blocks(load(parent.PARENT / "protocol.json"), ramp, earlier), summaries)
    result = describe(plan, old, earlier, stocks, args.freeze_sha256, sweep)
    path = OUT / "study.json"
    if args.action == "capture":
        claim(path, result)
    else:
        need(path.read_bytes() == encoded(result), "byte-identical export-summary replay")
    print(digest(path))


if __name__ == "__main__":
    main()
