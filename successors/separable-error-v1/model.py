"""Global relative-box feasibility via exact multiplicative difference constraints."""
from fractions import Fraction as Q
from itertools import combinations
from math import prod


def edges(rows, allowance):
    eta = Q(allowance)
    if not 0 <= eta < 1 or not rows:
        raise ValueError('positive relative box')
    coordinates, identifiers, result = set(), set(), []
    for r in rows:
        g, t, p = map(Q, [r['G'], r['T'], r['P']])
        if p <= 0 or (g, t) in coordinates or r['source_row'] in identifiers:
            raise ValueError('unique positive source points')
        coordinates.add((g, t))
        identifiers.add(r['source_row'])
        a, z = 'G:' + str(g), 'T:' + str(t)
        for u, v, weight, side in [(z, a, (1 + eta) * p, 'upper'), (a, z, 1 / ((1 - eta) * p), 'lower')]:
            result.append({'from': u, 'to': v, 'multiplier': weight, 'source_row': r['source_row'], 'side': side})
    return result


def feasible(rows, allowance):
    eta = Q(allowance)
    es = edges(rows, eta)
    nodes = sorted({e[k] for e in es for k in ['from', 'to']})
    distance = {n: Q(1) for n in nodes}
    previous = {}
    for _ in range(len(nodes)):
        changed = None
        for i, edge in enumerate(es):
            u, v, w = edge['from'], edge['to'], edge['multiplier']
            if distance[v] > distance[u] * w:
                distance[v] = distance[u] * w
                previous[v] = i
                changed = v
        if changed is None:
            anchor = 'T:25' if 'T:25' in nodes else nodes[0]
            scale = distance[anchor]
            return {'status': 'SEPARABLE_WITHIN_BOX', 'relative_allowance': eta,
                    'positive_potentials': {n: distance[n] / scale for n in nodes}}
    vertex = changed
    for _ in nodes:
        vertex = es[previous[vertex]]['from']
    back, current = [], vertex
    while True:
        edge = es[previous[current]]
        back.append(edge)
        current = edge['from']
        if current == vertex:
            break
        assert len(back) <= len(nodes)
    cycle = list(reversed(back))
    at = min(range(len(cycle)), key=lambda j: (cycle[j]['from'], cycle[j]['to'], cycle[j]['source_row'], cycle[j]['side']))
    cycle = cycle[at:] + cycle[:at]
    multiplier = prod(e['multiplier'] for e in cycle)
    assert multiplier < 1
    return {'status': 'NO_SEPARABLE_FIT_IN_BOX', 'relative_allowance': eta,
            'cycle': [{k: v for k, v in e.items() if k != 'multiplier'} for e in cycle], 'cycle_multiplier': multiplier}


def minimize(rows, upper, steps):
    low = feasible(rows, 0)
    if low['status'] == 'SEPARABLE_WITHIN_BOX':
        return {'relative_minimum_interval': [Q(0), Q(0)], 'lower_infeasibility': None, 'upper_feasibility': low, 'bisection_steps': 0}
    lo, hi = Q(0), Q(upper)
    high = feasible(rows, hi)
    if high['status'] != 'SEPARABLE_WITHIN_BOX':
        raise ValueError('registered upper bracket not feasible')
    for _ in range(steps):
        middle = (lo + hi) / 2
        current = feasible(rows, middle)
        if current['status'] == 'SEPARABLE_WITHIN_BOX':
            hi, high = middle, current
        else:
            lo, low = middle, current
    return {'relative_minimum_interval': [lo, hi], 'lower_infeasibility': low, 'upper_feasibility': high, 'bisection_steps': steps}


def rectangles(rows, allowance):
    lookup = {(Q(r['G']), Q(r['T'])): Q(r['P']) for r in rows}
    gs = sorted({g for g, _ in lookup})
    ts = sorted({t for _, t in lookup})
    eta = Q(allowance)
    cap = ((1 + eta) / (1 - eta)) ** 2
    result = []
    for a, b in combinations(gs, 2):
        for c, d in combinations(ts, 2):
            if all((g, t) in lookup for g in [a, b] for t in [c, d]):
                ratio = lookup[a, c] * lookup[b, d] / (lookup[a, d] * lookup[b, c])
                result.append({'G': [a, b], 'T': [c, d], 'cross_ratio': ratio, 'individually_feasible': 1 / cap <= ratio <= cap})
    return result


def counterexample(inp):
    rows = [{'source_row': 3 * i + j, 'G': Q(i + 1), 'T': Q(j + 1), 'P': Q(value)}
            for i, line in enumerate(inp['authored_counterexample_power']) for j, value in enumerate(line)]
    eta = Q(inp['counterexample_test_allowance'])
    exact = Q(inp['counterexample_exact_minimum'])
    four = rectangles(rows, eta)
    refused = feasible(rows, eta)
    assert len(four) == 9 and all(r['individually_feasible'] for r in four) and refused['status'] == 'NO_SEPARABLE_FIT_IN_BOX'
    assert exact == Q(3, 5) and all(abs(Q(4, 5) / r['P'] - 1) <= exact for r in rows)
    # Three upper constraints atP=1/2 and three lower constraints atP=2.
    critical_multiplier = (((1 + exact) / 2) / (2 * (1 - exact))) ** 3
    assert critical_multiplier == 1
    return {'rows': rows, 'rectangle_tests': four, 'test_allowance': eta, 'global_refusal': refused,
            'exact_global_minimum': exact, 'attaining_constant_fit': Q(4, 5),
            'critical_cycle_multiplier_at_minimum': critical_multiplier,
            'authored_not_source_data': True, 'all_rectangles_suffice_for_joint_feasibility': False}
