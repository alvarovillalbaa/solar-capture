"""Evaluate a predeclared convex blend of the extremal one-step responses."""
import argparse
from datetime import datetime, timezone
from fractions import Fraction as Q
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER/'successors/pv-memory-v1'
OUT = OWNER/'docs/results/2026/11-24'
sys.path.insert(0, str(STAGE))
import audit
import record
from study import coherent

FREEZE = 'e6c18b03cabe5bdb0f7b56300f43488a68b230e178a5a0955ab12e052149cb69'
PINS = {'results/study.json': '6c7c569139eed1bdbd7e9eec66c6921c8d4ea8408cf385949a1d9c3c81117493',
        'results/audit.json': 'f7c6a64694bb6626d21994bc03fb2c448a1979017885c671745fa8c128b8486b'}
CARD = OUT/'pv-memory-blend-freeze.json'
RESULT = OUT/'pv-memory-blend.json'


def header():
    return {'version': 'en01/pv-memory-blend/1.0.0', 'parent_scientific_freeze': FREEZE, 'parent_pins': PINS,
            'code_sha256': record.sha(Path(__file__)), 'forcing_sides': ['left', 'right'], 'family': 'joint_order',
            'memory': 'same attained conditional optimum for each side',
            'blend_fractions': [Q(i, 8) for i in range(9)], 'rounding_bits': 80,
            'cohort_rule': 'Identical parent links and once-per-run observed initial state.',
            'registration': 'Exploratory extension after exposure to both first memory fits. Freeze before evaluating any blend.',
            'physical_validation': False}


def upper_drive(samples, memory, error):
    values = [x.current-memory*x.previous+error for x in samples]
    groups = {}
    for i, sample in enumerate(samples):
        groups.setdefault(sample.point, []).append(i)
    ranks = {w: i+1 for i, w in enumerate(sorted({w for _, w in groups}, reverse=True))}
    tree = [None]*(len(ranks)+1)
    limiting = [None]*len(values)
    for point in sorted(groups, reverse=True):
        local = groups[point]
        k = min(local, key=values.__getitem__)
        rank = ranks[point[1]]
        j = rank
        while j:
            index = tree[j]
            if index is not None and values[index] < values[k]:
                k = index
            j -= j & -j
        j = rank
        while j < len(tree):
            if tree[j] is None or values[k] < values[tree[j]]:
                tree[j] = k
            j += j & -j
        for i in local:
            limiting[i] = k
    return [values[k] for k in limiting], [samples[k].index for k in limiting]


def result(p, freeze_pin):
    prereg = record.load(CARD)
    assert record.sha(CARD) == freeze_pin
    assert record.encoded({k: v for k, v in prereg.items() if k != 'frozen_at'}) == record.encoded(header())
    record.old.verify_files(STAGE, PINS)
    s = record.load(STAGE/'results/study.json')
    a = record.load(STAGE/'results/audit.json')
    assert s['status'] == a['status'] == 'PASS' and a['study_sha256'] == PINS['results/study.json']
    rows = audit.raw_rows()
    links = audit.links_from_raw(rows, p, s['row_ledger'], s['edge_ids'])
    choices = {}
    for side in prereg['forcing_sides']:
        fit = s['roles'][side]['joint_order']['conditional']
        assert fit['attained']
        memory, error = Q(fit['parameter']), Q(fit['error_K'])
        samples = list(record.samples(links, side))
        lower = list(map(Q, fit['scaled_rise_K']))
        upper, supporting = upper_drive(samples, memory, error)
        audit.verify_shape_and_errors(links, side, upper, memory, error, False, True)
        by_id = {sample.index: sample for sample in samples}
        for y, l, u, source_id in zip(samples, lower, upper, supporting, strict=True):
            descendant = by_id[source_id]
            assert y.point[0] <= descendant.point[0] and y.point[1] <= descendant.point[1]
            assert u == descendant.current-memory*descendant.previous+error >= l >= 0
        outcomes = []
        for raw_mix in prereg['blend_fractions']:
            mix = Q(raw_mix)
            drive = [(1-mix)*l+mix*u for l, u in zip(lower, upper, strict=True)]
            bound = coherent(samples, memory, drive, prereg['rounding_bits'])
            exact = audit.exact_maximum(links, side, memory, drive)
            assert bound[0] <= exact <= bound[1]
            outcomes.append({'fraction_of_upper': mix, 'trace_error_K': bound})
        best = min(outcomes, key=lambda c: c['trace_error_K'][1])
        choices[side] = {'memory': memory, 'conditional_error_K': error, 'maximal_scaled_rise_K': upper,
                         'maximality_support': supporting, 'trace_trials': outcomes, 'best_trial': best,
                         'ten_K_trace_demonstrated': best['trace_error_K'][1] <= 10}
    return {'version': prereg['version'], 'status': 'PASS', 'freeze_sha256': freeze_pin, 'studied_links': len(links),
            'choices': choices, 'exact_trace_steps_rebuilt': len(links)*18, 'physical_validation': False}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('phase', choices=['freeze', 'capture', 'replay'])
    cli.add_argument('--freeze-sha256')
    cli.add_argument('--result-sha256')
    a = cli.parse_args()
    p = record.checked(FREEZE)
    if a.phase == 'freeze':
        assert not RESULT.exists()
        record.write(CARD, {**header(), 'frozen_at': datetime.now(timezone.utc).isoformat()})
        print(record.sha(CARD))
        return
    data = result(p, a.freeze_sha256)
    if a.phase == 'capture':
        record.write(RESULT, data)
    else:
        assert record.sha(RESULT) == a.result_sha256 and RESULT.read_bytes() == record.encoded(data)
    print(record.encoded({'status': 'PASS', 'result_sha256': record.sha(RESULT),
                          'best': {side: row['best_trial'] for side, row in data['choices'].items()}}).decode(), end='')


if __name__ == '__main__':
    main()
