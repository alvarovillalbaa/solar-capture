"""Exploratory exact channel alignment with one adjustment per source sample.

This follow-up fixes the inherited thermal coefficient after the relaxed
result. It uses the same eighteen neighborhoods and sensitivity bounds.
"""

import argparse
from fractions import Fraction as Q
import json
from pathlib import Path

from audit import archived
from lag import common, halfspace
from run import HERE, bind, digest, encode, need, read, verify


MAIN_PIN = "f498b0a8a76a223a3c51143ae6283d6a7e5a2c2dfb5d59a5e4d0fb35d6bc635f"
RESULT_PIN = "34bfea05faf152808bea35b26a175977908856913ab0105b2dfd4f9ec7c0f299"


def closure(powers, power_error, margin):
    count = 2*len(powers)
    graph = [[None]*count for _ in range(count)]
    for j in range(count):
        graph[j][j] = Q(1)
    for j,(p,q) in enumerate(powers):
        graph[2*j][2*j+1] = (q+power_error)/(p-power_error)
        graph[2*j+1][2*j] = (p+power_error)/(q-power_error)
        if j:
            for v in (2*j,2*j+1):
                graph[v-2][v],graph[v][v-2] = 1+margin,1/(1-margin)
    for k in range(count):
        for i in range(count):
            if graph[i][k] is None:
                continue
            for j in range(count):
                if graph[k][j] is not None:
                    step = graph[i][k]*graph[k][j]
                    if graph[i][j] is None or step<graph[i][j]:
                        graph[i][j] = step
    return None if any(graph[i][i]<1 for i in range(count)) else graph


def light_at(samples, index, shift, period):
    value = samples[index][1]
    adjacent = samples[index + (-1 if shift<0 else 1)][1]
    return value+Q(abs(shift),period)*(adjacent-value)


def denominator(samples, indexes, shift, gamma, widths, period):
    _,dg,dt = widths
    output = []
    for j in indexes:
        g = light_at(samples,j,shift,period)
        t = samples[j][2]
        temperature = [1+gamma*(t+delta-25) for delta in (-dt,dt)]
        output.append(((g-dg)*min(temperature),(g+dg)*max(temperature)))
    return output


def exact_neighborhood(samples,indexes,graph,widths,gamma,period):
    if graph is None:
        return []
    power_error = widths[0]
    powers = tuple(p for i in indexes for p in samples[i][3])
    result = []
    for lo,hi in ((-Q(period),Q(0)),(Q(0),Q(period))):
        d0,d1 = [denominator(samples,indexes,s,gamma,widths,period) for s in (lo,hi)]
        allowed = (lo,hi)
        for i,row in enumerate(graph):
            for j,ratio in enumerate(row):
                left,right = [(powers[j]-power_error)*e[i//2][0]-(powers[i]+power_error)*ratio*e[j//2][1]
                              for e in (d0,d1)]
                allowed = halfspace(allowed,left,right,lo,hi)
        if allowed is not None:
            if result and result[-1][1]==allowed[0]:
                result[-1] = (result[-1][0],allowed[1])
            else:
                result.append(allowed)
    return result


def construct(samples,indexes,graph,shift,gamma,widths,margin,period):
    dp,dg,dt = widths
    denominators = denominator(samples,indexes,shift,gamma,widths,period)
    powers = tuple(p for i in indexes for p in samples[i][3])
    low = [(p-dp)/denominators[j//2][1] for j,p in enumerate(powers)]
    high = [(p+dp)/denominators[j//2][0] for j,p in enumerate(powers)]
    scales = [min(graph[i][j]*u for i,u in enumerate(high)) for j in range(len(powers))]
    need(all(lo<=s<=hi for lo,s,hi in zip(low,scales,high,strict=True)),"realizable scale assignment")
    output = []
    for j,index in enumerate(indexes):
        scale = scales[2*j:2*j+2]
        p = powers[2*j:2*j+2]
        lower,upper = denominators[j]
        use = max(lower,*((w-dp)/s for w,s in zip(p,scale,strict=True)))
        need(use<=min(upper,*((w+dp)/s for w,s in zip(p,scale,strict=True))),"one denominator for both channels")
        g = light_at(samples,index,shift,period)
        t = samples[index][2]
        f = max(use/(g+dg),1+gamma*(t+dt-25))
        changed_t,changed_g = 25+(f-1)/gamma,use/f
        adjusted = [s*use for s in scale]
        need(abs(changed_g-g)<=dg and abs(changed_t-t)<=dt and
             all(abs(observed-candidate)<=dp for observed,candidate in zip(p,adjusted,strict=True)),
             "attained adjustments inside sensitivity bounds")
        if j:
            previous = scales[2*j-2:2*j]
            need(all(1-margin<=b/a<=1+margin for a,b in zip(previous,scale,strict=True)),"exact link continuity")
        output.append({"source_row":index,"ending_label":samples[index][0].isoformat(),
                       "irradiance_W_m2":changed_g,"module_C":changed_t,"powers_W":adjusted})
    return output


def evaluate(plan,pin):
    verify(plan,MAIN_PIN)
    outcome = HERE/"results/study.json"
    need(digest(outcome)==RESULT_PIN,"unchanged relaxed outcome")
    bound = bind(plan)
    samples = archived(bound)
    _,discovery,widths,gamma,_,margin = bound
    period = bound[0][0]["source_seconds"]
    rows = []
    for lead in discovery["both_channels"]:
        finish = lead["rows"][1]
        indexes = tuple(range(finish-3,finish+3))
        need(all(samples[i][4] and samples[i][1]>widths[1] and min(samples[i][3])>widths[0] for i in indexes),
             "supported repeated node")
        need(all(samples[i][1]>widths[1] and
                 (samples[i][0]-samples[i-1][0]).total_seconds()==period for i in range(indexes[0],indexes[-1]+2))
             and samples[indexes[0]-1][0].date()==samples[indexes[-1]+1][0].date(),"admitted shift neighbors")
        graph = closure([samples[i][3] for i in indexes],widths[0],margin)
        ranges = exact_neighborhood(samples,indexes,graph,widths,gamma,period)
        rows.append((indexes,graph,ranges))
    feasible = common([r for _,_,r in rows],period)
    proof = None
    if feasible:
        witness = sum(feasible[0])/2
        proof = {"lag_s":witness,"neighborhoods":[construct(samples,index,graph,witness,gamma,widths,margin,period)
                                                  for index,graph,_ in rows]}
    return {"study":plan["study"],"stage":"consistent sample and fixed coefficient sensitivity",
            "exploratory_method_sha256":pin,"main_outcome_sha256":RESULT_PIN,"gamma_per_K":gamma,
            "common_seconds":feasible,"by_discovery":[{"source_row":i[3],"seconds":r} for i,_,r in rows],
            "assignment":proof}


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("capture","replay"))
    parser.add_argument("--method-sha256",required=True)
    args = parser.parse_args()
    need(digest(Path(__file__))==args.method_sha256,"unchanged exploratory method pin")
    target = HERE/"results/consistent-samples.json"
    body=encode(evaluate(read(HERE/"protocol.json"),args.method_sha256))
    if args.action=="capture":
        with target.open("xb") as f:
            f.write(body)
    else:
        need(target.read_bytes()==body,"byte-identical consistent sample replay")
    print(json.dumps({"status":"PASS","study_sha256":digest(target)}))
