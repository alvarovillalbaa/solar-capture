"""Raw lexical reconstruction, support validation and exact coherent-trace checks."""
import csv
from collections import defaultdict
from datetime import datetime, timedelta
from decimal import Decimal
from fractions import Fraction as Q

import record


def raw_rows():
    fields = ('Gpoa', 'WIND_SPEED', 'AIR_TEMP', 'Tbom')
    with record.old.RAW.open(newline='') as stream:
        reader = csv.DictReader(stream, delimiter=';')
        reader.fieldnames = [name.strip() for name in reader.fieldnames]
        rows = []
        for i, r in enumerate(reader):
            assert None not in r and len(r) == 12
            tokens = [r[key].strip() for key in fields]
            values = [None if v in ('', 'NA', 'NaN', 'nan') else Q(Decimal(v)) for v in tokens]
            source = dict(zip(fields, values, strict=True))
            reasons = ['missing:'+k for k in ('Tbom', 'AIR_TEMP', 'Gpoa', 'WIND_SPEED') if source[k] is None]
            for key, label in [('Gpoa', 'irradiance'), ('WIND_SPEED', 'wind')]:
                if source[key] is not None and source[key] < 0:
                    reasons.append('negative:'+label)
            t = datetime.strptime(r['Date']+' '+r['Time'], '%d.%m.%Y %H:%M:%S')
            assert t.year == 2018 and t.month == 7
            rows.append(record.Row(i, t.isoformat(), *values, tuple(reasons)))
    return rows


def links_from_raw(rows, p, ledger, ids):
    assert len(rows) == len(ledger)
    previous = None
    pairs = []
    for row, log in zip(rows, ledger, strict=True):
        assert log['source_row'] == row.source_row and log['source_reasons'] == list(row.reasons)
        at = datetime.fromisoformat(row.label)
        if previous is None:
            expected = ['first']
        else:
            left, earlier = previous
            expected = []
            if at != earlier + timedelta(seconds=p['literal_step_seconds']):
                expected.append('interval')
            if left.reasons or row.reasons:
                expected.append('endpoint_refused')
            if not expected:
                pairs.append((left, row))
        assert log['link_reasons'] == expected
        previous = row, at
    assert ids == [b.source_row for _, b in pairs]
    return pairs


def bounds(raw_at, side, ids, normalized, ordered):
    lines = []
    for i in ids:
        left, right = raw_at[i][0], raw_at[i][1]
        force = left if side == 'left' else right
        d = right.backside-force.air
        slope = force.air-left.backside
        if normalized:
            slope -= d
        lines.append((d, slope, force.G, force.wind))
    if len(lines) == 0:
        return Q(0), Q(0)
    if len(lines) == 1:
        return -lines[0][0], -lines[0][1]
    assert len(lines) == 2 and ids[0] != ids[1]
    a, b = lines
    assert (a[2] <= b[2] and a[3] >= b[3]) if ordered else a[2:] == b[2:]
    return (a[0]-b[0])/2, (a[1]-b[1])/2


def verify_shape_and_errors(pairs, side, values, x, error, normalized, ordered):
    by_input = defaultdict(dict)
    for (a, b), s in zip(pairs, values, strict=True):
        force = a if side == 'left' else b
        # Reconstruct the target directly in temperature coordinates.
        take, prior, ambient = b.backside, a.backside, force.air
        target = (1-x)*take-x*prior-(1-2*x)*ambient if normalized else take-x*prior-(1-x)*ambient
        assert s >= 0 and abs(target-s) <= error
        same_wind = by_input[force.wind]
        assert same_wind.get(force.G, s) == s
        same_wind[force.G] = s
    if ordered:
        # Visit wind descending and query on irradiance, transposing the primary index.
        gs = sorted({g for group in by_input.values() for g in group})
        ranks = {g: i for i, g in enumerate(gs)}
        width = 1 << (len(gs)-1).bit_length()
        tree = [Q(0)]*(2*width)
        for wind in sorted(by_input, reverse=True):
            for g, value in sorted(by_input[wind].items()):
                i = width+ranks[g]
                assert tree[i] <= value
                node = i
                while node > 1:
                    if node % 2:
                        assert tree[node-1] <= value
                    node //= 2
                tree[i] = value
                while i > 1:
                    i //= 2
                    tree[i] = max(tree[2*i], tree[2*i+1])


