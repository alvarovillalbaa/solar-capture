"""Reparse the literal source and verify both sides of every exact optimum."""
from collections import defaultdict
import csv
from datetime import datetime
from decimal import Decimal
from fractions import Fraction as Q
from hashlib import sha256
import io

import record


def raw_rows():
    with record.RAW.open(newline='') as stream:
        reader=csv.DictReader(stream,delimiter=';')
        reader.fieldnames=[n.strip() for n in reader.fieldnames]
        required=['Tbom','AIR_TEMP','Gpoa','WIND_SPEED']
        rows=[]
        for i,raw in enumerate(reader):
            record.need(None not in raw and len(raw)==12,'literal CSV shape')
            values={}
            for name in required:
                token=raw[name].strip()
                values[name]=None if token in {'','NA','NaN','nan'} else Q(Decimal(token))
            reasons=['missing:'+n for n in required if values[n] is None]
            g,w=values['Gpoa'],values['WIND_SPEED']
            if g is not None and g<0:
                reasons.append('negative:irradiance')
            if w is not None and w<0:
                reasons.append('negative:wind')
            label=datetime.strptime(raw['Date']+' '+raw['Time'],'%d.%m.%Y %H:%M:%S')
            record.need(label.year==2018 and label.month==7,'literal July labels')
            rows.append(record.Row(i,label.isoformat(),g,w,values['AIR_TEMP'],values['Tbom'],tuple(reasons)))
    with (record.FAIMAN/'results/rows.csv').open(newline='') as stream:
        for raw,old in zip(rows,csv.DictReader(stream),strict=True):
            record.need(raw.source_row==int(old['source_row']) and raw.label==old['label'] and '|'.join(raw.reasons)==old['reasons'],'same parent population')
            for value,key in zip(raw[2:6],('Gpoa','wind','air_temperature','backside_temperature'),strict=True):
                literal=Q(old[key]) if old[key] else None
                record.need(value==literal,'same raw and accepted thermal slot')
    return rows


def split(row,family):
    original=[row.G,-row.wind]
    return tuple(original[k] for k in family.group),tuple(original[k] for k in family.axes)


def check_lower(report,rows,family,error):
    proof=report['lower_certificate']
    record.need(set(proof)=={'kind','source_rows','lower_bound_K'},'complete lower certificate')
    ids=proof['source_rows']
    record.need(all(type(i) is int and i in rows for i in ids),'eligible certificate source')
    kind=proof['kind']
    if kind=='NONNEGATIVE_ERROR' and not ids:
        lower=0
    elif kind in {'ZERO_IRRADIANCE','NEGATIVE_RISE'} and len(ids)==1:
        r=rows[ids[0]]
        record.need((r.G==0 if kind=='ZERO_IRRADIANCE' else r.G>0 and r.rise<0),'source meets elementary lower rule')
        lower=abs(r.rise) if kind=='ZERO_IRRADIANCE' else -r.rise
    elif kind=='ORDER_PAIR' and len(ids)==2:
        left,right=(rows[i] for i in ids)
        lg,lc=split(left,family)
        rg,rc=split(right,family)
        record.need(ids[0]!=ids[1] and left.G>0 and right.G>0 and lg==rg and all(a<=b for a,b in zip(lc,rc,strict=True)), 'cited ordered pair')
        a,b=(left.G,right.G) if family.proportional else (1,1)
        lower=(left.rise/a-right.rise/b)/(1/Q(a)+1/Q(b))
    else:
        raise ValueError('unrecognized lower certificate')
    record.need(lower==error==Q(proof['lower_bound_K']),'sharp lower certificate value')


def check_order(groups,dimensions):
    """Verify each grid vertex with a one pass wind rank prefix scan."""
    vertices=pairs=0
    for nodes in groups.values():
        ranks={y:i+1 for i,y in enumerate(sorted({p[-1] for p in nodes}))} if dimensions==2 else {}
        maxima=[Q(0)]*(len(ranks)+1)
        totals=[0]*(len(ranks)+1)
        high=Q(0)
        total=0
        for point,(ordinate,lower,count) in sorted(nodes.items()):
            if dimensions==2:
                rank=ranks[point[-1]]
                high,total=Q(0),0
                j=rank
                while j:
                    high=max(high,maxima[j])
                    total+=totals[j]
                    j-=j&-j
                j=rank
                while j<len(totals):
                    maxima[j]=max(maxima[j],lower)
                    totals[j]+=count
                    j+=j&-j
            record.need(ordinate==max(high,lower),'least order-respecting upper assignment')
            pairs+=count*total+count*(count-1)
            vertices+=1
            if dimensions<2:
                high=max(high,lower)
                total+=count
    return vertices,pairs


