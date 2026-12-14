"""Audit linked labels and relax the temperature coefficient separately at each sample."""

import argparse
from fractions import Fraction as Q
from itertools import product
import json
from pathlib import Path

from audit import archived, merge, value_at
from run import HERE, bind, digest, encode, need, read


SUPPLEMENT = "0b201d1e2b68445e671830ab2cbd379d5b2d24dc7440152aac42870ec1384633"
COUPLED_METHOD = "673c3f13ef2af867cc3317ea726c1dd1d5e089189177a99512a9728b8f263c3a"


def all_paths(powers, dp, margin):
    n = len(powers)*2
    edges = []
    for point,(p,q) in enumerate(powers):
        a,b = 2*point,2*point+1
        edges += [(a,b,(q+dp)/(p-dp)),(b,a,(p+dp)/(q-dp))]
        if point:
            for i in (a,b):
                edges += [(i-2,i,1+margin),(i,i-2,1/(1-margin))]
    matrix = []
    for start in range(n):
        state = [None]*n
        state[start] = Q(1)
        for _ in range(n-1):
            next_layer = state[:]
            for a,b,w in edges:
                if state[a] is not None:
                    value = state[a]*w
                    if next_layer[b] is None or value<next_layer[b]:
                        next_layer[b] = value
            state = next_layer
        if any(state[b]>state[a]*w for a,b,w in edges):
            return None
        matrix.append(state)
    return matrix


def brackets(light,temp,offset,period,dg,dt,coefficients):
    result = []
    for triplet,t in zip(light,temp,strict=True):
        factors = [1+c*(t+u-25) for c,u in product(coefficients,(-dt,dt))]
        g = value_at(triplet,offset,period)
        result.append(((g-dg)*min(factors),(g+dg)*max(factors)))
    return result


def exact_pieces(light,temp,power,matrix,widths,coefficients,period):
    if matrix is None:
        return []
    dp,dg,dt = widths
    result = []
    for early,late in ((-Q(period),Q(0)),(Q(0),Q(period))):
        boxes = [brackets(light,temp,s,period,dg,dt,coefficients) for s in (early,late)]
        lows,highs = [early],[late]
        impossible = False
        for i,a in enumerate(power):
            for j,b in enumerate(power):
                slack = [(a+dp)*matrix[i][j]*m[j//2][1]-(b-dp)*m[i//2][0] for m in boxes]
                if max(slack)<0:
                    impossible = True
                    break
                if min(slack)<0:
                    border = early + (late-early)*(-slack[0])/(slack[1]-slack[0])
                    if slack[0]<0:
                        lows.append(border)
                    else:
                        highs.append(border)
            if impossible:
                break
        if not impossible and max(lows)<=min(highs):
            result.append((max(lows),min(highs)))
    return merge(result)


def common_pieces(groups,period):
    knots = sorted({-Q(period),Q(0),Q(period),*(v for group in groups for ab in group for v in ab)})
    def matches(on):
        return all(any(a<=on<=b for a,b in piece) for piece in groups)
    return merge([(x,x) for x in knots if matches(x)] +
                 [(a,b) for a,b in zip(knots,knots[1:]) if matches((a+b)/2)])


def check(plan,pin):
    path = HERE/"results/consistent-samples.json"
    need(digest(path)==SUPPLEMENT and digest(HERE/"coupled.py")==COUPLED_METHOD,"pinned exact continuity outcome")
    fixed = read(path)
    source = bind(plan)
    samples = archived(source)
    _, earlier,widths,coefficient,wide,margin = source
    period = source[0][0]["source_seconds"]
    deduced, relaxed = [], []
    for case,ref in zip(earlier["both_channels"],fixed["by_discovery"],strict=True):
        end = case["rows"][1]
        indexes = range(end-3,end+3)
        need(ref["source_row"]==end and fixed["gamma_per_K"]==str(coefficient),"same coupled clock episode")
        light = [tuple(samples[k][1] for k in (i-1,i,i+1)) for i in indexes]
        temp = [samples[i][2] for i in indexes]
        power = [samples[i][3] for i in indexes]
        graph = all_paths(power,widths[0],margin)
        as_vector = tuple(x for pair in power for x in pair)
        known = exact_pieces(light,temp,as_vector,graph,widths,(coefficient,),period)
        need(known==[tuple(map(Q,ab)) for ab in ref["seconds"]],"same exact fixed-coefficient ranges")
        deduced.append(known)
        broad = exact_pieces(light,temp,as_vector,graph,widths,wide,period)
        relaxed.append({"source_row":end,"seconds":broad})
    baseline = common_pieces(deduced,period)
    need(baseline==[tuple(map(Q,ab)) for ab in fixed["common_seconds"]],"same fixed common range")
    possible = common_pieces([r["seconds"] for r in relaxed],period)
    return {"study":plan["study"],"stage":"temperature coefficient allowed to differ by sample",
            "method_sha256":pin,"consistent_samples_sha256":SUPPLEMENT,"neighborhoods":len(relaxed),
            "fixed_coefficient_common_seconds":baseline,"variable_coefficient_common_seconds":possible,
            "fixed_coefficient_empty_neighborhoods":sum(not box for box in deduced),
            "variable_coefficient_empty_neighborhoods":sum(not row["seconds"] for row in relaxed),
            "by_discovery":relaxed}


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("capture","replay"))
    parser.add_argument("--method-sha256",required=True)
    args = parser.parse_args()
    need(args.method_sha256==digest(Path(__file__)),"unchanged independent continuity method")
    destination = HERE/"results/continuity-audit.json"
    body = encode(check(read(HERE/"protocol.json"),args.method_sha256))
    if args.action=="capture":
        with destination.open("xb") as f:
            f.write(body)
    else:
        need(destination.read_bytes()==body,"byte-identical continuity audit")
    print(json.dumps({"status":"PASS","study_sha256":digest(destination)}))
