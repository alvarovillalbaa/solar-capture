"""Compare three laboratory power maps on the same August observations."""

import argparse
from collections import Counter
from datetime import timedelta
from fractions import Fraction as Q
import importlib.util
import json
from pathlib import Path
import sys

from matrix import interpolate, read_grid, require

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.parent / 'pv-power-attribution-v1'
sys.path.insert(0, str(PARENT))
from source import BOOK, TABLE, card, digest, encoded, load, raw, thermal_parent
sys.path.pop(0)


def bound_inputs(protocol):
    for file, expected in protocol['parent_files_sha256'].items():
        require(digest(PARENT / file) == expected, f'unchanged parent file {file}')
    receipt = OWNER / 'docs/results/2026/11-25/pv-power-attribution-verification.json'
    require(digest(receipt) == protocol['parent_owner_receipt_sha256'], 'accepted parent verification')
    frozen = digest(PARENT / 'freeze.json')
    for file, expected in load(PARENT / 'freeze.json')['files_sha256'].items():
        require(digest(PARENT / file) == expected, f'unchanged frozen parent {file}')
    previous = load(PARENT / 'protocol.json')
    report, audit = (load(PARENT / 'results' / f'{name}.json') for name in ('study', 'audit'))
    require(report['status'] == audit['status'] == 'PASS' and report['counts'] == audit['counts'] and
            report['freeze_sha256'] == audit['freeze_sha256'] == frozen, 'unchanged power admission and scores')
    require(digest(TABLE) == protocol['outdoor_csv_sha256'], 'same dated power archive')
    thermal_protocol, trajectories, scale = thermal_parent(previous)
    require(thermal_protocol['evaluation_month'] == protocol['evaluation_month'], 'literal evaluation month')
    spec = importlib.util.spec_from_file_location('parent_power_calculation', PARENT / 'run.py')
    calculation = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(calculation)
    return previous, report, thermal_protocol, trajectories, scale, calculation


def describe(records, protocol):
    result = {}
    for key in protocol['queries']:
        result[key] = {}
        base_model = protocol['models'][0]
        for model in protocol['models']:
            errors = [(row[key][model], row[key][base_model]) for row in records]
            if not errors:
                continue
            candidate, reference = zip(*errors, strict=True)
            result[key][model] = {'MAE_W': sum(map(abs, candidate))/len(errors), 'bias_W': sum(candidate)/len(errors),
                                  'maximum_abs_W': max(map(abs, candidate)),
                                  'wins': sum(abs(a)<abs(b) for a,b in errors),
                                  'losses': sum(abs(a)>abs(b) for a,b in errors),
                                  'ties': sum(abs(a)==abs(b) for a,b in errors)}
    return {'links': len(records), 'scores': result}


def archive_grid(grid):
    return [[g,t,*grid.cells[g,t]] for g in grid.irradiance for t in grid.temperatures]


