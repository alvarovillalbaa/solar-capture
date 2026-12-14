"""Freeze and replay the lossy PV smoothing comparison."""

import argparse
from fractions import Fraction as Q
from pathlib import Path
import sys

from losses import WH, bracket, discharge_bound, local_profile, lower_loss

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
LOCAL = HERE.with_name("pv-slew-local-stock-v1")
RECEIPT = OWNER/"docs/results/2026/11-28/pv-slew-converter-verification.json"
FREEZE = HERE/"freeze.json"
OUT = HERE/"results"
FILES = ("README.md", "protocol.json", "losses.py", "run_losses.py",
         "audit_losses.py", "tests/test_losses.py")
ARMS = ("capped", "above_cap")

sys.path.insert(0,str(LOCAL))
from run_stock import bind as bind_stock, claim, days, digest, encoded, greatest, load, need, rescale_envelopes, runs
from local_stock import guide


def bind():
    plan = load(HERE/"protocol.json")
    need(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned previous converter and stock evidence")
    receipt = load(RECEIPT)
    need(receipt["status"]=="PASS" and all(digest(OWNER/path)==pin for path,pin in receipt["files_sha256"].items()),
         "unchanged previous owner evidence")
    reference = plan["efficiency_reference"]
    other = OWNER.parent/reference["path"]
    need(digest(other)==reference["sha256"] and
         load(other)["round_trip_efficiency"]==reference["round_trip_efficiency"]==plan["efficiencies"][0],
         "pinned EN-03 efficiency convention")
    stock_plan,ramp,source,compact,clipping,_,case,cap,step,stock_freeze = bind_stock()
    stock_path = LOCAL/"results/study.json"
    stock = load(stock_path)
    power = Q(stock["converter_W"])*1000
    capacity,initial = (Q(plan[x])*WH for x in ("capacity_Wh","fixed_initial_stock_Wh"))
    audited_range = stock["summary"]
    prior_initial = Q(audited_range["common_initial_stock_Wh"])
    prior_capacity = Q(audited_range["common_capacity_upper_Wh"])
    need(power.denominator==capacity.denominator==initial.denominator==1 and
         Q(plan["fixed_initial_stock_Wh"])>=prior_initial and
         Q(plan["capacity_Wh"])-Q(plan["fixed_initial_stock_Wh"])>=prior_capacity-prior_initial and
         plan["source_case"]==stock_plan["source_case"] and
         len(stock["rows"])==plan["run_count"] and load(LOCAL/"freeze.json")==stock_freeze and
         load(LOCAL/"results/audit.json")["study_sha256"]==digest(stock_path) and
         Q(case["cap_only_Wh"])==Q(stock["cap_only_Wh"]), "same certified native ratings and support")
    freeze = {"study":plan["study"],"stock_receipt_sha256":plan["parent_receipt_sha256"],
              "efficiency_reference":reference,"projection_sha256":digest(source),
              "files_sha256":{name:digest(HERE/name) for name in FILES}}
    ratings = cap,step,int(power),int(capacity),int(initial),stock_plan["guide_half_width_bins"]
    return plan,ramp,source,compact,clipping,stock,ratings,freeze


def admitted(freeze, pin):
    need(digest(FREEZE)==pin and load(FREEZE)==freeze,"externally pinned storage-loss method")
    return {"study":freeze["study"],"freeze_sha256":pin,"exclusive_first_capture":True}


def outcome(marker, pin):
    path = OUT/"study.json"
    need(load(OUT/"first-attempt.json")==marker and digest(path)==pin,"externally pinned loss outcome")
    return load(path)


def raw_traces(observed, source_rows):
    native = ((day,start,raw) for day,roster in observed for start,raw in runs(roster))
    for (day,start,raw), prior in zip(native,source_rows,strict=True):
        need((day,start,len(raw))==(prior["date"],prior["start_quarter"],prior["bins"]),
             "bound native run identity")
        yield day,start,raw,prior


def subtotal(rows, plan):
    grid = plan["grid"]
    summary = {}
    for arm in ARMS:
        summary[arm] = {}
        for eta in plan["efficiencies"]:
            items = [row["results"][arm][eta] for row in rows]
            full = sum(item["coefficient_ticks"][0]==grid for item in items)
            excluded = sum(Q(item["necessary_loss_Wh"])>0 for item in items)
            summary[arm][eta] = {
                "full_runs_witnessed":full, "full_runs_excluded":excluded,
                "full_runs_open":len(items)-full-excluded,
                "universal_necessary_loss_Wh":sum(Q(item["necessary_loss_Wh"]) for item in items),
                "witness_loss_Wh":sum(Q(item["witness_loss_Wh"]) for item in items),
                "family_loss_lower_Wh":sum(Q(row["unbuffered_loss_mW_bins"]*(grid-item["coefficient_ticks"][1]),WH*grid)
                                          for row,item in zip(rows,items,strict=True)),
            }
    return summary


def compute(plan, observed, stock, ratings, marker):
    cap,step,power,capacity,initial,half = ratings
    grid = plan["grid"]
    rows = []
    for day,start,raw,prior in raw_traces(observed,stock["rows"]):
        a = tuple(min(cap,x) for x in raw)
        q,p = rescale_envelopes(a,cap,step,greatest)
        shift = Q(prior["guide_shift_scaled"])
        scale,delta = local_profile(q,p,guide(a,half),cap,power,shift,4*half)
        unbuffered_loss = sum(a)-sum(q)
        need(sum(a)==prior["source_mW_bins"] and sum(delta)==unbuffered_loss*scale,
             "same cap-only energy from the registered local path")
        point,absolute,windows = discharge_bound(a,q,cap,power,step)
        headroom = sum(min(power,g-h) for g,h in zip(raw,a,strict=True))
        results = {}
        for arm,available in zip(ARMS,(a,raw),strict=True):
            gaps = [g-y for g,y in zip(available,q,strict=True)]
            last = 0
            cases = {}
            for eta in plan["efficiencies"]:
                lo,hi = bracket(gaps,delta,scale,grid,power,capacity,initial,Q(eta),last)
                last = lo
                necessary = lower_loss(point,absolute,headroom if arm=="above_cap" else 0,eta)
                witness = Q(unbuffered_loss*(grid-lo),WH*grid)
                need(necessary<=witness,"necessary energy bound and verified construction agree")
                cases[eta] = {"coefficient_ticks":[lo,hi],"necessary_loss_Wh":necessary,"witness_loss_Wh":witness}
            need(last==grid,"lossless limit reproduces the inherited schedule")
            results[arm] = cases
        rows.append({"date":day,"start_quarter":start,"bins":len(a),
                     "target_mW_bins":sum(a),"unbuffered_loss_mW_bins":unbuffered_loss,
                     "pointwise_mW_bins":point,"absolute_mW_bins":absolute,
                     "above_cap_mW_bins":headroom,"adjacent_windows":windows,"results":results})
    need(Q(sum(row["target_mW_bins"] for row in rows),WH)==Q(stock["cap_only_Wh"]),
         "same cap-only energy target across the 100 runs")
    return {"status":"PASS",**marker,"rows":rows,"summary":subtotal(rows,plan)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("seal","capture","replay"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan,ramp,_,compact,clipping,stock,ratings,freeze = bind()
    if args.mode=="seal":
        need(not OUT.exists(),"fresh losses successor")
        claim(FREEZE,freeze)
        print(digest(FREEZE))
        return
    marker = admitted(freeze,args.freeze_sha256)
    if args.mode=="capture":
        OUT.mkdir()
        claim(OUT/"first-attempt.json",marker)
    else:
        outcome(marker,args.study_sha256)
    study = compute(plan,days(ramp,compact,clipping),stock,ratings,marker)
    output = OUT/"study.json"
    if args.mode=="capture":
        claim(output,study)
    else:
        need(output.read_bytes()==encoded(study),"byte-identical loss replay")
    print(digest(output))


if __name__=="__main__":
    main()
