"""Independently parse the archive and verify interval and drift witnesses."""

from collections import Counter, defaultdict
import csv
from datetime import datetime
from decimal import Decimal
from fractions import Fraction as Q
from functools import cache
from itertools import combinations, product
import json
import sys

from run import HERE, bind, digest, marker, need, read, verify


@cache
def intersect(half, drift, x_join=None, y_join=None):
    delta = 2*half*drift
    # Each triple specifies a half-space, with optional level-set lines for the irradiance join.
    constraints = ((1,0,half),(-1,0,half),(0,1,half),(0,-1,half),(1,-1,delta),(-1,1,delta))
    lines = list(constraints)
    if x_join is not None and abs(x_join)<half:
        lines.append((1,0,x_join))
    if y_join is not None and abs(y_join)<half:
        lines.append((0,1,y_join))
    vertices = set()
    for (a,b,c),(d,e,f) in combinations(lines,2):
        det = a*e-b*d
        if det:
            x,y = (c*e-b*f)/det,(a*f-c*d)/det
            if all(a*x+b*y<=k for a,b,k in constraints):
                vertices.add((x,y))
    return vertices


def irradiance(x):
    return x * min(Q(1),x/125) / 1000


def audited_ratio(a,b,widths,drift,coefficients):
    w, g, t = widths
    numerator = sorted((b[0]+y)/(a[0]+x) for x,y in intersect(w,drift))
    optical = sorted(irradiance(a[1]+x)/irradiance(b[1]+y)
                     for x,y in intersect(g,drift,125-a[1],125-b[1]))
    thermal = sorted((1+c*(a[2]+x-25))/(1+c*(b[2]+y-25))
                     for (x,y), c in product(intersect(t,drift),coefficients))
    return tuple(numerator[k]*optical[k]*thermal[k] for k in (0,-1))


def read_cohort(bound):
    config, dc, residual, prior, path = bound
    channels = [*config["fields"],"Pdc","Vdc","Idc"]
    entries = []
    flags = Counter()
    with path.open(newline="",encoding="utf-8-sig") as handle:
        reader = csv.reader(handle,strict=True)
        header = next(reader)
        indices = [header.index(channel) for channel in channels]
        for index,row in enumerate(reader):
            day, month, year = map(int,row[0].split()[0].split("-"))
            time = datetime(year,month,day,*map(int,row[0].split()[1].split(":")))
            g, wind, air, t, p, v, i = [Q(Decimal(row[k])) if row[k].strip() else None for k in indices]
            refusals = []
            for tag,x in zip(config["fields"],(g,wind,air,t),strict=True):
                lower,upper = config["screens"][tag]
                if x is None:
                    refusals.append(f"missing/{tag}")
                elif x<lower or x>upper:
                    refusals.append(f"range/{tag}")
            flags.update(refusals or ["eligible"])
            entries.append((index,time,refusals,(g,t),(p,v*i)))
    need(len(entries)==prior["literal_rows"] and flags==prior["row_flags"],"independent complete archive")
    out, dispositions = [], Counter()
    for a,b in zip(entries,entries[1:]):
        if (b[1]-a[1]).total_seconds()!=config["source_seconds"]:
            dispositions["cadence"]+=1
        elif a[1].date()!=b[1].date():
            dispositions["day_boundary"]+=1
        elif a[2] or b[2]:
            dispositions["rejected_endpoint"]+=1
        else:
            dispositions["scored"]+=1
            if a[1].strftime("%Y-%m") in dc["test_months"] and a[3][0]>=dc["minimum_origin_Gpoa_W_m2"]:
                out.append((a,b))
    need(dispositions==prior["link_dispositions"] and
         Counter(a[1].strftime("%Y-%m") for a,_ in out)==residual["primary"]["evaluation_links"],
         "same eligible source-labelled chronology")
    return out


def possible(bounds):
    return bounds[0]<=1<=bounds[1]