def analyze(p, pin, dataset, grid, lab, parent):
    previous, report, thermal, scale, original = parent
    dates = previous['calendar_blocks']
    sides = previous['thermal_cases']
    predictions = [thermal['predictions'][name]['forecasts'] for name in sides]
    entries = []
    accepted = []
    missing_points = Counter()
    counts = Counter()
    for edge, eligibility, *forecasts in zip(thermal['august_edges'], report['link_ledger'], *predictions, strict=True):
        require(edge == eligibility[0] and all(f[0] == edge and len(f) == 5 for f in forecasts), 'same parent edges')
        left, right = dataset[edge-1:edge+1]
        require(right.date - left.date == timedelta(seconds=300), 'same truly adjacent links')
        estimated = {name:Q(sum(f[1:]),4*scale) for name,f in zip(sides,forecasts,strict=True)}
        reasons = original.admission(previous,lab,left,right,estimated.values())
        require(reasons == eligibility[1], 'same inherited record admission')
        if reasons:
            counts['parent_excluded'] += 1
            entries.append([edge,'parent_excluded',reasons])
            continue
        estimated['measured'] = right.temperature
        gaps = {}
        scores = {}
        for name,g in (('origin',left.irradiance),('ending',right.irradiance)):
            for case,t in estimated.items():
                query = f'{name}/{case}'
                missing, outcome = interpolate(grid,g,t)
                if missing:
                    gaps[query] = missing
                    missing_points.update(missing)
                else:
                    pred = (original.power_curve(lab,g,t),*outcome)
                    scores[query] = {model:W-right.power for model,W in zip(p['models'],pred,strict=True)}
        require(set(scores) | set(gaps) == set(p['queries']), 'complete crossed power queries')
        if gaps:
            counts['matrix_excluded'] += 1
            entries.append([edge,'matrix_excluded',gaps])
        else:
            accepted.append((right.date.day,scores))
            entries.append([edge,'scored',{}])
    counts['scored_links'] = len(accepted)
    counts['matched_parent_links'] = counts['matrix_excluded'] + counts['scored_links']
    counts['all_thermal_links'] = len(entries)
    counts['residuals'] = len(accepted)*len(p['queries'])*len(p['models'])
    require(counts['scored_links'] and counts['matched_parent_links'] == report['counts']['matched_power_links'] and
            counts['parent_excluded'] == report['counts']['excluded_links'], 'complete matched electrical cohort')
    by_block = [{'days':span,**describe([r for day,r in accepted if span[0]<=day<=span[1]],p)} for span in dates]
    return {'status':'PASS','version':p['version'],'evaluation_month':p['evaluation_month'],'freeze_sha256':pin,
            'counts':dict(counts),'lab_grid':archive_grid(grid),'ledger':entries,'missing_corner_roles':dict(missing_points),
            'pooled':describe([r for _,r in accepted],p),'blocks':by_block}


def main():
    from independent import audit

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode', choices=('capture','replay','preflight'))
    cli.add_argument('--freeze-sha256')
    args = cli.parse_args()
    p = load(HERE / 'protocol.json')
    previous, report, thermal_protocol, trajectories, scale, calculation = bound_inputs(p)
    grid = read_grid(BOOK,previous['workbook_sheet'],p['matrix_cells'],p['published_blank_cells'])
    lab = card(previous)
    require([(g,grid.cells[g,lab[0]][1]) for g in grid.irradiance] == lab[2], 'same fixed-coefficient calibration column')
    if args.mode == 'preflight':
        print(json.dumps({'status':'PASS','lab_measurements':sum(x[1] is not None for x in grid.cells.values()),
                          'archive_month':thermal_protocol['evaluation_month']}))
        return
    pin, path = args.freeze_sha256, HERE / 'freeze.json'
    require(digest(path) == pin, 'external freeze identity')
    manifest = load(path)
    require(manifest['version']==p['version'] and manifest['before_first_calculation'], 'same registered design')
    for name,sha in manifest['files_sha256'].items():
        require(digest(HERE/name)==sha,f'unchanged frozen file {name}')
    capture, out = args.mode=='capture', HERE/'results'

    def retain(name, value):
        target, data = out/f'{name}.json', encoded(value)
        if capture:
            with target.open('xb') as stream:
                stream.write(data)
        else:
            require(target.read_bytes()==data,f'exact replay {name}')

    if capture:
        out.mkdir()
        retain('first-attempt',{'exclusive':True,'freeze_sha256':pin})
    result = analyze(p,pin,raw(previous,thermal_protocol),grid,lab,(previous,report,trajectories,scale,calculation))
    retain('study',result)
    retain('audit',audit(p,previous,thermal_protocol,trajectories,scale,report,result))
    print(json.dumps({'status':'PASS','counts':result['counts'],
                      'scientific_sha256':{k:digest(out/f'{k}.json') for k in ('study','audit')}}))


if __name__ == '__main__':
    main()
