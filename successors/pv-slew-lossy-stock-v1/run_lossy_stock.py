"""Size charge power and common reserve for fixed above-cap export profiles."""

import argparse
from collections import Counter
from fractions import Fraction as Q
import gzip
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
WORKSPACE = OWNER.parent
PARENT = HERE.with_name("pv-slew-free-dispatch-v1")
RECEIPT = OWNER/"docs/results/2026/11-28/pv-slew-free-dispatch-verification.json"
EXPORT = PARENT/"results/export-manifest.json"
FREEZE = HERE/"freeze.json"
OUT = HERE/"results"
FILES = ("protocol.json","README.md","run_lossy_stock.py","audit_lossy_stock.py","tests/test_lossy_stock.py")

sys.path.insert(0,str(PARENT))
import run_dispatch as dispatch
from certificates import export_minorant
from run_dispatch import WH, claim, digest, encoded, greatest, load, need, raw_traces
from run_losses import guide, local_profile, rescale_envelopes


def bind():
    plan = load(HERE/"protocol.json")
    need(digest(RECEIPT)==plan["dispatch_receipt_sha256"] and digest(EXPORT)==plan["dispatch_export_sha256"],
         "pinned dispatch proof and input inventory")
    receipt = load(RECEIPT)
    paths = load(EXPORT)["files_sha256_from_research_root"]
    need(receipt["status"]=="PASS" and
         all(digest(WORKSPACE/p)==h for p,h in paths.items()) and
         all(digest(OWNER/p)==h for p,h in receipt["files_sha256"].items()),"verified frozen schedules and data")
    src_plan,ramp,source,compact,clipping,stock,ratings,prior,_,freeze = dispatch.bind()
    eta = Q(plan["charge_efficiency"])*Q(plan["discharge_efficiency"])
    need(load(PARENT/"freeze.json")==freeze and digest(PARENT/"freeze.json")==receipt["freeze_sha256"]
         and str(eta) in src_plan["efficiencies"] and src_plan["arm"]==plan["topology"]
         and len(stock["rows"])==len(prior["rows"])==plan["run_count"],"same above-cap system and bulk efficiency")
    path = PARENT/"results/study.json"
    saved = load(path)
    proposals = json.loads(gzip.decompress((PARENT/"results/proposals.json.gz").read_bytes()))
    frozen = {"study":plan["study"],"dispatch_receipt_sha256":plan["dispatch_receipt_sha256"],
              "dispatch_export_sha256":plan["dispatch_export_sha256"],"dispatch_study_sha256":digest(path),
              "files_sha256":{p:digest(HERE/p) for p in FILES}}
    return plan, (src_plan,ramp,source,compact,clipping,stock,ratings,prior,saved,proposals,eta), frozen


def profiles(inputs, independently=False):
    p,ramp,source,compact,clipping,stock,ratings,prior,saved,proposals,eta = inputs
    cap,step,power,_,_,half = ratings
    if independently:
        from audit_losses import reconstruct
        from run_stock import cones,literal_days
        observed,cone = literal_days(source,compact,clipping),cones
    else:
        observed,cone = dispatch.days(ramp,compact,clipping),greatest
    updated = {tuple(r["case"]):r for r in saved["rows"]}
    trials = {tuple(r["case"]):r for r in proposals["cases"]}
    loss_plan = load(HERE.with_name("pv-slew-losses-v1")/"protocol.json")
    used = set()
    for (date,start,raw,meta),old in zip(raw_traces(observed,stock["rows"]),prior["rows"],strict=True):
        key = date,start,str(eta)
        clips = tuple(min(cap,g) for g in raw)
        lo,hi = rescale_envelopes(clips,cap,step,cone)
        case = old["results"][p["arm"]][str(eta)]
        update = updated.get(key)
        if update is not None:
            used.add(key)
            need(update["sample_count"]==len(raw) and update["target_mW_bins"]==sum(clips),"same revised native run")
        if update is not None and (margin := update["round_down_margin_microwatts"]) is not None:
            scale = p["microwatts_per_milliwatt"]
            values = trials[key]["export_microwatts"]
            if independently:
                limiting = [max(0,min(cap*scale,(raw_i+power)*scale,y-margin))
                            for raw_i,y in zip(raw,values,strict=True)]
                target = cone(limiting,step*scale)[1]
            else:
                target = export_minorant(values,raw,scale,margin,ratings,greatest)
            mix = Q(update["export_mix"])
            delta = [y-x*scale for y,x in zip(target,lo,strict=True)]
            method = "revised"
            want = Q(update["feasible_loss_upper_Wh"])
        else:
            shift = Q(meta["guide_shift_scaled"])
            if independently:
                scale,delta = reconstruct(clips,lo,hi,cap,power,step,half,shift)
            else:
                scale,delta = local_profile(lo,hi,guide(clips,half),cap,power,shift,4*half)
            mix = Q(case["coefficient_ticks"][0],loss_plan["grid"])
            method = "inherited"
            want = Q(case["witness_loss_Wh"])
        denominator = scale*mix.denominator
        gaps = []
        last = None
        for g,q,d in zip(raw,lo,delta,strict=True):
            e = q*denominator+d*mix.numerator
            need(0<=e<=cap*denominator and (last is None or abs(e-last)<=step*denominator),
                 "retained cap and slew")
            gaps.append(g*denominator-e)
            last = e
        actual = Q(sum(clips)-sum(raw),WH)+Q(sum(gaps),denominator*WH)
        need(actual==want and (update is None or want==Q(update["feasible_loss_upper_Wh"]))
             and max(0,-min(gaps))<=power*denominator,"same certified export and converter restriction")
        yield (date,start),method,denominator,gaps,actual
    need(used=={key for key in updated if key[-1]==str(eta)},"every revised run counted")


