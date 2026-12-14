"""Seal, adjudicate and replay unrestricted native-grid PV export."""

import argparse
from fractions import Fraction as Q
import gzip
import json
from pathlib import Path
import sys

from certificates import export_minorant, target_weight, upper_export

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
LOSSES = HERE.with_name("pv-slew-losses-v1")
CORRECTION = HERE.with_name("pv-slew-losses-v1-0-1")
RECEIPT = OWNER/"docs/results/2026/11-28/pv-slew-losses-verification.json"
FREEZE = HERE/"freeze.json"
OUT = HERE/"results"
METHOD = ("README.md","protocol.json","certificates.py","run_dispatch.py","propose.py",
          "audit_dispatch.py","tests/test_dispatch.py")

sys.path.insert(0,str(LOSSES))
from run_losses import WH, bind as bind_losses, claim, days, digest, encoded, greatest, load, need, raw_traces
from losses import forward


def bind():
    plan = load(HERE/"protocol.json")
    need(digest(RECEIPT)==plan["prior_receipt_sha256"], "pinned owner loss receipt")
    receipt = load(RECEIPT)
    need(receipt["status"]=="PASS" and all(digest(OWNER/p)==h for p,h in receipt["files_sha256"].items()),
         "same audited facts and preserved first outcome")
    _,ramp,source,compact,clipping,stock,ratings,loss_freeze = bind_losses()
    prior = load(LOSSES/"results/study.json")
    corrected = load(CORRECTION/"results/study.json")
    need(load(LOSSES/"freeze.json")==loss_freeze and
         prior["status"]==corrected["status"]=="PASS" and
         receipt["published_scientific_counts_version"]==corrected["study"],
         "corrected full recovery baseline")
    for eta in plan["efficiencies"]:
        remaining = sum(Q(r["results"][plan["arm"]][eta]["witness_loss_Wh"])>0 for r in prior["rows"])
        need(remaining==plan["expected_nonfull_runs_by_efficiency"][eta]==
             len(prior["rows"])-corrected["summary"][plan["arm"]][eta]["full_runs_witnessed"],
             "same nonfull case cohort")
    freeze = {"study":plan["study"],"prior_receipt_sha256":plan["prior_receipt_sha256"],
              "projection_sha256":digest(source),"files_sha256":{n:digest(HERE/n) for n in METHOD}}
    return plan,ramp,source,compact,clipping,stock,ratings,prior,corrected,freeze


def marker(freeze, pin):
    need(digest(FREEZE)==pin and load(FREEZE)==freeze, "externally pinned dispatch study")
    return {"study":freeze["study"],"freeze_sha256":pin,"exclusive_first_capture":True}


def candidates(plan, observed, stock, prior, ratings):
    cap,*_ = ratings
    for (day,start,raw,_),old in zip(raw_traces(observed,stock["rows"]),prior["rows"],strict=True):
        target = sum(min(g,cap) for g in raw)
        need((day,start,len(raw),target)==(old["date"],old["start_quarter"],old["bins"],old["target_mW_bins"]),
             "literal inherited run support and target")
        for eta in plan["efficiencies"]:
            old_case = old["results"][plan["arm"]][eta]
            if Q(old_case["witness_loss_Wh"])>0:
                yield [day,start,eta],raw,target,old_case


