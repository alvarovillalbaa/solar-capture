"""Bind the observed TalTech support and replay exact export limits."""

import argparse
from array import array
from datetime import date
from fractions import Fraction as Q
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

from slew import aggregate, greatest, runs

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
CAP = HERE.with_name("pv-export-cap-bias-v1")
COMPACT = HERE.with_name("pv-compact-dispatch-exchange-v1")
sys.path.insert(0, str(CAP))
import run as cap_study
from run import digest, encoded, load, need

FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("README.md", "protocol.json", "slew.py", "run_slew.py", "audit_slew.py", "tests/test_slew.py")
CAP_RECEIPT = OWNER / "docs/results/2026/11-25/pv-export-cap-bias-verification.json"
COMPACT_RECEIPT = OWNER / "docs/results/2026/11-27/pv-compact-dispatch-exchange-verification.json"
WH_SCALE = 360000


def bind():
    plan = load(HERE / "protocol.json")
    for path, key in ((CAP_RECEIPT, "cap_study_receipt_sha256"),
                      (COMPACT_RECEIPT, "compact_exchange_receipt_sha256")):
        need(digest(path) == plan[key], f"pinned {path.name}")
        receipt = load(path)
        need(receipt["status"] == "PASS" and all(digest(OWNER / p) == h for p, h in receipt["files_sha256"].items()),
             f"unchanged verified evidence {path.name}")
    old = load(CAP / "protocol.json")
    old_freeze = load(CAP / "freeze.json")
    need(all(digest(CAP / name) == h for name, h in old_freeze["files_sha256"].items()), "same clipping workflow")
    _, ramp = cap_study.bind(old)
    power = cap_study.PARENT / "power.csv.gz"
    compact = load(COMPACT / "quarters.json")
    need(old["projection_sha256"] == compact["source"]["projection_sha256"]
         and old["native_seconds"] == plan["native_seconds"] == compact["source"]["native_seconds"],
         "same producer archive and resolution")
    clipping = load(CAP / "results/study.json")
    freeze = {"study": plan["study"], "cap_study_receipt_sha256": plan["cap_study_receipt_sha256"],
              "compact_exchange_receipt_sha256": plan["compact_exchange_receipt_sha256"],
              "projection_sha256": digest(power), "files_sha256": {p: digest(HERE / p) for p in FILES}}
    return plan, ramp, power, compact, clipping, freeze


def days(ramp, compact, previous):
    original_plan = load(cap_study.PARENT / "protocol.json")
    observed, counts = ramp.read_projection(original_plan)
    need(counts == previous["source_projection_counts"], "same source rows and missingness")
    for label, expected in compact["dates"]:
        data = observed[date.fromisoformat(label)]
        roster = []
        for k, row in enumerate(expected):
            start = k * 900
            block = tuple(data.get(t) for t in range(start, start + 901, 10))
            need((None in block) == (row is None), "compact support with right-hand observation")
            if row is None:
                roster.append(None)
                continue
            values = block[:-1]
            need([sum(values), min(values), max(values)] == row[:3], "same compact sum and attained extrema")
            roster.append(values)
        yield label, roster


def case_keys(plan):
    return tuple(product(plan["export_caps_W"], plan["slew_W_per_min"], plan["resolution_seconds"]))


def name(key):
    return "/".join(map(str, key))


def add_path(digest_state, values):
    packed = array("I", values)
    need(packed.itemsize == 4, "32-bit words for normalized ordered digest")
    if sys.byteorder == "big":
        packed.byteswap()
    digest_state.update(packed.tobytes())


