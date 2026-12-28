"""Separate source reading and Decimal45 propagation; no primary physics imports."""
from collections import Counter
from datetime import datetime, timedelta, timezone
from decimal import Decimal as D, localcontext
from fractions import Fraction as Q
import hashlib
from pathlib import Path
import sys
import time
import chron_records as record

old = record.module('_chronology_lexemes', record.PARENT/'audit_math.py')
VECTOR_ENERGIES = ['dc_J', 'external_heat_J', 'net_AC_J', 'storage_J']
VECTOR_TEMPERATURES = ['initial_temperature_C', 'final_temperature_C', 'temperature_range_C']


def independent_process():
    forbidden = {record.HERE/'chron_model.py', record.HERE/'study.py', record.PARENT/'model.py', record.PARENT/'source.py'}
    assert all(not getattr(m, '__file__', None) or Path(m.__file__).resolve() not in forbidden for m in list(sys.modules.values())), 'primary physics/source imported'


def number(token):
    value = old.R(token)
    return Q(value.n, value.d)


def decimal(value):
    return D(value.numerator)/D(value.denominator) if isinstance(value, Q) else D(str(value))


def schedule(values, certificate, endpoint, kind, p):
    direct, sky, reflected, air, wind = values[:5]
    mean0 = (sky+reflected)*p['diffuse_factor']
    mean = mean0+(direct if endpoint else 0)
    h = p['h0_W_m2K']+wind*p['hwind_W_m2K_per_m_s']
    U = min(Q(2000), h*(120-air)/(p['absorptance']-p['efficiency']*(1-95*p['q'])))
    assert endpoint in [0, 1] and kind in ['constant', 'early_high', 'late_high']
    assert 0 <= mean <= U and min(direct, sky, reflected, wind) >= 0 and wind <= 60 and -60 <= air <= 65
    if mean == 0:
        assert certificate == [] or mean0 == 0
    if kind == 'constant' or not mean:
        cells = [(mean, Q(3600))]
    else:
        assert len(certificate) == 9
        left, right = certificate[7:9]
        if left == -1:
            assert right == -1
            peak = U
        else:
            assert left >= 125*2**24 and 0 <= right-left <= 1
            peak = Q(left, 2**24)
            def poly(e):
                coefficient = h+p['cooling']
                target = p['inverter_W']/p['bus']
                return p['efficiency']*p['q']*p['absorptance']*e*e-p['efficiency']*(coefficient*(1-p['q']*(air-25))+p['q']*target)*e+target*coefficient
            assert poly(peak) >= 0 >= poly(Q(right, 2**24)), 'source clipping support'
        assert 0 < peak <= U
        lower, upper = (Q(0), peak) if mean <= peak else (peak, U)
        high_fraction = (mean-lower)/(upper-lower)
        cells = [(upper, 3600*high_fraction), (lower, 3600*(1-high_fraction))]
        if kind == 'late_high':
            cells = cells[::-1]
        cells = [(e, d) for e, d in cells if d]
    assert all(0 <= e <= U and d > 0 for e, d in cells)
    assert sum(d for e, d in cells) == 3600 and sum(e*d for e, d in cells) == 3600*mean
    return cells, h


