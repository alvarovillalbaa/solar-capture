"""Exact pairs and least feasible witnesses for steady PV shapes."""
from collections import defaultdict
import csv
from fractions import Fraction as Q
from hashlib import sha256
import io
from math import lcm

import record

FIELDS = ['source_row','status','reasons',*[f.name for f in record.FAMILIES]]


def source_rows():
    with (record.FAIMAN/'results/rows.csv').open(newline='') as stream:
        reader=csv.DictReader(stream)
        rows=[]
        for index,row in enumerate(reader):
            reasons=tuple(row['reasons'].split('|')) if row['reasons'] else ()
            record.need(int(row['source_row'])==index and row['status']==('REFUSED' if reasons else 'PAIRED'),'accepted row identity')
            values=[Q(row[k]) if row[k] else None for k in ('Gpoa','wind','air_temperature','backside_temperature')]
            rows.append(record.Row(index,row['label'],*values,reasons))
    return rows


def lower_certificate(rows,dt,family):
    """Each scaled pair bound is stored as a numerator and positive denominator."""
    best_n,best_d=0,1
    proof={'kind':'NONNEGATIVE_ERROR','source_rows':[]}
    groups=defaultdict(list)
    eg=lcm(*(r.G.denominator for r in rows if r.G))
    ew=lcm(*(r.wind.denominator for r in rows))
    for row in rows:
        d=int(row.rise*dt)
        floor=-d if row.G else abs(d)
        if floor*best_d>best_n:
            best_n,best_d=floor,1
            proof={'kind':'NEGATIVE_RISE' if row.G else 'ZERO_IRRADIANCE','source_rows':[row.source_row]}
        if row.G:
            point=(int(row.G*eg),-int(row.wind*ew))
            group=tuple(point[k] for k in family.group)
            coord=tuple(point[k] for k in family.axes)
            weight=point[0] if family.proportional else 1
            groups[group].append((coord,row.source_row,d,weight))
    n_pairs=0
    for group in groups.values():
        group.sort()
        for j,(right,ri,rd,rw) in enumerate(group):
            for left,li,ld,lw in group[:j]:
                if len(left)==2 and left[1]>right[1]:
                    continue
                n=ld*rw-rd*lw
                n_pairs+=1
                swapped=left==right and n<0
                if left==right:
                    n_pairs+=1
                if swapped:
                    n=-n
                if n*best_d>best_n*(lw+rw):
                    best_n,best_d=n,lw+rw
                    proof={'kind':'ORDER_PAIR','source_rows':[ri,li] if swapped else [li,ri]}
    error=Q(best_n,best_d*dt)
    return error,proof|{'lower_bound_K':error},n_pairs


def witness(rows,error,family):
    groups=defaultdict(dict)
    by_row={}
    for row in rows:
        if row.G==0:
            continue
        point=(row.G,-row.wind)
        group=tuple(point[k] for k in family.group)
        coord=tuple(point[k] for k in family.axes)
        by_row[row.source_row]=(group,coord)
        lower=(row.rise-error)/(row.G if family.proportional else 1)
        groups[group][coord]=max(groups[group].get(coord,Q(0)),lower)
    assigned={}
    for group,lows in groups.items():
        keys=sorted(lows)
        if len(family.axes)<2:
            high=Q(0)
            for key in keys:
                high=max(high,lows[key])
                assigned[(group,key)]=high
        else:
            for j,key in enumerate(keys):
                assigned[(group,key)]=max(lows[p] for p in keys[:j+1] if p[1]<=key[1])
    return {row.source_row: assigned[by_row[row.source_row]]*(row.G if family.proportional else 1) if row.G else Q(0) for row in rows}


def solve(rows,family):
    record.need(bool(rows) and all(not r.reasons and r.G>=0 and r.wind>=0 for r in rows),'valid nonnegative admitted inputs')
    dt=lcm(*(r.rise.denominator for r in rows))
    error,proof,pairs=lower_certificate(rows,dt,family)
    values=witness(rows,error,family)
    maximum=max(abs(values[r.source_row]-r.rise) for r in rows)
    record.need(maximum==error,'matching upper and lower evidence')
    return error,values,proof,pairs


def run(pin,protocol):
    parent=record.parent()
    original=source_rows()
    rows=[r for r in original if not r.reasons]
    record.need({'source_rows':len(original),'eligible_rows':len(rows),'refused_rows':len(original)-len(rows)}==protocol['cohort'],'complete July cohort')
    families=[]
    maps={}
    errors={}
    for family in record.FAMILIES:
        error,values,proof,pairs=solve(rows,family)
        errors[family.name]=error
        maps[family.name]=values
        families.append({'family':family.name,'optimum_maximum_error_K':error,'lower_certificate':proof,
            'attaining_rows':[r.source_row for r in rows if abs(values[r.source_row]-r.rise)==error],
            'nonself_ordered_pair_checks':pairs,
            'registered_budgets_meeting_error_K':[b for b in protocol['budgets_K'] if Q(b)>=error]})
    positive=next(r for r in rows if r.G>0)
    s=maps['constant_coefficient'][positive.source_row]/positive.G
    record.need(s>0,'positive constant upper witness')
    lo,hi=(errors[k] for k in ('monotone_wind_coefficient','constant_coefficient'))
    bracket=parent['compatibility']['minimax_interval_K']
    record.need(max(lo,Q(bracket[0]))<=min(hi,Q(bracket[1])),'consistent inherited Faiman bracket')
    faiman={'lower_bound_K':lo,'constant_candidate_upper_K':hi,'U0':1/s,'U1':0,
        'exact_global_optimum_attained':lo==hi,'source_interval_K':bracket}
    output=io.StringIO(newline='')
    writer=csv.writer(output,lineterminator='\n')
    writer.writerow(FIELDS)
    for r in original:
        writer.writerow([r.source_row,'REFUSED' if r.reasons else 'PAIRED','|'.join(r.reasons),
            *(maps[f.name].get(r.source_row,'') for f in record.FAMILIES)])
    raw=output.getvalue().encode()
    return {**record.header(pin,protocol),'families':families,'faiman_sandwich':faiman,
        'zero_irradiance_rows':sum(r.G==0 for r in rows),'positive_irradiance_rows':sum(r.G>0 for r in rows),
        'assignment_sha256':sha256(raw).hexdigest(),'assignment_rows':len(original),'assignment_columns':len(FIELDS)},raw