def evaluate(plan, source, baseline, marker, solver=greatest):
    cases = case_keys(plan)
    caps, ramps, resolutions = (plan[key] for key in ("export_caps_W", "slew_W_per_min", "resolution_seconds"))
    traces = {key: (sha256(), sha256()) for key in cases}
    results = {}
    for day, quarters in source:
        need(len(quarters) == 95, "same complete and rejected day positions")
        count = len([p for p in quarters if p is not None])
        daily = {key: [0, 0, 0] for key in cases}
        segments = list(runs(quarters))
        for start, native in segments:
            for cap in caps:
                clipped = tuple(min(p, cap * 1000) for p in native)
                available = sum(clipped)
                for seconds in resolutions:
                    width = seconds // plan["native_seconds"]
                    need(width * plan["native_seconds"] == seconds and len(clipped) % width == 0,
                         "coarse bins use all source values")
                    ceiling = aggregate(clipped, width)
                    for ramp in ramps:
                        step, remainder = divmod(ramp * 1000 * width * width, 6)
                        need(remainder == 0, "integer ramp in sum units")
                        key = cap, ramp, seconds
                        up, sym = solver(ceiling, step)
                        header = f"{day}|{start}|{len(ceiling)}\n".encode("ascii")
                        for stamp, line in zip(traces[key], (up, sym), strict=True):
                            stamp.update(header)
                            add_path(stamp, line)
                        for i, total in enumerate((available, sum(up), sum(sym))):
                            daily[key][i] += total
        for cap, ramp in product(caps, ramps):
            runs_by_scale = [daily[cap, ramp, dt] for dt in resolutions]
            need(all(c[0] >= c[1] >= c[2] >= 0 for c in runs_by_scale)
                 and all(a[0] == b[0] and a[1] <= b[1] and a[2] <= b[2]
                         for a, b in zip(runs_by_scale, runs_by_scale[1:])), "same cap energy and nested ramp limits")
        results[day] = {"admitted_quarters": count, "runs": len(segments),
                        "energy_mW_bins": {name(key): amounts for key, amounts in daily.items()}}

    periods = {}
    for month, earlier in baseline["periods"].items():
        subset = [(d, v) for d, v in results.items() if month == "summer" or d.startswith(month)]
        positions = sum(row["admitted_quarters"] for _, row in subset)
        need(positions == earlier["accepted_quarter_hours"] and len(subset) == earlier["days"], "same exact clock census")
        estimates = {}
        for key in cases:
            cap, rate, resolution = key
            key_name = name(key)
            daily_totals = [(d, row["energy_mW_bins"][key_name]) for d, row in subset]
            cap_only, up, symmetric = (Q(sum(v), WH_SCALE) for v in zip(*(x for _, x in daily_totals), strict=True))
            need(cap_only == Q(earlier["at_caps"][str(cap)]["native_Wh"]), "static clipped energy parity")
            ref_key = name((cap, rate, plan["native_seconds"]))
            worst, biggest = max(((d, c[2] - results[d]["energy_mW_bins"][ref_key][2]) for d, c in daily_totals),
                                 key=lambda pair: pair[1])
            estimates[key_name] = {"cap_only_Wh": cap_only, "upward_only_Wh": up, "symmetric_Wh": symmetric,
                                   "symmetric_loss_Wh": cap_only - symmetric, "downward_limit_extra_loss_Wh": up - symmetric,
                                   "largest_daily_symmetric_overestimate_Wh": Q(biggest, WH_SCALE),
                                   "largest_daily_symmetric_overestimate_date": worst if biggest else None}
        periods[month] = {"dates": len(subset), "admitted_quarters": positions,
                          "contiguous_runs": sum(row["runs"] for _, row in subset), "cases": estimates}
    return {"study": marker["study"], "freeze_sha256": marker["freeze_sha256"],
            "total_native_bins": periods["summer"]["admitted_quarters"] * 90,
            "mW_bin_energy_fields": ["cap_only", "upward_only", "symmetric"], "dates": results, "periods": periods,
            "ordered_sha256": {name(k): dict(zip(("upward_only", "symmetric"), (h.hexdigest() for h in hashes)))
                               for k, hashes in traces.items()}}


def claim(path, value):
    with path.open("xb") as stream:
        stream.write(encoded(value))


def admit(expected, pin):
    need(digest(FREEZE) == pin and load(FREEZE) == expected, "externally pinned PV slew method")
    return {"study": expected["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    need(load(OUT / "first-attempt.json") == marker and digest(path) == pin, "externally pinned PV slew outcome")
    return load(path)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan, ramp, _, compact, clipping, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh PV slew study")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    result = evaluate(plan, days(ramp, compact, clipping), clipping, marker)
    path = OUT / "study.json"
    if args.action == "capture":
        claim(path, result)
    else:
        need(path.read_bytes() == encoded(result), "byte-identical PV slew replay")
    print(digest(path))


if __name__ == "__main__":
    main()