def verify_fit(fit, pairs, raw_at, side, family, kind, p):
    steady = kind == 'steady'
    normalized = kind == 'trace_relaxation'
    x = Q(0) if steady else Q(fit['parameter'])
    upper = Q(1, 2) if normalized else Q(1)
    error = Q(fit['error_K'])
    assert 0 <= x <= upper and error >= 0
    if not steady:
        assert fit['attained'] is (x < upper)
        assert 0 < fit['iterations'] <= p['max_active_line_iterations']
    ordered = family == 'joint_order'
    slopes = []
    for ids in fit['active_rows']:
        assert all(type(i) is int and i in raw_at for i in ids)
        a, b = bounds(raw_at, side, ids, normalized, ordered)
        assert a+x*b == error
        slopes.append(b)
    assert slopes
    if not steady:
        assert max(slopes) >= 0 if x == 0 else min(slopes) <= 0 if x == upper else min(slopes) <= 0 <= max(slopes)
        # At the excluded right endpoint strict negative support certifies
        # that no smaller coefficient attains the envelope infimum.
        if x == upper:
            assert min(slopes) < 0
    response = list(map(Q, fit['scaled_rise_K']))
    verify_shape_and_errors(pairs, side, response, x, error, normalized, ordered)
    return x, response


def exact_maximum(pairs, side, memory, drive):
    source_index = None
    max_error = Q(0)
    for (a, b), shift in zip(pairs, drive, strict=True):
        if a.source_row != source_index:
            temperature = a.backside
        ambient = a.air if side == 'left' else b.air
        temperature = memory*temperature + (1-memory)*ambient + shift
        max_error = max(max_error, abs(temperature-b.backside))
        source_index = b.source_row
    return max_error


def verify_case(r, pairs, raw_at, side, family, p):
    candidates = {}
    for kind in ('steady', 'conditional', 'trace_relaxation'):
        x, s = verify_fit(r[kind], pairs, raw_at, side, family, kind, p)
        if kind == 'steady' or r[kind]['attained']:
            candidates[kind] = (x/(1-x), [v/(1-x) for v in s]) if kind == 'trace_relaxation' else (x, s)
    assert set(candidates) == set(r['coherent_candidates'])
    uppers = []
    for kind, (memory, drive) in candidates.items():
        c = r['coherent_candidates'][kind]
        assert Q(c['memory']) == memory and 0 <= memory < 1
        lo, hi = map(Q, c['maximum_error_K'])
        assert 0 <= lo <= exact_maximum(pairs, side, memory, drive) <= hi
        uppers.append(hi)
    lower, upper = map(Q, r['trace_optimum_bounds_K'])
    assert lower == Q(r['trace_relaxation']['error_K']) <= upper == min(uppers)
    for b in p['tested_budgets_K']:
        allowed = {'EXCLUDED': Q(b) < lower, 'OPEN': lower <= Q(b) < upper, 'DEMONSTRATED': Q(b) >= upper}
        assert allowed[r['trace_budgets'][b]]
    return len(candidates)


def run(pin, study_sha, value, p):
    record.parents()
    assert all(value[k] == v for k, v in record.header(pin, p).items())
    rows = raw_rows()
    assert rows == record.accepted_rows(p)
    pairs = links_from_raw(rows, p, value['row_ledger'], value['edge_ids'])
    counts = record.counts(rows, value['row_ledger'], pairs)
    assert counts == value['counts']
    by_index = {b.source_row: (a, b) for a, b in pairs}
    assert set(value['roles']) == set(p['forcing_sides'])
    candidates = 0
    for side, roles in value['roles'].items():
        assert set(roles) == set(p['families'])
        for family, role in roles.items():
            candidates += verify_case(role, pairs, by_index, side, family, p)
    return {'status': 'PASS', 'freeze_sha256': pin, 'study_sha256': study_sha, 'counts': counts,
            'literal_thermal_slots_checked': 4*len(rows), 'raw_affine_prediction_checks': 12*len(pairs),
            'exact_candidate_traces': candidates, 'exact_coherent_steps': candidates*len(pairs),
            'physical_validation': False}