def step(states, irradiance, seconds, air, coefficient, capacity, p, fan):
    # Independently written affine heat balance and clipping via a temperature threshold.
    one = D(1)
    b = p['efficiency']*irradiance*min(one, irradiance/D(125))
    cooling_rate = (coefficient-p['q']*b)/capacity
    assert cooling_rate > 0 and seconds > 0
    target = (p['absorptance']*irradiance-b*(one+25*p['q'])+coefficient*air)/(capacity*cooling_rate)
    assert -D(60)-D('1e-40') <= target <= D(120)+D('1e-40')
    decay = (-cooling_rate*seconds).exp()
    residence = (one-decay)/cooling_rate
    end, dc, heat, output = [], [], [], []
    largest = D(0)
    for initial in states:
        distance = initial-target
        final = target+distance*decay
        integrated_temperature = target*seconds+distance*residence
        generated = b*((one+25*p['q'])*seconds-p['q']*integrated_temperature)
        exchange = coefficient*(integrated_temperature-air*seconds)
        uncut = p['bus']*generated
        start_power = p['bus']*b*(one+p['q']*(25-initial))
        finish_power = p['bus']*b*(one+p['q']*(25-final))
        limit = p['inverter_W']
        if max(start_power, finish_power) <= limit:
            exported = uncut
        elif min(start_power, finish_power) >= limit:
            exported = limit*seconds
        else:
            threshold = (one+25*p['q']-limit/(p['bus']*b))/p['q']
            crossing = ((initial-target)/(threshold-target)).ln()/cooling_rate
            assert 0 <= crossing <= seconds
            before_decay = (-cooling_rate*crossing).exp()
            first_temperature = target*crossing+distance*(one-before_decay)/cooling_rate
            first_energy = p['bus']*b*((one+25*p['q'])*crossing-p['q']*first_temperature)
            exported = limit*crossing+(uncut-first_energy) if start_power > limit else first_energy+limit*(seconds-crossing)
        area = p['aperture_m2']
        residual = area*(p['absorptance']*irradiance*seconds-generated-exchange-capacity*(final-initial))
        largest = max(largest, abs(residual))
        assert abs(residual) < D('1e-28'), 'Decimal analytic balance'
        end.append(final)
        dc.append(area*generated)
        heat.append(area*exchange)
        output.append(exported-fan*seconds)
    assert end[0] <= end[1] <= end[2]
    return end, {'dc_J': dc, 'external_heat_J': heat, 'net_AC_J': output,
        'absorbed_J': p['aperture_m2']*p['absorptance']*irradiance*seconds,
        'auxiliary_J': fan*seconds, 'max_segment_balance_abs_J': largest}


class Ledger:
    def __init__(self, initial, capacity, area):
        self.initial, self.final = initial[:], initial[:]
        self.capacity, self.area = capacity, area
        self.vectors = {k: [D(0)]*3 for k in VECTOR_ENERGIES[:3]}
        self.scalars = {k: D(0) for k in ['absorbed_J', 'auxiliary_J']}
        self.range = [min(initial), max(initial)]
        self.hours = self.segments = 0
        self.residual = D(0)

    def add(self, final, energies):
        self.final = final[:]
        self.range = [min(self.range[0], *final), max(self.range[1], *final)]
        for name, values in self.vectors.items():
            self.vectors[name] = [a+b for a, b in zip(values, energies[name], strict=True)]
        for name in self.scalars:
            self.scalars[name] += energies[name]
        self.residual = max(self.residual, energies['max_segment_balance_abs_J'])
        self.segments += 1

    def result(self):
        return {**self.vectors, **self.scalars, 'initial_temperature_C': self.initial,
            'final_temperature_C': self.final, 'temperature_range_C': self.range,
            'storage_J': [self.area*self.capacity*(b-a) for a, b in zip(self.initial, self.final, strict=True)],
            'hours': self.hours, 'segments': self.segments, 'max_segment_balance_abs_J': self.residual}


def combine(rows, capacity, area):
    result = {'initial_temperature_C': rows[0]['initial_temperature_C'], 'final_temperature_C': rows[-1]['final_temperature_C'],
        'temperature_range_C': [min(r['temperature_range_C'][0] for r in rows), max(r['temperature_range_C'][1] for r in rows)],
        'hours': sum(r['hours'] for r in rows), 'segments': sum(r['segments'] for r in rows),
        'max_segment_balance_abs_J': max(r['max_segment_balance_abs_J'] for r in rows)}
    for a, b in zip(rows, rows[1:]):
        assert a['final_temperature_C'] == b['initial_temperature_C'], 'independent calendar continuity'
    for name in VECTOR_ENERGIES[:3]:
        result[name] = [sum(r[name][i] for r in rows) for i in range(3)]
    for name in ['absorbed_J', 'auxiliary_J']:
        result[name] = sum(r[name] for r in rows)
    result['storage_J'] = [area*capacity*(b-a) for a, b in zip(result['initial_temperature_C'], result['final_temperature_C'], strict=True)]
    return result


def pack(value):
    if isinstance(value, D):
        return str(value)
    if isinstance(value, dict):
        return {k: pack(v) for k, v in value.items()}
    if isinstance(value, list):
        return [pack(v) for v in value]
    return value


