"""Independent decimal-lexeme integer accounting and explicit UTC calendar audit."""
import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
import hashlib
import json
from math import gcd
import sys
import time
from urllib.parse import parse_qs, urlsplit
import records


class Lexeme(str):
    pass


def need(value, reason):
    if not value:
        raise ValueError(reason)


def parse(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            need(key not in result, 'independent duplicate JSON key'); result[key] = value
        return result
    return json.loads(raw, parse_int=Lexeme, parse_float=Lexeme, object_pairs_hook=pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError('independent nonfinite JSON')))


def rational(value):
    need(type(value) is Lexeme, 'independent numeric token type')
    text = value.lower(); sign = -1 if text.startswith('-') else 1; text = text.lstrip('-+')
    mantissa, exponent = (text.split('e')+["0"])[:2] if 'e' in text else (text, '0')
    whole, fractional = mantissa.split('.') if '.' in mantissa else (mantissa, '')
    n = sign*int(whole+fractional); power = len(fractional)-int(exponent)
    return (n, 10**power) if power >= 0 else (n*10**(-power), 1)


def reduced(n, d):
    common = gcd(n, d); return n//common, d//common


def text(pair):
    n, d = reduced(*pair); return str(n) if d == 1 else str(n)+'/'+str(d)


def add(a, b):
    n, d = a; k, m = b; common = max(d, m)
    # Source decimal denominators are powers of ten;no Fraction arithmetic.
    need(common % d == common % m == 0, 'decimal denominator alignment')
    return n*(common//d)+k*(common//m), common


def less(a, b):
    return a[0]*b[1] < b[0]*a[1]


def metadata(doc, site, first, last):
    source = doc['inputs']; loc = source['location']; meteo = source['meteo_data']; fixed = source['mounting_system']['fixed']
    def exact(value):
        return text(rational(value))
    def coordinate(value, declared):
        n, d = rational(value); stated = rational(Lexeme(declared)); return n*stated[1] == stated[0]*d
    need(coordinate(loc['latitude'], site['latitude_exact']) and coordinate(loc['longitude'], site['longitude_exact']), 'independent location echo')
    need(meteo['radiation_db'] == 'PVGIS-ERA5' and meteo['use_horizon'] is False, 'independent radiation/horizon echo')
    ymin, ymax = rational(meteo['year_min']), rational(meteo['year_max'])
    need(ymin[0] <= first*ymin[1] and last*ymax[1] <= ymax[0], 'independent metadata years')
    for key in ('slope', 'azimuth'):
        need(rational(fixed[key]['value'])[0] == 0 and fixed[key]['optimal'] is False, 'independent horizontal echo')
    vars = doc['meta']['outputs']['hourly']['variables']; units = {}
    for key in ('Gb(i)', 'Gd(i)', 'Gr(i)', 'T2m', 'WS10m', 'H_sun'):
        allowed = ('W/m2', 'W/m^2', 'W/m²', 'W m-2') if key.endswith('(i)') else ('degree Celsius', 'deg. C', 'C', '°C') if key == 'T2m' else ('m/s', 'm s-1') if key == 'WS10m' else ('degree', 'degrees', 'deg.', '°')
        units[key] = vars[key]['units']; need(units[key] in allowed, 'independent source unit')
    need(vars['time']['units'] == 'UTC', 'independent UTC declaration')
    return {'latitude_exact': exact(loc['latitude']), 'longitude_exact': exact(loc['longitude']), 'elevation_m_exact': exact(loc['elevation']),
            'radiation_db': meteo['radiation_db'], 'meteo_db': meteo['meteo_db'], 'metadata_year_min': int(meteo['year_min']),
            'metadata_year_max': int(meteo['year_max']), 'use_horizon': False, 'fixed_slope_exact': '0', 'fixed_azimuth_exact': '0',
            'variable_units': units, 'time_units': 'UTC'}


class Binned:
    def __init__(self):
        self.n = self.flags = self.sun_warning = 0; self.sums = [(0, 1)]*5
        self.Tmin = self.Tmax = self.Wmax = None; self.start = self.end = None; self.digest = hashlib.sha256()

    def accept(self, start, stop, values, flag, normalized):
        self.n += 1; self.flags += flag; self.sun_warning += values[0][0] > 0 and values[5][0] <= 0
        self.sums = [add(a, b) for a, b in zip(self.sums, values[:5])]
        t, w = values[3:5]
        if self.Tmin is None or less(t, self.Tmin):
            self.Tmin = t
        if self.Tmax is None or less(self.Tmax, t):
            self.Tmax = t
        if self.Wmax is None or less(self.Wmax, w):
            self.Wmax = w
        self.start = start.isoformat() if self.start is None else self.start; self.end = stop.isoformat()
        self.digest.update(records.encoded(normalized))

    def result(self):
        global_sum = add(add(self.sums[0], self.sums[1]), self.sums[2]); t, w = self.sums[3:5]
        return {'hours': self.n, 'interval_seconds': 3600, 'start_utc': self.start, 'end_utc': self.end,
                'beam_horizontal_Wh_m2_exact': text(self.sums[0]), 'diffuse_horizontal_Wh_m2_exact': text(self.sums[1]),
                'reflected_horizontal_Wh_m2_exact': text(self.sums[2]), 'global_horizontal_Wh_m2_exact': text(global_sum),
                'temperature_mean_C_exact': text((t[0], t[1]*self.n)), 'temperature_min_C_exact': text(self.Tmin), 'temperature_max_C_exact': text(self.Tmax),
                'wind10m_mean_m_s_exact': text((w[0], w[1]*self.n)), 'wind10m_max_m_s_exact': text(self.Wmax),
                'reconstructed_radiation_hours': self.flags, 'positive_beam_nonpositive_reported_sun_height_hours': self.sun_warning,
                'normalized_window_sha256': self.digest.hexdigest()}


def summarize(raw, site, first, last, counts):
    doc = parse(raw); echo = metadata(doc, site, first, last); hours = doc['outputs']['hourly']
    start = datetime(first, 1, 1, tzinfo=timezone.utc); end = datetime(last+1, 1, 1, tzinfo=timezone.utc)
    expected = int((end-start).total_seconds())//3600
    need(type(hours) is list and len(hours) == expected, 'independent complete calendar')
    fields = set(hours[0]); required = {'time', 'Gb(i)', 'Gd(i)', 'Gr(i)', 'T2m', 'WS10m', 'H_sun', 'Int'}
    need(required <= fields and 'P' not in fields, 'independent source fields')
    years = {}; months = {}; total = Binned()
    for source in hours:
        need(set(source) == fields, 'independent stable field set'); stamp = source['time']
        need(type(stamp) is str and len(stamp) == 13 and stamp[8] == ':' and (stamp[:8]+stamp[9:]).isdigit(), 'independent source timestamp syntax')
        centre = datetime(int(stamp[:4]), int(stamp[4:6]), int(stamp[6:8]), int(stamp[9:11]), int(stamp[11:13]), tzinfo=timezone.utc)
        need(centre.minute == 30 and centre == start+timedelta(minutes=30), 'independent UTC grid/order')
        stop = start+timedelta(seconds=3600)
        values = [rational(source[k]) for k in ('Gb(i)', 'Gd(i)', 'Gr(i)', 'T2m', 'WS10m', 'H_sun')]
        need(all(values[k][0] >= 0 for k in (0, 1, 2, 4)), 'independent nonnegative radiation/wind')
        need(values[2][0] == 0 and -90*values[5][1] <= values[5][0] <= 90*values[5][1], 'independent horizontal/sun domain')
        need(type(source['Int']) is Lexeme and source['Int'] in ('0', '1'), 'independent reconstruction flag')
        flag = int(source['Int']); normalized = [start.isoformat(), stop.isoformat(), stamp, *map(text, values), flag]
        for group in (total, years.setdefault(start.year, Binned()), months.setdefault((start.year, start.month), Binned())):
            group.accept(start, stop, values, flag, normalized)
        start = stop; counts['UTC_hour_windows'] += 1; counts['exact_raw_decimal_fields'] += 6
    need(start == end, 'independent calendar endpoint'); counts['raw_sources'] += 1; counts['source_unit_dimensions'] += 6
    counts['summary_groups_and_normalized_digests'] += 1+len(years)+len(months)
    return {'site_id': site['id'], 'status': 'ACCEPTED_RESOURCE', 'metadata': echo, 'raw_row_fields': sorted(fields), 'all_hours': total.result(),
            'years': [{'year': y, **a.result()} for y, a in sorted(years.items())],
            'months': [{'year': y, 'month': m, **a.result()} for (y, m), a in sorted(months.items())],
            'legacy_simulation_admission': 'REFUSED_missing_solar_azimuth_and_interval_geometry_contract',
            'new_primary_measurements': 0, 'empirical_PV_validation': False, 'PV_model_executed_on_new_resource': False,
            'raw_source_sha256': hashlib.sha256(raw).hexdigest()}


def verify(report, requests, protocol, freeze, acquisition_sha, study_sha):
    began = time.monotonic(); counts = Counter()
    metadata = {'version': records.VERSION, 'status': 'PASS', 'freeze_sha256': freeze,
                'source_binding_sha256': records.sha(records.HERE/'source-binding.json'), 'acquisition_sha256': acquisition_sha, 'failures': [],
                'evidence_class': 'derived', 'new_primary_measurements': 0, 'empirical_PV_validation': False, 'new_untouched_empirical_holdout': False,
                'physical_module_or_cooling_calibration': False, 'PV_model_executed_on_new_resource': False,
                'annual_PV_yield_established': False, 'operating_authority': 'none'}
    need(set(report) == set(metadata)|{'rows', 'counts'}, 'complete resource report fields')
    for k, v in metadata.items():
        need(type(report[k]) is type(v) and report[k] == v, 'report metadata: '+k)
    acquisition_path = records.HERE/'results/acquisition.json'; need(records.sha(acquisition_path) == acquisition_sha, 'acquisition pin')
    acquisition = records.load(acquisition_path)
    need(acquisition['status'] == 'PASS' and acquisition['freeze_sha256'] == freeze and acquisition['GET_attempts'] == 3 and acquisition['automatic_retries'] == 0, 'complete acquisition')
    need(len(report['rows']) == len(acquisition['rows']) == len(requests['sites']) == 3, 'complete site schedule')
    first, last = (int(requests['common_query'][k]) for k in ('startyear', 'endyear'))
    for supplied, source, site in zip(report['rows'], acquisition['rows'], requests['sites'], strict=True):
        need(supplied['site_id'] == source['site_id'] == site['id'] and source['status'] == 'ACQUIRED' and source['complete_body'], 'registered source identity')
        url = urlsplit(source['url']); target = urlsplit(requests['endpoint'])
        need((url.scheme, url.netloc, url.path) == (target.scheme, target.netloc, target.path), 'independent source URL origin/version')
        query = dict(requests['common_query'], lat=site['latitude_exact'], lon=site['longitude_exact'])
        need(parse_qs(url.query) == {k: [v] for k, v in query.items()}, 'independent exact query parameters')
        need(source['http_status'] == 200 and source['network_GET_sent'] is True and source['method'] == 'GET', 'independent source HTTP status')
        path = records.HERE/source['body']['path']; need(path.parent == records.HERE/'raw' and not path.is_symlink(), 'confined raw source')
        raw = path.read_bytes(); need(hashlib.sha256(raw).hexdigest() == source['body']['sha256'] and len(raw) == source['body']['bytes'] <= 4194304, 'raw source bytes/hash')
        expected = summarize(raw, site, first, last, counts); need(expected == supplied, 'complete raw-to-resource reconstruction')
        need(time.monotonic()-began < protocol['phase_wall_seconds'], '300s independent phase cap')
    need(report['counts'] == {'scheduled_sites': 3, 'accepted_sites': 3, 'scheduled_site_years': 9, 'accepted_site_years': 9,
                             'accepted_hours': 78840, 'accepted_months': 108, 'site_statuses': {'ACCEPTED_RESOURCE': 3}}, 'all source counts')
    need(not {'intake', 'acquire', 'study'}.intersection(sys.modules), 'primary intake/acquisition imports')
    return {'version': records.VERSION, 'status': 'PASS', 'freeze_sha256': freeze, 'acquisition_sha256': acquisition_sha,
            'study_sha256': study_sha, 'counts': dict(counts), 'primary_intake_or_acquisition_imported': False,
            'source_decimal_lexemes_and_scaled_integer_arithmetic': True, 'shared_publisher_semantics_and_normalization_rule': True,
            'network_calls': 0, 'new_primary_measurements': 0, 'empirical_PV_validation': False,
            'PV_model_executed_on_new_resource': False, 'operating_authority': 'none'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('mode', choices=('capture', 'replay'))
    parser.add_argument('--freeze-sha256', required=True); parser.add_argument('--acquisition-sha256', required=True)
    parser.add_argument('--study-sha256', required=True); parser.add_argument('--audit-sha256'); args = parser.parse_args()
    protocol = records.checked(args.freeze_sha256); path = records.HERE/'results/audit.json'; source = records.HERE/'results/study.json'
    need(records.sha(source) == args.study_sha256, 'external study pin'); need(args.mode != 'capture' or not path.exists(), 'preserve first audit')
    if args.mode == 'replay':
        need(records.sha(path) == args.audit_sha256, 'external audit pin')
    result = verify(records.load(source), records.load(records.HERE/'requests.json'), protocol, args.freeze_sha256, args.acquisition_sha256, args.study_sha256)
    if args.mode == 'capture':
        records.write(path, result)
    else:
        need(records.encoded(result) == path.read_bytes(), 'byte-exact audit replay')
    print({'mode': args.mode, 'status': result['status'], 'counts': result['counts'], 'sha256': records.sha(path)})
