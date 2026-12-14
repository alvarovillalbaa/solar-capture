"""Exact two-dimensional sublevels with small replayable dual certificates."""
from fractions import Fraction as Q
from itertools import combinations


def residuals(rows, pair):
    u0, u1 = pair
    assert u0 > 0 and u1 >= 0
    return [r['G']/(u0+u1*r['wind'])-r['rise'] for r in rows]


def primal(rows, pair):
    errors = residuals(rows, pair)
    maximum = max(map(abs, errors))
    return {'status': 'FINITE_POSITIVE_WITNESS', 'U0': pair[0], 'U1': pair[1],
            'maximum_absolute_residual_K': maximum,
            'maximal_rows': [r['source_row'] for r, error in zip(rows, errors) if abs(error) == maximum]}


def derive_box(rows, upper):
    candidates = [r for r in rows if r['G'] > 0 and r['wind'] > 0 and r['rise'] > upper]
    if not candidates:
        raise ValueError('no source-derived global finite box;do not impose arbitrary parameter caps')
    row = max(candidates, key=lambda r: (r['rise'], -r['source_row']))
    bound = row['G']/(row['rise']-upper)
    return {'source_row': row['source_row'], 'seed_upper_K': upper,
            'U0_upper': bound, 'U1_upper': bound/row['wind']}


def constraint(cid, a, b, c):
    return {'id': cid, 'normal': (Q(a), Q(b)), 'rhs': Q(c)}


def constraints(rows, delta, box):
    assert delta >= 0 and delta <= box['seed_upper_K']
    cs = [constraint('axis:u0', -1, 0, 0), constraint('axis:u1', 0, -1, 0),
          constraint('box:u0', 1, 0, box['U0_upper']), constraint('box:u1', 0, 1, box['U1_upper'])]
    for row in rows:
        G, w, d, rid = [row[k] for k in ['G', 'wind', 'rise', 'source_row']]
        if G == 0:
            if abs(d) > delta:
                return cs, {'status': 'ROW_REFUTATION', 'source_row': rid, 'reason': 'dark_residual_exceeds_allowance'}
            continue
        if d+delta <= 0:
            return cs, {'status': 'ROW_REFUTATION', 'source_row': rid, 'reason': 'positive_irradiance_requires_positive_rise'}
        cs.append(constraint('row:'+str(rid)+':lower', -1, -w, -G/(d+delta)))
        if d-delta > 0:
            cs.append(constraint('row:'+str(rid)+':upper', 1, w, G/(d-delta)))
    return cs, None


def rectangle(box):
    x, y = box['U0_upper'], box['U1_upper']
    return [(Q(0), Q(0), frozenset([0, 1])), (x, Q(0), frozenset([1, 2])),
            (x, y, frozenset([2, 3])), (Q(0), y, frozenset([0, 3]))]


def clip(poly, cid, cs):
    c = cs[cid]
    a, b = c['normal']
    value = lambda p: a*p[0]+b*p[1]-c['rhs']
    result = []
    prev = poly[-1]
    for cur in poly:
        sp, sc = value(prev), value(cur)
        if (sp > 0) != (sc > 0):
            t = sp/(sp-sc)
            active = prev[2] if t == 0 else cur[2] if t == 1 else prev[2] & cur[2]
            result.append((prev[0]+t*(cur[0]-prev[0]), prev[1]+t*(cur[1]-prev[1]), active | {cid}))
        if sc <= 0:
            result.append((cur[0], cur[1], cur[2] | ({cid} if sc == 0 else set())))
        prev = cur
    unique = []
    for x, y, active in result:
        found = next((i for i, p in enumerate(unique) if p[:2] == (x, y)), None)
        if found is None:
            unique.append((x, y, frozenset(active)))
        else:
            old = unique[found]
            unique[found] = (x, y, old[2] | active)
    return unique


def det(a, b):
    return a[0]*b[1]-a[1]*b[0]


