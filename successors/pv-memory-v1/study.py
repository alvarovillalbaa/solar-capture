"""Fit exact relaxations and bound explicit coherent traces."""
from fractions import Fraction as Q

import record
import solver


def coherent(samples, coefficient, drive, bits):
    scale = 1 << bits
    previous_index = -2
    low = high = max_lower = max_upper = Q(0)
    for sample, response in zip(samples, drive, strict=True):
        if sample.index != previous_index+1:
            low = high = Q(0)
        innovation = sample.current - coefficient*sample.previous - response
        low = Q(((coefficient*low+innovation)*scale).__floor__(), scale)
        high = Q(((coefficient*high+innovation)*scale).__ceil__(), scale)
        max_lower = max(max_lower, low, -high)
        max_upper = max(max_upper, high, -low)
        previous_index = sample.index
    return [max_lower, max_upper]


def analyze(samples, ordered, p):
    conditional = solver.Envelope(samples, ordered, False)
    zero = solver.steady(conditional)
    fit = solver.optimize(conditional, Q(1), p['max_active_line_iterations'])
    relaxed = solver.optimize(solver.Envelope(samples, ordered, True), Q(1, 2), p['max_active_line_iterations'])
    candidates = {'steady': (Q(0), zero['scaled_rise_K'])}
    if fit['attained']:
        candidates['conditional'] = (fit['parameter'], fit['scaled_rise_K'])
    if relaxed['attained']:
        x = relaxed['parameter']
        candidates['trace_relaxation'] = (x/(1-x), [s/(1-x) for s in relaxed['scaled_rise_K']])
    traces = {kind: {'memory': memory, 'maximum_error_K': coherent(samples, memory, drive, p['trace_enclosure_bits'])}
              for kind, (memory, drive) in candidates.items()}
    upper = min(v['maximum_error_K'][1] for v in traces.values())
    lower = relaxed['error_K']
    assert lower <= upper
    return {'steady': zero, 'conditional': fit, 'trace_relaxation': relaxed, 'coherent_candidates': traces,
            'trace_optimum_bounds_K': [lower, upper],
            'trace_budgets': {b: 'EXCLUDED' if Q(b) < lower else 'DEMONSTRATED' if Q(b) >= upper else 'OPEN'
                              for b in p['tested_budgets_K']}}


def run(pin, p):
    record.parents()
    rows = record.accepted_rows(p)
    ledger, links = record.matrix(rows, p['literal_step_seconds'])
    assert links
    result = {}
    for side in p['forcing_sides']:
        points = list(record.samples(links, side))
        result[side] = {family: analyze(points, family == 'joint_order', p) for family in p['families']}
    return {**record.header(pin, p), 'counts': record.counts(rows, ledger, links), 'row_ledger': ledger,
            'edge_ids': [right.source_row for _, right in links], 'roles': result}