def charger(gaps,den,eta):
    positive = Counter(x for x in gaps if x>0)
    demand = Q(-sum(x for x in gaps if x<0))/eta
    if not demand:
        return Q(0)
    count = sum(positive.values())
    old = supplied = 0
    for level,mult in sorted(positive.items()):
        added = (level-old)*count
        if supplied+added>=demand:
            return (old+(demand-supplied)/count)/(1000*den)
        supplied += added
        count -= mult
        old = level
    raise ValueError("fixed export cannot close with unlimited charge power")


def increments(gaps,den,eta,charge_W):
    limit = charge_W*1000*den
    n,d = limit.numerator,limit.denominator
    return [d*x*eta.denominator if x<0 else min(d*x,n)*eta.numerator for x in gaps], den*d*eta.denominator*WH


def prefix_bounds(samples):
    now = low = peak = drop = 0
    low_ix = peak_ix = 0
    biggest = (0,0)
    for i,x in enumerate(samples,1):
        now += x
        if now<low:
            low,low_ix = now,i
        if peak-now>drop:
            drop,biggest = peak-now,(peak_ix,i)
        if now>peak:
            peak,peak_ix = now,i
    return (-low,peak-now,drop,now), (low_ix,peak_ix,biggest)


def stock_cut(gaps,den,eta,rating):
    path,scale = increments(gaps,den,eta,rating)
    (a,b,d,net),cuts = prefix_bounds(path)
    need(net>=0,"enough AC charge for a closed run at the common rating")
    return {"opening_floor_Wh":Q(a,scale),"headroom_floor_Wh":Q(b,scale),"range_floor_Wh":Q(d,scale),
            "unclipped_terminal_gain_Wh":Q(net,scale),"cut_indices":cuts}


def evaluate(plan,inputs,marker):
    eta = inputs[-1]
    stop = Q(inputs[6][2],1000)
    cohort = tuple(profiles(inputs))
    minimums = [charger(gaps,den,eta) for _,_,den,gaps,_ in cohort]
    start = max(minimums)
    need(0<=start<=stop,"inherited rating covers the common minimum")
    ratings = dict(zip(plan["charge_ratings"],(start,(start+stop)/2,stop),strict=True))
    rows = []
    for ((date,quarter),kind,den,gaps,loss),charge in zip(cohort,minimums,strict=True):
        rows.append({"date":date,"start_quarter":quarter,"profile":kind,"bins":len(gaps),
                     "retained_export_loss_Wh":loss,"minimum_AC_charge_W":charge,
                     "mandatory_AC_discharge_W":Q(max(0,-min(gaps)),1000*den),
                     "ratings":{k:stock_cut(gaps,den,eta,p) for k,p in ratings.items()}})
    summary = {}
    de = Q(plan["discharge_efficiency"])
    peaking = max(r["mandatory_AC_discharge_W"] for r in rows)
    for k,p in ratings.items():
        a,b,d = (max(r["ratings"][k][field] for r in rows)
                 for field in ("opening_floor_Wh","headroom_floor_Wh","range_floor_Wh"))
        capacity = max(a+b,d)
        summary[k] = {"AC_charge_W":p,"usable_deliverable_Wh":capacity,
                      "common_opening_interval_deliverable_Wh":[a,capacity-b],
                      "terminal_usable_Wh":capacity/de,
                      "maximum_interval_drawdown_Wh":d}
    return marker | {"units":{"stock":"Wh","power":"W","native_interval":"s"},
                     "native_interval_s":10,"charge_efficiency":Q(plan["charge_efficiency"]),
                     "discharge_efficiency":de,"topology":plan["topology"],
                     "scope":"frozen_full_preview_export_profiles",
                     "mandatory_AC_discharge_W":peaking,"terminal_discharge_W":peaking/de,
                     "retained_export_loss_Wh":sum(r["retained_export_loss_Wh"] for r in rows),
                     "ratings":summary,"rows":rows}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan,inputs,freeze = bind()
    if args.action=="seal":
        need(not OUT.exists(),"fresh lossy stock study")
        claim(FREEZE,freeze)
        print(digest(FREEZE))
        return
    need(digest(FREEZE)==args.freeze_sha256 and load(FREEZE)==freeze,"pinned lossy stock method")
    marker = {"study":plan["study"],"freeze_sha256":args.freeze_sha256,"dispatch_study_sha256":freeze["dispatch_study_sha256"]}
    first,study = OUT/"first-attempt.json",OUT/"study.json"
    if args.action=="capture":
        OUT.mkdir()
        claim(first,marker)
    else:
        need(load(first)==marker and digest(study)==args.study_sha256,"pinned first lossy stock outcome")
    if args.action=="audit":
        from audit_lossy_stock import audit
        checked = audit(plan,inputs,load(study),marker)
        sys.stdout.buffer.write(encoded(checked | {"study_sha256":args.study_sha256}))
        return
    result = evaluate(plan,inputs,marker)
    if args.action=="capture":
        claim(study,result)
    else:
        need(study.read_bytes()==encoded(result),"byte-identical lossy stock replay")
    print(digest(study))


if __name__=="__main__":
    main()