def check(doc,raw,pin,study_sha,protocol):
    source=record.parent()
    header=record.header(pin,protocol)
    record.need(set(doc)==set(header)|{'families','faiman_sandwich','zero_irradiance_rows','positive_irradiance_rows',
        'assignment_sha256','assignment_rows','assignment_columns'},'typed study fields')
    record.need(all(record.encoded(doc[k])==record.encoded(v) for k,v in header.items()),'registered claim boundaries')
    original=raw_rows()
    selected={r.source_row:r for r in original if not r.reasons}
    record.need({'source_rows':len(original),'eligible_rows':len(selected),'refused_rows':len(original)-len(selected)}==protocol['cohort'],'raw July admissions')
    reader=csv.DictReader(io.StringIO(raw.decode()))
    record.need(reader.fieldnames==['source_row','status','reasons',*[f.name for f in record.FAMILIES]],'assignment columns')
    assignment={}
    for row,fit in zip(original,reader,strict=True):
        record.need(None not in fit and str(row.source_row)==fit['source_row'] and '|'.join(row.reasons)==fit['reasons'],'assignment row identity')
        record.need(fit['status']==('REFUSED' if row.reasons else 'PAIRED'),'preserved refusal')
        values=[fit[f.name] for f in record.FAMILIES]
        if row.reasons:
            record.need(all(v=='' for v in values),'no predictions at refused slots')
        else:
            numbers=[Q(v) for v in values]
            record.need(all(str(q)==v for q,v in zip(numbers,values,strict=True)),'canonical exact predictions')
            assignment[row.source_row]=numbers
    record.need(doc['assignment_sha256']==sha256(raw).hexdigest() and doc['assignment_rows']==len(original) and doc['assignment_columns']==len(reader.fieldnames),'assignment binding')
    positives=sum(r.G>0 for r in selected.values())
    record.need(doc['positive_irradiance_rows']==positives and doc['zero_irradiance_rows']==len(selected)-positives,'zero and positive split')
    errors={}
    vertices={}
    compared={}
    for i,(fit,family) in enumerate(zip(doc['families'],record.FAMILIES,strict=True)):
        record.need(set(fit)=={'family','optimum_maximum_error_K','lower_certificate','attaining_rows','nonself_ordered_pair_checks','registered_budgets_meeting_error_K'} and fit['family']==family.name,'typed family record')
        error=Q(fit['optimum_maximum_error_K'])
        record.need(error>=0 and str(error)==fit['optimum_maximum_error_K'],'canonical error bound')
        check_lower(fit,selected,family,error)
        groups=defaultdict(dict)
        at_bound=[]
        for index,row in selected.items():
            rise=assignment[index][i]
            discrepancy=abs(rise-row.rise)
            record.need(0<=rise and discrepancy<=error,'all row temperature residuals')
            if discrepancy==error:
                at_bound.append(index)
            if row.G==0:
                record.need(rise==0,'literal zero irradiance')
                continue
            group,point=split(row,family)
            weight=row.G if family.proportional else 1
            z=rise/weight
            lower=(row.rise-error)/weight
            old_z,old_lower,n=groups[group].get(point,(z,Q(0),0))
            record.need(z==old_z,'equal coordinates receive equal response')
            groups[group][point]=(z,max(old_lower,lower),n+1)
        n_nodes,n_pairs=check_order(groups,len(family.axes))
        record.need(fit['nonself_ordered_pair_checks']==n_pairs and fit['attaining_rows']==at_bound and bool(at_bound),'exact pair cardinality and upper attainment')
        record.need(fit['registered_budgets_meeting_error_K']==[b for b in protocol['budgets_K'] if Q(b)>=error],'registered budgets')
        errors[family.name]=error
        vertices[family.name]=n_nodes
        compared[family.name]=n_pairs
    lo,hi=(errors[n] for n in ['monotone_wind_coefficient','constant_coefficient'])
    faiman=doc['faiman_sandwich']
    u0=Q(faiman['U0'])
    record.need(u0>0 and type(faiman['U1']) is int and faiman['U1']==0,'admissible constant Faiman witness')
    record.need(all(assignment[i][0]==row.G/u0 for i,row in selected.items()),'all Faiman predictions match constant witness')
    bracket=source['compatibility']['minimax_interval_K']
    record.need(max(lo,Q(bracket[0]))<=min(hi,Q(bracket[1])),'consistent inherited Faiman bracket')
    expected={'lower_bound_K':lo,'constant_candidate_upper_K':hi,'U0':u0,'U1':0,'exact_global_optimum_attained':lo==hi,'source_interval_K':bracket}
    record.need(record.encoded(faiman)==record.encoded(expected),'complete Faiman sandwich')
    return {'status':'PASS','freeze_sha256':pin,'study_sha256':study_sha,'version':record.VERSION,
        'source_thermal_slots_checked':4*len(original),'row_predictions_checked':len(selected)*len(record.FAMILIES),
        'vertices_checked':vertices,'ordered_pair_cardinality':compared,'exact_lower_certificates':len(errors),
        'exact_global_faiman_optimum_attained':lo==hi,'primary_pair_enumerator_imported':False,'physical_validation':False}
