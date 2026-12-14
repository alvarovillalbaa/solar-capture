"""Reopen the source rows and certify the matched matrix interpolation."""

from collections import Counter, defaultdict
from datetime import timedelta
from decimal import Decimal
from fractions import Fraction as Q
from pathlib import Path
import sys
from xml.dom.minidom import parseString
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'pv-power-attribution-v1'))
from power_audit import reread_card, reread_rows, weighted
from source import BOOK, need
sys.path.pop(0)


def workbook(protocol, sheet):
    with ZipFile(BOOK) as archive:
        nodes = parseString(archive.read(sheet)).getElementsByTagName('c')
        symbols = parseString(archive.read('xl/sharedStrings.xml')).getElementsByTagName('si')
    cells = {node.getAttribute('r'):node for node in nodes}

    def get(key):
        cell = cells[key]
        values = cell.getElementsByTagName('v')
        need(len(values)==1 and not cell.getElementsByTagName('f'), 'literal matrix scalar')
        token = values[0].firstChild.data
        if cell.getAttribute('t')=='s':
            string = symbols[int(token)]
            need(key in protocol['published_blank_cells'] and
                 not any(t.firstChild for t in string.getElementsByTagName('t')), 'independent source blank')
            return None
        need(not cell.hasAttribute('t') and key not in protocol['published_blank_cells'], 'independent value type')
        return Q(Decimal(token))

    spec = protocol['matrix_cells']
    rows = spec['irradiance_rows']
    columns = spec['power_columns']
    data = {}
    for row in rows:
        g = get(f"{spec['irradiance_column']}{row}")
        for c in columns:
            t = get(f"{c}{spec['temperature_row']}")
            key = f'{c}{row}'
            data[g,t] = (key,get(key))
    return data


def compensate(data, irradiances, temperatures, g, t):
    lower_g = max(x for x in irradiances if x<=g)
    upper_g = min(x for x in irradiances if x>=g)
    lower_t = max(x for x in temperatures if x<=t)
    upper_t = min(x for x in temperatures if x>=t)
    rectangle = {(a,b):data[a,b] for a in (lower_g,upper_g) for b in (lower_t,upper_t)}
    blanks = sorted(name for name,value in rectangle.values() if value is None)
    if blanks:
        return blanks, None

    def affine(x, lower, upper, first, last):
        return first if upper==lower else ((upper-x)*first+(x-lower)*last)/(upper-lower)

    low, high = [affine(t,lower_t,upper_t,rectangle[i,lower_t][1],rectangle[i,upper_t][1])
                 for i in (lower_g,upper_g)]
    return [], (affine(g,lower_g,upper_g,low,high), g*affine(g,lower_g,upper_g,low/lower_g,high/upper_g))


def check_metrics(pool, report, p):
    need(report['links']==len(pool), 'same block size')
    names = p['models']
    for q,key in enumerate(p['queries']):
        if not pool:
            need(report['scores'][key]=={}, 'empty supported cohort')
            continue
        alternatives = [[row[q][j] for row in pool] for j in range(len(names))]
        best = alternatives[0]
        for name, values in zip(names,alternatives,strict=True):
            magnitudes = list(map(abs,values))
            diffs = [a-abs(b) for a,b in zip(magnitudes,best,strict=True)]
            target = {'MAE_W':sum(magnitudes)/len(pool),'bias_W':sum(values)/len(pool),
                      'maximum_abs_W':max(magnitudes),'wins':sum(x<0 for x in diffs),
                      'losses':sum(x>0 for x in diffs),'ties':sum(x==0 for x in diffs)}
            need(report['scores'][key][name]==target, 'exact recomputed metric and comparison')


def audit(p, previous, declared, thermal, scale, prior, current):
    lab = workbook(p,previous['workbook_sheet'])
    need([[g,t,*lab[g,t]] for g,t in sorted(lab)]==current['lab_grid'], 'all source knots and blanks')
    irrad = sorted({g for g,_ in lab})
    temperatures = sorted({t for _,t in lab})
    reference,coefficient,knots = reread_card(previous)
    source = reread_rows(previous,declared)
    need(len(source)==thermal['counts']['august']['literal_rows'] and
         all(row[0].strftime('%Y-%m')==current['evaluation_month'] for row in source),
         'all source rows identify August 2018')
    samples = {name:{row[0]:Q(sum(row[1:]),4*scale) for row in thermal['predictions'][name]['forecasts']}
               for name in previous['thermal_cases']}
    pool = []
    days = defaultdict(list)
    missing = Counter()
    exclusions = Counter()
    for edge, saved, old in zip(thermal['august_edges'],current['ledger'],prior['link_ledger'],strict=True):
        earlier,g0,_,_ = source[edge-1]
        when,g1,measured,actual = source[edge]
        need(when-earlier==timedelta(seconds=300) and saved[0]==old[0]==edge,'complete earlier link identity')
        if old[1]:
            need(saved==[edge,'parent_excluded',old[1]], 'all parent refusals retained')
            exclusions['parent_excluded'] += 1
            continue
        slots = {'left_memory':samples['left_memory'][edge],'right_memory':samples['right_memory'][edge],
                 'measured':measured}
        omitted, errors = {}, []
        for key in p['queries']:
            side, thermal_case = key.split('/')
            g = g0 if side=='origin' else g1
            t = slots[thermal_case]
            skipped, mapped = compensate(lab,irrad,temperatures,g,t)
            if skipped:
                omitted[key] = skipped
                missing.update(skipped)
            else:
                nominal = weighted(knots,g)*(1+coefficient*(t-reference))
                errors.append(tuple(w-actual for w in (nominal,*mapped)))
        if omitted:
            need(saved==[edge,'matrix_excluded',omitted], 'same query-level refusals')
            exclusions['matrix_excluded'] += 1
        else:
            need(saved==[edge,'scored',{}], 'exact only if all active corners are measured')
            pool.append(errors)
            days[when.day].append(errors)
    check_metrics(pool,current['pooled'],p)
    counted = 0
    for span,block in zip(previous['calendar_blocks'],current['blocks'],strict=True):
        need(span==block['days'],'same date block')
        local = [row for day in range(span[0],span[1]+1) for row in days[day]]
        check_metrics(local,block,p)
        counted += len(local)
    counts = {**exclusions,'scored_links':len(pool),'matched_parent_links':len(pool)+exclusions['matrix_excluded'],
              'all_thermal_links':len(current['ledger']),'residuals':len(pool)*len(p['models'])*len(p['queries'])}
    need(counts==current['counts'] and counted==len(pool) and missing==current['missing_corner_roles'],
         'all counts, blocks and absent cells match')
    return {'status':'PASS','counts':counts,'freeze_sha256':current['freeze_sha256'],
            'literal_matrix_cells':len(lab),'recomputed_residuals':counts['residuals'],
            'verified_calendar_month':current['evaluation_month']}
