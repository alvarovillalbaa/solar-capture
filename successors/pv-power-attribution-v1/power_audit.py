"""Rebuild workbook weights, raw rows and the signed power-error identity."""

from collections import Counter, defaultdict
from datetime import datetime, timedelta
from decimal import Decimal
from fractions import Fraction as Q
from xml.dom.minidom import parseString
from zipfile import ZipFile

from source import BOOK, TABLE, need


def reread_card(p):
    with ZipFile(BOOK) as archive:
        tree = parseString(archive.read(p['workbook_sheet']))
    cells = {c.getAttribute('r'):c for c in tree.getElementsByTagName('c')}

    def matter(key):
        cell=cells[key]
        values=cell.getElementsByTagName('v')
        need(not cell.hasAttribute('t') and not cell.getElementsByTagName('f') and len(values)==1,
             f'published scalar {key}')
        return Q(Decimal(values[0].firstChild.data))

    return matter('C8'),matter('K9')/100,sorted(
        (matter('A'+str(r)),matter('C'+str(r))) for r in p['workbook_irradiance_rows'])


def reread_rows(p,declared):
    header,*body = TABLE.read_text(encoding='ascii').splitlines()
    columns = [x.strip() for x in header.split(';')]
    need(columns==declared['raw_header'],'independent header')
    previous = None
    numbers = [columns.index(n) for n in ('Gpoa','Tbom',p['raw_power_field'])]
    out = []
    for line in body:
        items = [v.strip() for v in line.split(';')]
        d,m,y = map(int,items[0].split('.'))
        h,minute,s = map(int,items[1].split(':'))
        stamp=datetime(y,m,d,h,minute,s)
        need(stamp.strftime('%Y-%m')==declared['evaluation_month'] and len(items)==len(columns) and
             (previous is None or previous<stamp),'independent chronological source labels')
        values=[None if items[i] in ('','NA','NaN','nan') else Q(Decimal(items[i])) for i in numbers]
        previous=stamp
        out.append((stamp,*values))
    return out


def weighted(knots, g):
    for (x,a),(y,b) in zip(knots,knots[1:]):
        if x<=g<=y:
            return ((y-g)*a+(g-x)*b)/(y-x)
    raise ValueError('registered irradiance support')


def check_summary(observed, report, names):
    need(report['links']==len(observed),'all matched score slots')
    for block in ('power_W','temperature_K','component_W','comparisons'):
        if not observed:
            need(report[block]=={},'explicit empty block')
    if not observed:
        return
    power,thermal,components=zip(*observed,strict=True)

    def compare(metric,series):
        need(metric['MAE']*len(series)==sum(map(abs,series)) and
             metric['maximum_abs']==max(map(abs,series)) and metric['bias']*len(series)==sum(series),
             'independently reconstructed power or temperature error')

    need(report['power_W'].keys()==power[0].keys(),'every electrical score arm')
    for name,r in report['power_W'].items():
        compare(r,[day[name] for day in power])
    for name in names:
        compare(report['temperature_K'][name],[row[name] for row in thermal])
        for k in ('irradiance','temperature','remaining'):
            compare(report['component_W'][name][k],[row[name][k] for row in components])
    for side in ('origin','ending'):
        first,second=(f'{side}/{x}' for x in names)
        comparison=Counter()
        for row in power:
            delta=abs(row[first])-abs(row[second])
            comparison['left_lower' if delta<0 else 'right_lower' if delta>0 else 'equal']+=1
        need(report['comparisons'][side]==comparison,'paired model ordering')


def audit(p,declared,parent,scale,report):
    lab=reread_card(p)
    need(lab==report['electrical_card'],'exact workbook row and coefficient identity')
    reference,delta,knots=lab
    low,high=knots[0][0],knots[-1][0]
    rows=reread_rows(p,declared)
    need(len(rows)==parent['counts']['august']['literal_rows'],'complete source rows')
    names=p['thermal_cases']
    readings, days = [], defaultdict(list)
    refusals=Counter()
    tracks={key:{s[0]: Q(sum(s[1:]),4*scale) for s in parent['predictions'][key]['forecasts']}
            for key in names}
    for row_id,entry in zip(parent['august_edges'],report['link_ledger'],strict=True):
        earlier,g0,_,p0=rows[row_id-1]
        later,g1,t1,p1=rows[row_id]
        need(row_id>0 and later==earlier+timedelta(seconds=300),'independently reconstructed adjacent window')
        temp={key:tracks[key][row_id] for key in names}
        limit=p['temperature_support_degC']
        rules=(
            ('missing_power',p0 is None or p1 is None),
            ('negative_power',any(x is not None and x<0 for x in (p0,p1))),
            ('irradiance_outside_workbook',min(g0,g1)<low or max(g0,g1)>high),
            ('measured_temperature_outside_screen',not limit[0]<=t1<=limit[1]),
            ('forecast_temperature_outside_screen',min(temp.values())<limit[0] or max(temp.values())>limit[1]),
        )
        reasons=[cause for cause,failed in rules if failed]
        need(entry==[row_id,reasons],'all matched and excluded electrical links')
        refusals.update(reasons)
        if reasons:
            continue
        origin,end=weighted(knots,g0),weighted(knots,g1)
        power={'persistence':p0-p1,'origin/fixed_25':origin-p1,'ending/fixed_25':end-p1,
               'origin/measured':origin+origin*delta*(t1-reference)-p1,
               'ending/measured':end+end*delta*(t1-reference)-p1}
        terms={}
        offsets={key:value-t1 for key,value in temp.items()}
        for name,estimate in temp.items():
            a=(origin-end)*(1+delta*(estimate-reference))
            b=end*delta*offsets[name]
            c=power['ending/measured']
            terms[name]={'irradiance':a,'temperature':b,'remaining':c}
            power[f'ending/{name}']=b+c
            power[f'origin/{name}']=a+b+c
            need(power[f'origin/{name}']==origin+origin*delta*(estimate-reference)-p1,
                 'every signed component sum matches point power')
        item=(power,offsets,terms)
        readings.append(item)
        days[later.day].append(item)
    check_summary(readings,report['pooled'],names)
    cover=0
    for requested,block in zip(p['calendar_blocks'],report['blocks'],strict=True):
        need(requested==block['days'],'same registered blocks')
        here=[item for day in range(requested[0],requested[1]+1) for item in days[day]]
        check_summary(here,block,names)
        cover+=len(here)
    total=len(parent['august_edges'])
    counts={'thermal_links':total,'matched_power_links':len(readings),'excluded_links':total-len(readings),
            'refusal_reasons':dict(refusals),'score_roles':9*len(readings)}
    need(cover==len(readings) and counts==report['counts'],'independent coverage and role counts')
    return {'status':'PASS','freeze_sha256':report['freeze_sha256'],'counts':counts,
            'checked_power_residuals':counts['score_roles'],
            'checked_component_sums':len(readings)*len(names),'reopened_electrical_knots':len(knots)}