def audit(plan,pin):
    verify(plan,pin)
    bound = bind(plan)
    path = HERE/"results/study.json"
    data = read(path)
    need(data["study"]==plan["study"] and data["freeze_sha256"]==pin and
         (HERE/"results/first-attempt.json").read_bytes()==marker(plan,pin),"attached first result")
    axes = plan["sensitivity_halfwidths"]
    widths = tuple(Q(axes[x]) for x in ("power_W","poa_W_m2","temperature_K"))
    dp,dg,dt = widths
    coef = tuple(map(Q,plan["temperature_coefficient_interval_per_K"]))
    gamma = Q(bound[1]["primary_temperature_coefficient_per_K"])
    margin = Q(plan["relative_change_threshold"])
    ticks = plan["critical_drift_ticks_per_unit"]
    by_day = defaultdict(dict)
    endpoints = critical = refusals = 0
    for (a,b),row in zip(read_cohort(bound),data["rows"],strict=True):
        day = a[1].date().isoformat()
        want_band = "large" if abs(b[3][0]-a[3][0])>=Q(plan["measured_irradiance_ramp_W_m2"]) else "small"
        need(row["source_rows"]==[a[0],b[0]] and row["day"]==day and row["ramp"]==want_band,"per-link keys")
        failures = []
        for j,tag in enumerate(plan["channels"]):
            for record in (a,b):
                g,t = record[3]
                if (record[4][j]<=dp or g<=dg or
                    min(1+c*(t+e-25) for c,e in product(coef,(-dt,dt)))<=0):
                    failures.append(tag)
                    break
        if failures:
            need(row["unsupported_channels"]==failures and "channels" not in row,"matched support refusal")
            refusals+=1
            continue
        for j,tag in enumerate(plan["channels"]):
            x,y = (a[4][j],*a[3]),(b[4][j],*b[3])
            saved = row["channels"][tag]
            def ratio(r, coefficients=(gamma,)):
                return audited_ratio(x,y,widths,r,coefficients)
            for arm in (*plan["drift_arms"],"independent_gamma_interval"):
                expected = ratio(Q(1),coef) if arm=="independent_gamma_interval" else ratio(Q(plan["drift_arms"][arm]))
                need(tuple(map(Q,saved["bounds"][arm]))==expected,"independent attained ratio endpoints")
                k = "unresolved"
                if expected[1]<1-margin:
                    k = "decrease"
                if expected[0]>1+margin:
                    k = "increase"
                need(saved["directions"][arm]==k,"registered meaningful change")
                endpoints+=2
            witness = saved["critical_drift_ticks"]
            if witness is None:
                need(not possible(ratio(Q(1))),"incompatible even at independent offsets")
            elif witness==[0,0]:
                need(possible(ratio(Q(0))),"shared offsets suffice")
            else:
                lo,hi = witness
                need(0<=lo<hi<=ticks and hi-lo==1 and not possible(ratio(Q(lo,ticks)))
                     and possible(ratio(Q(hi,ticks))),"consecutive drift signs")
            critical+=1
            for node,(p,g,t) in ((a[0],x),(b[0],y)):
                values = [(p+ew)/(irradiance(g+eg)*(1+c*(t+et-25)))
                          for ew,eg,et,c in product((-dp,dp),(-dg,dg),(-dt,dt),coef)]
                by_day[day,tag][node]=(min(values),max(values))
    missing = set(by_day)
    for d in data["days"]:
        key = (d["day"],d["channel"])
        missing.remove(key)
        nodes = by_day[key]
        lower = sorted((v[0],s) for s,v in nodes.items())[-1]
        upper = sorted((v[1],s) for s,v in nodes.items())[0]
        need(d["witness_rows"]==[lower[1],upper[1]] and d["nodes"]==len(nodes) and
             Q(d["minimum_span_ratio"])==max(1,lower[0]/upper[0]),"independent daily relaxed spread")
    need(not missing,"all label days")
    return {"status":"PASS","exact_link_endpoints":endpoints,"critical_drift_brackets":critical,
            "support_refusals":refusals,"exact_daily_channel_spreads":len(data["days"]),"study_sha256":digest(path)}


if __name__=="__main__":
    if len(sys.argv)!=2:
        raise SystemExit("Usage: python -B audit.py <freeze-sha256>")
    print(json.dumps(audit(read(HERE/"protocol.json"),sys.argv[1])))
