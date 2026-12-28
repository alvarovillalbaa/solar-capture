"""Join two archived cell charge envelopes with TalTech cyclic charge bounds."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from math import ceil
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ROOT = OWNER.parent
STANDBY = HERE.with_name("pv-slew-standby-grid-v1")
SOLAR = OWNER/"docs/results/2026/12-03/pv-slew-standby-grid-verification.json"
EN02 = ROOT/"storage-density"
CHARGE = EN02/"docs/results/2026/12-03/hakadi-charge-power-verification.json"
CELL_RESULT = EN02/"successors/hakadi-charge-power-v1/results/study.json"
FREEZE = HERE/"freeze.json"
OUT = HERE/"results"

sys.path.insert(0,str(STANDBY))
import run_standby as standby
from run_standby import claim, digest, encoded, greatest, load, need, restore


def bind():
    plan = load(HERE/"protocol.json")
    need(digest(SOLAR) == plan["dispatch_receipt_sha256"] and digest(CHARGE) == plan["charge_receipt_sha256"],
         "pinned solar and storage evidence")
    solar,charge = load(SOLAR),load(CHARGE)
    need(solar["status"] == solar["independent_audit"]["status"] == charge["status"] == charge["independent_audit"]["status"] == "PASS"
         and solar["byte_identical_replay"] and charge["exact_replay"], "both producer proofs verified")
    need(charge["files_sha256"][str(CELL_RESULT.relative_to(EN02))] == charge["study_sha256"], "pinned cell result identity")
    sources = solar["files_sha256_from_research_root"] | {str(SOLAR.relative_to(ROOT)):digest(SOLAR),
              str(CHARGE.relative_to(ROOT)):digest(CHARGE),str(CELL_RESULT.relative_to(ROOT)):charge["study_sha256"]}
    for path,expected in sources.items():
        src = ROOT/path
        need(src.is_relative_to(ROOT) and src.resolve() == src and digest(src) == expected, "confined pinned producer input")
    _,inputs,prior,proposals,method = standby.bind()
    past = STANDBY/"results/study.json"
    need(load(STANDBY/"freeze.json") == method and digest(STANDBY/"freeze.json") == solar["freeze_sha256"]
         and digest(past) == solar["study_sha256"], "same solar basis without standby")
    cells = load(CELL_RESULT)
    need(cells["freeze_sha256"] == charge["freeze_sha256"], "same measured charge capture")
    names = ("protocol.json","README.md","run_charge_join.py","audit_charge_join.py","verify_export.py")
    freeze = {"study":plan["study"],"source_sha256":sources,"files_sha256":{n:digest(HERE/n) for n in names}}
    return plan,inputs,prior,proposals,cells,freeze


def invert(values, required):
    """Find the least rating whose clipped total reaches the requested sum."""
    if required <= 0:
        return Q(0)
    counts = Counter(v for v in values if v > 0)
    remaining = sum(counts.values())
    previous = 0
    for level,count in sorted(counts.items()):
        gain = remaining*(level-previous)
        if gain >= required:
            return previous+Q(required,remaining)
        required -= gain
        previous = level
        remaining -= count
    raise ValueError("registered cyclic service exceeds all available charge")


def requirements(analysis, paths):
    cards = []
    for key, raw in sorted(analysis.raw.items()):
        path,scale = paths[key]
        debit = -sum(x for x in path if x < 0)
        fixed = invert(path,debit)*360/(scale*analysis.eta)
        _,roof = greatest([min(analysis.cap,g+analysis.power) for g in raw],analysis.ramp)
        need(analysis.energy[key][1] <= sum(roof), "registered export floor within the ramp roof")
        compatible = sum(min(g,u) for g,u in zip(raw,roof,strict=True))
        extra = max(Q(0),analysis.energy[key][1]-compatible)
        surplus = [max(0,g-u) for g,u in zip(raw,roof,strict=True)]
        relaxed = invert(surplus,extra/analysis.eta)/1000
        need(0 <= relaxed <= fixed <= Q(analysis.power,1000), "nested necessary charge ratings")
        cards.append({"run":key,"fixed_AC_minimum_W":fixed,"retuned_AC_necessary_W":relaxed})
    return cards


def compare(plan, cells, power, bound):
    eta = Q(plan["charge_efficiency"])
    pair = cells["asynchronous_series_pair_upper"]
    thresholds = {"fixed_exports":bound[0],"retuned_relaxation":bound[1],"full_converter_rating":power}
    result = {}
    for key,title in (("instantaneous_terminal_upper_W","instantaneous"),("ten_second_terminal_upper_W","ten_second_mean")):
        cell_limit = Q(pair[key])
        necessary = {k:ceil(v*eta/cell_limit) for k,v in thresholds.items()}
        cases = []
        for n in plan["previous_string_counts"]:
            ceiling = n*cell_limit/eta
            cases.append({"strings":n,"AC_upper_W_before_converter":ceiling,
                          "excluded_services":[k for k,v in thresholds.items() if ceiling < v]})
        result[title] = {"series_pair_terminal_upper_W":cell_limit,"minimum_strings":necessary,"prior_counts":cases}
    return result


def evaluate(plan, inputs, prior, proposals, cells, marker):
    analysis,paths = restore(inputs,prior,proposals,literal=False)
    need(analysis.eta == Q(plan["charge_efficiency"])**2, "same converter coefficients")
    records = requirements(analysis,paths)
    limits = [max(p[k] for p in records) for k in ("fixed_AC_minimum_W","retuned_AC_necessary_W")]
    power = Q(analysis.power,1000)
    return marker | {"runs":records,"charge_and_discharge_efficiency":plan["charge_efficiency"],
                     "discharge_rating_AC_W":power,"maximum_fixed_need_W":limits[0],"maximum_retuned_lower_W":limits[1],
                     "comparison":compare(plan,cells,power,limits)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs,method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh charge-envelope join")
        claim(FREEZE,method)
        print(digest(FREEZE))
        return
    need(load(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned charge-join method")
    marker = {"study":method["study"],"freeze_sha256":args.freeze_sha256}
    first,study = OUT/"first-attempt.json",OUT/"study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first,marker)
        claim(study,evaluate(*inputs,marker))
        print(digest(study))
        return
    need(load(first) == marker and digest(study) == args.study_sha256, "pinned charge-join result")
    if args.action == "replay":
        need(study.read_bytes() == encoded(evaluate(*inputs,marker)), "byte-identical charge-join replay")
        print(args.study_sha256)
    else:
        from audit_charge_join import audit
        sys.stdout.buffer.write(encoded(audit(*inputs,load(study),marker)|{"study_sha256":args.study_sha256}))


if __name__ == "__main__":
    main()
