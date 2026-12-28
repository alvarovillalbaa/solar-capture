"""Independent literal-source check of floating proposals and exact decisions."""

import argparse
from collections import defaultdict
from fractions import Fraction as Q

from run_dispatch import WH, bind, candidates, encoded, need, verified_inputs
from audit_losses import backward
from run_stock import cones, literal_days


def dual_bound(raw, ratings, eta, weights, denominator):
    cap,step,power,space,initial,_ = ratings
    n = len(raw)
    need(len(weights)==5*n-2 and all(type(y) is int and y>=0 for y in weights), "dual coordinate domain")
    export_residual = [denominator]*n
    stock_residual = [0]*(n+1)
    cash = 0
    for i,g in enumerate(raw):
        top,charge,discharge = weights[3*i:3*i+3]
        transient = eta.denominator*(top+charge)+discharge
        stock_residual[i] += transient
        stock_residual[i+1] -= transient
        export_residual[i] -= eta.numerator*charge+discharge
        cash += eta.numerator*(top*power+charge*g)+discharge*g
    for i in range(1,n):
        up,down = weights[3*n+2*(i-1):3*n+2*i]
        export_residual[i-1] += up-down
        export_residual[i] += down-up
        cash += step*(up+down)
    cash += sum(max(0,r)*min(cap,g+power) for r,g in zip(export_residual,raw,strict=True))
    cash += initial*(stock_residual[0]+stock_residual[-1])
    cash += space*sum(max(0,r) for r in stock_residual[1:-1])
    return Q(cash,denominator)


def audit(plan, observed, stock, ratings, prior, corrected, proposals, study, marker):
    need(study["status"]=="PASS" and all(study[k]==v for k,v in marker.items()), "same evidenced dispatch result")
    cap,step,power,_,_,_ = ratings
    scale = plan["microwatts_per_milliwatt"]
    cohort = candidates(plan,observed,stock,prior,ratings)
    count = defaultdict(int)
    grouped = defaultdict(list)
    for (key,raw,target,old),trial,record in zip(cohort,proposals["cases"],study["rows"],strict=True):
        need(key==trial["case"]==record["case"] and target==record["target_mW_bins"] and
             len(raw)==record["sample_count"], "same independently decoded run and target")
        eta = Q(key[2])
        lower = Q(old["necessary_loss_Wh"])
        upper = Q(old["witness_loss_Wh"])
        if trial["status"]=="PROPOSED":
            bound = dual_bound(raw,ratings,eta,trial["dual_integers"],plan["dual_denominator"])
            need(bound==Q(record["dual_upper_mW_bins"]), "independent exact dual and box arithmetic")
            lower = max(lower,(target-bound)/WH)
            count["dual_certificates_checked"] += 1
        else:
            need(trial["status"]=="FAILED" and record["dual_upper_mW_bins"] is None and
                 record["round_down_margin_microwatts"] is None, "retained unsuccessful proposal")
        margin = record["round_down_margin_microwatts"]
        if margin is not None:
            need(margin in plan["candidate_margins_microwatts"], "registered quantization margin")
            _,baseline = cones([min(cap,g) for g in raw],step)
            _,profile = cones([max(0,min(scale*cap,(g+power)*scale,z-margin))
                               for g,z in zip(raw,trial["export_microwatts"],strict=True)],scale*step)
            mix = Q(record["export_mix"])
            need(0<=mix<=1, "feasible interpolation coefficient")
            displacement = [e-q*scale for e,q in zip(profile,baseline,strict=True)]
            attained = Q(sum(baseline))+mix*Q(sum(displacement),scale)
            need(attained==min(Q(sum(profile),scale),target), "exact target truncation")
            realized = backward(baseline,displacement,raw,mix.numerator,mix.denominator,
                                scale,ratings,eta,reconstruct_path=True)
            need(realized is not None,"independent physical realization with exact closure")
            count["closing_profiles_checked"] += 1
            count["closing_sample_positions_checked"] += len(raw)
            candidate_loss = (target-attained)/WH
            need(0<=candidate_loss<upper, "new feasible profile improves the inherited loss witness")
            upper = candidate_loss
        need(lower<=upper and Q(record["universal_loss_lower_Wh"])==lower and
             Q(record["feasible_loss_upper_Wh"])==upper, "same independently certified seasonal contribution")
        expected = "FULL" if upper==0 else "EXCLUDED" if lower>0 else "OPEN"
        need(expected==record["classification"], "bound-driven classification")
        grouped[key[2]].append((lower,upper,expected))
        count["target_cases_checked"] += 1
    for eta in plan["efficiencies"]:
        baseline = corrected["summary"][plan["arm"]][eta]["full_runs_witnessed"]
        group = grouped[eta]
        labels = [state for _,_,state in group]
        report = study["summary"][eta]
        need(report["prior_full_recovery"]==baseline and report["new_full_recovery"]==labels.count("FULL") and
             report["all_full_recoveries"]==baseline+labels.count("FULL") and
             report["all_exclusions"]==labels.count("EXCLUDED") and report["open"]==labels.count("OPEN") and
             Q(report["seasonal_loss_lower_Wh"])==sum(r[0] for r in group) and
             Q(report["seasonal_loss_upper_Wh"])==sum(r[1] for r in group),
             "independent seasonal aggregation and prior carry-forward")
    return {"status":"PASS",**count}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256",required=True)
    cli.add_argument("--study-sha256",required=True)
    cli.add_argument("--proposal-sha256",required=True)
    args = cli.parse_args()
    plan,_,source,compact,clipping,stock,ratings,prior,corrected,freeze = bind()
    marker,study,proposals = verified_inputs(freeze,args.freeze_sha256,args.study_sha256,args.proposal_sha256)
    report = audit(plan,literal_days(source,compact,clipping),stock,ratings,prior,corrected,proposals,study,marker)
    print(encoded(report|{"study_sha256":args.study_sha256,"proposal_sha256":args.proposal_sha256}).decode(),end="")


if __name__=="__main__":
    main()
