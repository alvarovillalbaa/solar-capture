"""Audit exact converter cuts and reconstruct each stock trajectory."""

import argparse
from collections import defaultdict
from fractions import Fraction as Q
import sys

from run_converter import PARENT, admitted, bind, case_keys, encoded, name, need, outcome, trace_cases

sys.path.insert(0, str(PARENT))
from audit_slew import cones, literal_days
sys.path.pop(0)


def check_energy_cut(values, cut, target):
    numerator, scale = cut.numerator, cut.denominator
    residual = sum(max(0, x*scale-numerator) for x in values)
    if cut:
        need(residual == target*scale and (target > 0 or max(values)*scale == numerator),
             "tight energy cut with strict failure below it")
    else:
        need(residual <= target, "zero converter power satisfies this energy cut")


def check_path(row, observed, q, p, cap, step, width):
    source_total = sum(observed)
    cuts = {kind: Q(value)*width*1000 for kind, value in row["lower_cuts_W"].items()}
    need(cuts["pointwise"] == Q(max(high-low for low, high in zip(q,p,strict=True)), 2),
         "sharp pointwise cut over the complete observation run")
    check_energy_cut(p, cuts["lower_energy"], source_total)
    check_energy_cut([cap-v for v in q], cuts["upper_energy"], cap*len(observed)-source_total)
    peak = Q(row["converter_W"])*width*1000
    need(peak == max(cuts.values()), "largest of three verified lower cuts")
    weight = Q(row["weight_on_upper"])
    need(0 <= weight <= 1, "valid constant interpolation weight")
    b, base = peak.numerator, peak.denominator
    beta, denom = weight.numerator, weight.denominator
    scale = base*denom
    max_exchange = 0
    last = None
    stock = low = high = 0
    discharge = charge = min_discharge = min_charge = forced = 0
    for obs, low_cone, high_cone in zip(observed, q, p, strict=True):
        minimum = max(0, high_cone*base-b)
        maximum = min(cap*base, low_cone*base+b)
        need(minimum <= maximum, "nonempty converter tube")
        export = minimum*(denom-beta)+maximum*beta
        exchange = obs*scale-export
        max_exchange = max(max_exchange, abs(exchange))
        need(0 <= export <= cap*scale and abs(exchange) <= b*denom and
             (last is None or abs(export-last) <= step*scale), "feasible export, converter and ramp")
        last = export
        stock += exchange
        low, high = min(low, stock), max(high, stock)
        # An interval deficit equals a prefix difference of each forced drift.
        charge += obs*base-maximum
        discharge += minimum-obs*base
        forced = max(forced, charge-min_charge, discharge-min_discharge)
        min_charge = min(min_charge, charge)
        min_discharge = min(min_discharge, discharge)
    need(stock == 0 and max_exchange == b*denom, "zero net stock with exact realized peak")
    witnesses = [Q(low,scale*360000), Q(high,scale*360000)]
    limit = Q(forced, base*360000)
    need(list(map(Q,row["relative_stock_Wh"])) == witnesses and
         Q(row["capacity_lower_Wh_at_run_power"]) == limit <= witnesses[1]-witnesses[0],
         "independent stock extremes and interval capacity lower bound")
    need(row["available_mW_bins"] == source_total and row["unbuffered_mW_bins"] == sum(q),
         "independently reconciled baseline energies")
    return witnesses, limit


def audit(protocol, plan, source, compact, clipping, baseline, study, marker):
    need(study["status"] == "PASS" and all(study[k] == v for k,v in marker.items()),
         "same externally bound converter result")
    trials = trace_cases(plan, literal_days(source, compact, clipping))
    groups = defaultdict(list)
    positions = 0
    for trial, row in zip(trials, study["rows"], strict=True):
        date, start, key, a, cap, step, width = trial
        label = name(key)
        need((date,start,label,len(a)) == (row["date"],row["start_quarter"],row["case"],row["bins"]),
             "independent timestamp support")
        _, q = cones(a, step)
        _, deficit = cones([cap-x for x in a], step)
        p = [cap-z for z in deficit]
        extrema, capacity = check_path(row, a, q, p, cap, step, width)
        groups[label].append((date,start,Q(row["converter_W"]),extrema,capacity,row["lower_cuts_W"],
                              sum(a),sum(q)))
        positions += len(a)
    need(set(groups) == set(map(name,case_keys(plan))) == set(study["cases"]), "complete case grid")
    parent = baseline["periods"]["summer"]["cases"]
    for key, entries in groups.items():
        need(len(entries)==protocol["source_runs"], "identical run cohort in every case")
        total = Q(sum(a[6] for a in entries), 360000)
        native = Q(sum(a[7] for a in entries), 360000)
        capacity = max(e[3][1] for e in entries) - min(e[3][0] for e in entries)
        initial_stock = max(-e[3][0] for e in entries)
        power = max(e[2] for e in entries)
        b = study["cases"][key]
        need(tuple(map(Q,(b["common_min_converter_W"],b["common_initial_stock_Wh"],b["common_usable_witness_Wh"],
                          b["maximum_run_upper_Wh_at_run_power"],b["maximum_run_lower_Wh_at_run_power"]))) ==
             (power,initial_stock,capacity,max(e[3][1]-e[3][0] for e in entries),max(e[4] for e in entries)),
             "independent common converter and sufficient same-initial-stock capacity")
        need(b["limiting_runs"] == [[e[0],e[1]] for e in entries if e[2] == power and power>0] and
             b["positive_power_runs"] == sum(e[2]>0 for e in entries) and
             b["binding_positive_cut_counts"] == {
                 k:sum(Q(e[5][k])==e[2]>0 for e in entries) for k in ("pointwise","lower_energy","upper_energy")
             }, "independent binding runs and cut counts")
        need(Q(b["cap_only_Wh"]) == Q(parent[key]["cap_only_Wh"]) == total and
             Q(b["unbuffered_Wh"]) == Q(parent[key]["symmetric_Wh"]) == native and
             Q(b["recovered_Wh"]) == total-native, "same cap-only and unbuffered accounting")
    return {"status": "PASS", "traces_verified": len(study["rows"]), "export_and_stock_positions_verified": positions,
            "minimal_power_cuts_checked": 3*len(study["rows"]), "common_cases_verified": len(groups),
            "accepted_quarters": baseline["periods"]["summer"]["admitted_quarters"],
            "native_source_bins": baseline["total_native_bins"]}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    args = cli.parse_args()
    protocol, plan, _, source, compact, clipping, baseline, freeze = bind()
    marker = admitted(freeze,args.freeze_sha256)
    study = outcome(marker,args.study_sha256)
    report = audit(protocol,plan,source,compact,clipping,baseline,study,marker)
    print(encoded(report | {"study_sha256": args.study_sha256}).decode(), end="")


if __name__ == "__main__":
    main()