def reconstruct(protocol):
    independent_process()
    parent, manifests, certificates = record.upstream()
    rational = {k: Q(v.n, v.d) for k, v in old.cards(old.parse((record.OWNER/'configs/designs.json').read_bytes())).items()}
    assert {k: str(v) for k, v in rational.items()} == parent['model_cards_exact']
    p = {k: decimal(v) for k, v in rational.items()}
    offset, histories, sources, counts = 0, [], [], Counter()
    began = time.monotonic()
    for site, path, ancestor in manifests:
        doc, prior = old.parse(path.read_bytes()), old.parse(ancestor.read_bytes())
        rows, oldrows = doc['outputs']['hourly'], prior['outputs']['hourly']
        assert len(rows) == len(oldrows) == 26280 and doc['meta']['outputs']['hourly']['timestamp'] == 'hourly averages'
        assert number(doc['inputs']['location']['latitude']) == Q(site['latitude_exact'])
        assert number(doc['inputs']['location']['longitude']) == Q(site['longitude_exact'])
        assert doc['inputs']['meteo_data']['radiation_db'] == 'PVGIS-ERA5'
        assert doc['inputs']['meteo_data']['use_horizon'] is False
        fixed = doc['inputs']['mounting_system']['fixed']
        assert number(fixed['slope']['value']) == 30 and number(fixed['azimuth']['value']) == 0
        assert fixed['slope']['optimal'] is fixed['azimuth']['optimal'] is False
        for name, unit in [('Gb(i)', 'W/m2'), ('Gd(i)', 'W/m2'), ('Gr(i)', 'W/m2'), ('T2m', 'degree Celsius'), ('WS10m', 'm/s'), ('H_sun', 'degree')]:
            assert doc['meta']['outputs']['hourly']['variables'][name]['units'] == unit
        weather = []
        start = datetime(2021, 1, 1, tzinfo=timezone.utc)
        for row, previous in zip(rows, oldrows, strict=True):
            stamp = (start+timedelta(minutes=30)).strftime('%Y%m%d:%H%M')
            assert row['time'] == previous['time'] == stamp and 'P' not in row
            values = [number(row[k]) for k in ['Gb(i)', 'Gd(i)', 'Gr(i)', 'T2m', 'WS10m', 'H_sun', 'Int']]
            assert all(number(row[k]) == number(previous[k]) for k in ['T2m', 'WS10m', 'H_sun', 'Int'])
            assert min(values[:3]) >= 0 and -90 <= values[5] <= 90 and values[6] in [0, 1]
            weather.append((start, stamp, values, certificates[offset]))
            start += timedelta(hours=1)
            offset += 1
            counts['source_numeric_fields_rejoined'] += 7
            counts['source_time_weather_equalities'] += 5
        sources.append({'site_id': site['id'], 'POA_sha256': record.sha(path), 'horizontal_sha256': record.sha(ancestor), 'hours': len(weather)})
        counts['source_hours'] += len(weather)
        for endpoint in protocol['optical_endpoints']:
            for kind in protocol['profiles']:
                forcing, fingerprint = [], hashlib.sha256()
                for date, stamp, values, certificate in weather:
                    cells, h = schedule(values, certificate, endpoint, kind, rational)
                    fingerprint.update(record.encoded([stamp, cells]))
                    forcing.append((date, decimal(values[3]), decimal(h), [(decimal(e), decimal(d)) for e, d in cells]))
                    counts['exact_mean_profiles'] += 1
                for heat_capacity in protocol['heat_capacity_J_m2K']:
                    capacity = D(heat_capacity)
                    for arm in ['baseline', 'cooling']:
                        states = [-D(60), decimal(weather[0][2][3]), D(120)]
                        months, current, ledger = [], None, None
                        for date, air, h, cells in forcing:
                            key = (date.year, date.month)
                            if key != current:
                                if ledger is not None:
                                    months.append({'year': current[0], 'month': current[1], **ledger.result()})
                                current, ledger = key, Ledger(states, capacity, p['aperture_m2'])
                            for E, seconds in cells:
                                active = arm == 'cooling' and E > 0
                                coefficient = h+(p['cooling'] if active else 0)
                                states, energy = step(states, E, seconds, air, coefficient, capacity, p, p['fan'] if active else D(0))
                                ledger.add(states, energy)
                                counts['analytic_holds'] += 1
                            ledger.hours += 1
                            counts['paired_arm_hours'] += 1
                        months.append({'year': current[0], 'month': current[1], **ledger.result()})
                        years = [{'year': y, **combine([m for m in months if m['year'] == y], capacity, p['aperture_m2'])} for y in [2021, 2022, 2023]]
                        histories.append({'site_id': site['id'], 'optical_endpoint': endpoint, 'profile': kind,
                            'heat_capacity_J_m2K': heat_capacity, 'arm': arm, 'forcing_sha256': fingerprint.hexdigest(),
                            'months': months, 'years': years, 'total': combine(months, capacity, p['aperture_m2'])})
                        counts['continuous_histories'] += 1
                        assert time.monotonic()-began < protocol['phase_wall_seconds'], 'independent phase cap'
                print({'independent_site': site['id'], 'endpoint': endpoint, 'profile': kind}, flush=True)
    assert offset == 78840 and len(histories) == 108
    independent_process()
    return {'sources': sources, 'histories': pack(histories), 'counts': dict(counts), 'model_cards_exact': parent['model_cards_exact']}