def adjudicate(plan, raw, target, old, ratings, eta, proposal):
    trial_margin = None
    mix = exact_dual = None
    upper = Q(old["witness_loss_Wh"])
    lower = Q(old["necessary_loss_Wh"])
    if proposal["status"]=="PROPOSED":
        scale = plan["microwatts_per_milliwatt"]
        cap,step,power,capacity,initial,_ = ratings
        _,q = greatest(tuple(min(cap,g) for g in raw),step)
        gaps = [g-e for g,e in zip(raw,q,strict=True)]
        base = sum(q)
        for margin in plan["candidate_margins_microwatts"]:
            path = export_minorant(proposal["export_microwatts"],raw,scale,margin,ratings,greatest)
            local = target_weight(sum(path),base,scale,target)
            delta = [v-b*scale for v,b in zip(path,q,strict=True)]
            if forward(gaps,delta,scale,local.denominator,power,capacity,initial,eta,local.numerator):
                candidate_loss = (Q(target-base)-local*Q(sum(delta),scale))/WH
                need(candidate_loss>=0,"candidate truncated to energy target")
                if candidate_loss<upper:
                    upper,trial_margin,mix = candidate_loss,margin,local
                break
        exact_dual = upper_export(raw,ratings,eta,proposal["dual_integers"],plan["dual_denominator"])
        lower = max(lower,(target-exact_dual)/WH)
    need(lower<=upper,"universal bound encloses feasible dispatch")
    return {"universal_loss_lower_Wh":lower,"feasible_loss_upper_Wh":upper,
            "export_mix":mix,"round_down_margin_microwatts":trial_margin,"dual_upper_mW_bins":exact_dual,
            "classification":"FULL" if not upper else "EXCLUDED" if lower>0 else "OPEN"}


def summarize(plan, corrected, rows):
    report = {}
    for eta in plan["efficiencies"]:
        selected = [r for r in rows if r["case"][2]==eta]
        retained = corrected["summary"][plan["arm"]][eta]["full_runs_witnessed"]
        full = sum(r["classification"]=="FULL" for r in selected)
        report[eta] = {
            "prior_full_recovery":retained,"new_full_recovery":full,"all_full_recoveries":retained+full,
            "all_exclusions":sum(r["classification"]=="EXCLUDED" for r in selected),
            "open":sum(r["classification"]=="OPEN" for r in selected),
            "seasonal_loss_lower_Wh":sum(Q(r["universal_loss_lower_Wh"]) for r in selected),
            "seasonal_loss_upper_Wh":sum(Q(r["feasible_loss_upper_Wh"]) for r in selected),
        }
    return report


def compute(plan, observed, stock, ratings, prior, corrected, proposals, claim_marker):
    rows = []
    for (key,raw,target,old),trial in zip(candidates(plan,observed,stock,prior,ratings),proposals["cases"],strict=True):
        need(trial["case"]==key and trial["status"] in ("PROPOSED","FAILED"),"same source proposal role")
        rows.append({"case":key,"target_mW_bins":target,"sample_count":len(raw),
                     **adjudicate(plan,raw,target,old,ratings,Q(key[2]),trial)})
    return {"status":"PASS",**claim_marker,"rows":rows,"summary":summarize(plan,corrected,rows)}


def verified_inputs(freeze,pin,study_sha,proposal_sha):
    claim_marker = marker(freeze,pin)
    study = OUT/"study.json"
    proposals = OUT/"proposals.json.gz"
    need(load(OUT/"first-attempt.json")==claim_marker and digest(study)==study_sha and
         digest(proposals)==proposal_sha,"externally pinned dispatch capture and candidates")
    return claim_marker,load(study),json.loads(gzip.decompress(proposals.read_bytes()))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("seal","replay"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    cli.add_argument("--proposal-sha256")
    args = cli.parse_args()
    plan,ramp,_,compact,clipping,stock,ratings,prior,corrected,freeze = bind()
    if args.mode=="seal":
        need(not OUT.exists(),"fresh full-profile study")
        claim(FREEZE,freeze)
        print(digest(FREEZE))
        return
    claim_marker,_,trials = verified_inputs(freeze,args.freeze_sha256,args.study_sha256,args.proposal_sha256)
    replay = compute(plan,days(ramp,compact,clipping),stock,ratings,prior,corrected,trials,claim_marker)
    need((OUT/"study.json").read_bytes()==encoded(replay),"byte-identical standard-library dispatch replay")
    print(digest(OUT/"study.json"))


if __name__=="__main__":
    main()