def certificate(cs, pool, axis_bound=False):
    pool = sorted(set(pool))

    def accepted(indices, weights):
        if any(w < 0 for w in weights) or not any(weights):
            return None
        normals = [sum((w*cs[i]['normal'][k] for i, w in zip(indices, weights)), Q(0)) for k in [0, 1]]
        rhs = sum((w*cs[i]['rhs'] for i, w in zip(indices, weights)), Q(0))
        if normals != ([Q(1), Q(0)] if axis_bound else [Q(0), Q(0)]):
            return None
        if not (rhs <= 0 if axis_bound else rhs < 0):
            return None
        if not axis_bound:
            total = sum(weights)
            weights = [w/total for w in weights]
            rhs /= total
        return {'terms': [{'constraint': cs[i]['id'], 'weight': w} for i, w in zip(indices, weights) if w],
                'weighted_rhs': rhs, 'weighted_normal': [1, 0] if axis_bound else [0, 0]}

    for i in pool:
        a, b = cs[i]['normal']
        if axis_bound and a > 0 and b == 0:
            found = accepted([i], [1/a])
        elif not axis_bound and a == b == 0:
            found = accepted([i], [Q(1)])
        else:
            found = None
        if found:
            return found
    for i, j in combinations(pool, 2):
        a, b = cs[i]['normal'], cs[j]['normal']
        determinant = det(a, b)
        if axis_bound and determinant:
            weights = [b[1]/determinant, -a[1]/determinant]
        elif not axis_bound and not determinant:
            k = 0 if a[0] or b[0] else 1
            weights = [abs(b[k]), abs(a[k])]
        else:
            continue
        found = accepted([i, j], weights)
        if found:
            return found
    if not axis_bound:
        for i, j, k in combinations(pool, 3):
            a, b, c = [cs[n]['normal'] for n in [i, j, k]]
            weights = [det(b, c), det(c, a), det(a, b)]
            if all(w <= 0 for w in weights):
                weights = [-w for w in weights]
            found = accepted([i, j, k], weights)
            if found:
                return found
    raise ValueError('no exact short dual certificate;retain unresolved failure')


def feasible(rows, delta, box):
    cs, refusal = constraints(rows, delta, box)
    if refusal:
        return refusal
    poly = rectangle(box)
    for cid in range(4, len(cs)):
        next_poly = clip(poly, cid, cs)
        if not next_poly:
            pool = {cid} | set().union(*(v[2] for v in poly))
            return {'status': 'GLOBAL_DUAL_REFUTATION', 'certificate': certificate(cs, pool)}
        poly = next_poly
    chosen = max(poly, key=lambda v: (v[0], -v[1]))
    if chosen[0] == 0:
        pool = set().union(*(v[2] for v in poly))
        return {'status': 'STRICT_U0_BOUNDARY_REFUTATION', 'certificate': certificate(cs, pool, axis_bound=True)}
    witness = primal(rows, chosen[:2])
    assert witness['maximum_absolute_residual_K'] <= delta
    return witness


def search(rows, cards, width, maximum=64, budgets=()):
    seeds = [primal(rows, tuple(card)) for card in cards]
    seed = min(seeds, key=lambda p: p['maximum_absolute_residual_K'])
    upper = seed['maximum_absolute_residual_K']
    box = derive_box(rows, upper)

    def query(delta):
        if delta >= box['seed_upper_K']:
            result = seed
        else:
            result = feasible(rows, delta, box)
        return {'allowance_K': delta, **result}

    zero = query(Q(0))
    lower = Q(0)
    upper_witness = seed
    history = []
    if zero['status'] == 'FINITE_POSITIVE_WITNESS':
        upper = Q(0)
        upper_witness = {k: v for k, v in zero.items() if k != 'allowance_K'}
    else:
        while upper-lower > width:
            if len(history) >= maximum:
                raise ValueError('registered iteration cap')
            delta = (lower+upper)/2
            result = query(delta)
            history.append(result)
            if result['status'] == 'FINITE_POSITIVE_WITNESS':
                upper = delta
                upper_witness = {k: v for k, v in result.items() if k != 'allowance_K'}
            else:
                lower = delta
    return {'seed_cards': seeds, 'derived_box': box, 'zero_query': zero, 'bisections': history,
            'registered_budget_queries': [query(Q(b)) for b in budgets],
            'minimax_interval_K': [lower, upper], 'upper_witness': upper_witness,
            'finite_optimizer_attainment_claimed': False, 'unique_coefficients_claimed': False}