def verify(report, reconstructed, protocol, pin):
    assert report['status'] == 'PASS' and report['version'] == record.VERSION and report['freeze_sha256'] == pin
    assert report['source_binding_sha256'] == record.sha(record.HERE/'source-binding.json')
    assert report['limits'] == protocol['limits'] and report['physical_validation'] is False and report['new_measurements'] == 0 and report['operating_authority'] == 'none'
    assert report['units'] == {'energy': 'J', 'temperature': 'degree Celsius', 'heat_capacity': 'J/m2/K', 'effective_irradiance': 'W/m2'}
    assert report['initial_roles'] == ['cold_endpoint', 'nominal_ambient', 'hot_endpoint']
    assert report['sources'] == reconstructed['sources'] and report['model_cards_exact'] == reconstructed['model_cards_exact']
    for name in ['source_hours', 'continuous_histories', 'paired_arm_hours', 'analytic_holds']:
        assert report['counts'][name] == reconstructed['counts'][name]
    assert len(report['histories']) == len(reconstructed['histories']) == 108
    energy_tolerance = D(str(protocol['independent_energy_absolute_tolerance_J']))
    temperature_tolerance = D(str(protocol['independent_temperature_absolute_tolerance_K']))
    max_energy, max_temperature, checks, groups = D(0), D(0), 0, 0
    for given, rebuilt in zip(report['histories'], reconstructed['histories'], strict=True):
        for key in ['site_id', 'optical_endpoint', 'profile', 'heat_capacity_J_m2K', 'arm', 'forcing_sha256']:
            assert given[key] == rebuilt[key], key
        assert len(given['months']) == len(rebuilt['months']) == 36 and len(given['years']) == len(rebuilt['years']) == 3
        for a, b in zip(given['months']+given['years']+[given['total']], rebuilt['months']+rebuilt['years']+[rebuilt['total']], strict=True):
            assert set(a) == set(b)
            for key in ['year', 'month', 'hours', 'segments']:
                if key in a:
                    assert type(a[key]) is int and a[key] == b[key]
            for key in VECTOR_ENERGIES+VECTOR_TEMPERATURES+['absorbed_J', 'auxiliary_J']:
                actual = a[key] if isinstance(a[key], list) else [a[key]]
                expected = b[key] if isinstance(b[key], list) else [b[key]]
                assert len(actual) == len(expected)
                for x, y in zip(actual, expected, strict=True):
                    value, reference = decimal(x), D(y)
                    assert value.is_finite() and reference.is_finite()
                    error = abs(value-reference)
                    if key in VECTOR_TEMPERATURES:
                        assert error <= temperature_tolerance, (key, error)
                        max_temperature = max(max_temperature, error)
                    else:
                        assert error <= energy_tolerance, (key, error)
                        max_energy = max(max_energy, error)
                    checks += 1
            assert decimal(a['max_segment_balance_abs_J']) <= D('0.001')+D('1e-10')*abs(decimal(a['absorbed_J']))
            for i in range(3):
                balance = decimal(a['absorbed_J'])-decimal(a['dc_J'][i])-decimal(a['external_heat_J'][i])-decimal(a['storage_J'][i])
                assert abs(balance) <= D('0.001')+D('1e-10')*max(D(1), abs(decimal(a['absorbed_J'])), abs(decimal(a['storage_J'][i])))
            assert a['initial_temperature_C'][0] <= a['initial_temperature_C'][1] <= a['initial_temperature_C'][2]
            assert a['final_temperature_C'][0] <= a['final_temperature_C'][1] <= a['final_temperature_C'][2]
            assert a['net_AC_J'][0]+1e-5 >= a['net_AC_J'][1] >= a['net_AC_J'][2]-1e-5
            groups += 1
    return {'groups_compared': groups, 'numeric_values_compared': checks,
        'max_absolute_energy_difference_J': str(max_energy.quantize(D('1e-15'))),
        'max_absolute_temperature_difference_K': str(max_temperature.quantize(D('1e-18')))}
