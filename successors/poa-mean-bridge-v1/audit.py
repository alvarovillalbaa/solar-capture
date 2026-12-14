"""Independent source join,integer-pair model and streamed certificate audit."""
import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
import hashlib
import sys
import time
from urllib.parse import parse_qs, urlsplit
import record
import audit_math as exact

R = exact.R


class Aggregate:
    def __init__(self):
        self.hours = self.failed = self.clip = 0; self.irradiation = R(0); self.digest = hashlib.sha256()
        self.energies = {a: {k: [0, 0] for k in ('dc_W', 'gross_AC_W', 'auxiliary_W', 'net_AC_W')} for a in ('baseline', 'cooling')}
        self.temperatures = {a: None for a in ('baseline', 'cooling')}; self.peaks = {a: None for a in ('baseline', 'cooling')}
        self.gain = [0, 0]; self.controls = [[0, 0], [0, 0]]

    def push(self, stamp, values, cert):
        self.hours += 1; self.irradiation += values[0]+values[1]+values[2]; self.digest.update(record.encoded([stamp, cert]))
        if 'failure' in cert:
            self.failed += 1; return
        self.clip += cert['cooled_clipping_root_grid'] is not None
        for arm in ('baseline', 'cooling'):
            for key, pair in self.energies[arm].items():
                pair[0] += cert[arm][key][0]; pair[1] += cert[arm][key][1]
            a, b = cert[arm]['temperature_C']; old = self.temperatures[arm]
            self.temperatures[arm] = [a, b] if old is None else [min(a, old[0]), max(b, old[1])]
            a, b = cert[arm]['gross_AC_W']; old = self.peaks[arm]
            self.peaks[arm] = [a, b] if old is None else [max(a, old[0]), max(b, old[1])]
        for k in (0, 1):
            self.gain[k] += cert['paired_net_gain_W'][k]
            for j in (0, 1):
                self.controls[j][k] += cert['paired_endpoint_gain_W'][j][k]

    def result(self):
        return {'status': 'ENCLOSED_RECONSTRUCTION' if self.failed == 0 else 'INCOMPLETE_MODEL_DOMAIN', 'hours': self.hours, 'failed_hours': self.failed,
                'incident_POA_Wh_m2_exact': str(self.irradiation), 'certificate_sha256': self.digest.hexdigest(), 'interior_clipping_peak_hours': self.clip,
                'energy_microWh': self.energies if self.failed == 0 else None, 'temperature_microC': self.temperatures if self.failed == 0 else None,
                'peak_gross_AC_microW': self.peaks if self.failed == 0 else None, 'paired_gain_microWh': self.gain if self.failed == 0 else None,
                'paired_endpoint_gain_microWh': self.controls if self.failed == 0 else None}


def metadata(doc, site):
    data = doc['inputs']; loc = data['location']; meteo = data['meteo_data']; mount = data['mounting_system']['fixed']; stream = doc['meta']['outputs']['hourly']
    exact.need(R(loc['latitude']) == R(exact.Token(site['latitude_exact'])) and R(loc['longitude']) == R(exact.Token(site['longitude_exact'])), 'independent POAlocation')
    exact.need(meteo['radiation_db'] == 'PVGIS-ERA5' and meteo['use_horizon'] is False and R(meteo['year_min']) <= 2021 <= 2023 <= R(meteo['year_max']), 'independent POAsource domain')
    exact.need(R(mount['slope']['value']) == 30 and R(mount['azimuth']['value']) == 0 and mount['slope']['optimal'] is False and mount['azimuth']['optimal'] is False, 'independent POAsurface geometry')
    exact.need(stream['timestamp'] == 'hourly averages', 'independent hourly-average meaning')
    variables = stream['variables']; exact.need('time' not in variables or variables['time'].get('units') == 'UTC', 'independent UTCmeaning')
    units = dict(zip(('Gb(i)', 'Gd(i)', 'Gr(i)', 'T2m', 'WS10m', 'H_sun'), ('W/m2', 'W/m2', 'W/m2', 'degree Celsius', 'm/s', 'degree')))
    exact.need(all(variables[k]['units'] == v for k, v in units.items()), 'independent POAunits')
    return {'radiation_db': meteo['radiation_db'], 'meteo_db': meteo['meteo_db'], 'tilt_deg': 30, 'PVGISaspect_deg': 0, 'legacy_surface_azimuth_deg': 180,
            'time_basis': 'documented_ERA5_UTC_hourly_mean_centres', 'units': units}


def verify(report, pin, acquisition_sha, study_sha):
    protocol = record.checked(pin); began = time.monotonic(); mathematical = Counter(); observed = Counter({'failed_hour_pairs': 0}); counts = Counter()
    expected = {'version': record.VERSION, 'status': 'PASS', 'freeze_sha256': pin, 'acquisition_sha256': acquisition_sha,
                'source_binding_sha256': record.sha(record.HERE/'source-binding.json'), 'errors': [], 'output_fixed_scale': 1000000,
                'scope': 'hourly_mean_POA_reconstruction_over_relaxed_shared_beam_optics', 'legacy_raw_geometry_API_changed': False,
                'DNI_or_solar_azimuth_synthesized': False, 'second_POA_transposition_applied': False, 'new_primary_measurements': 0,
                'empirical_PV_validation': False, 'new_untouched_empirical_holdout': False, 'actual_subhourly_electricity_enclosed': False,
                'physical_cooling_parameters_identified': False, 'operating_authority': 'none'}
    exact.need(set(report) == set(expected)|{'sites', 'counts', 'model_cards_exact'}, 'complete mean-POAreport fields')
    for key, value in expected.items():
        exact.need(type(report[key]) is type(value) and report[key] == value, 'mean-POAreport metadata: '+key)
    path = record.HERE/'results/acquisition.json'; exact.need(record.sha(path) == acquisition_sha, 'POAacquisition hash')
    acquisition = record.load(path); parent = record.load(record.OWNER/'successors/pvgis-weather-intake-v1.0.2/results/acquisition.json'); requests = record.load(record.HERE/'requests.json')
    exact.need(acquisition['status'] == 'PASS' and acquisition['GET_attempts'] == 3 and acquisition['automatic_retries'] == 0, 'complete POAacquisition')
    exact.need(len(acquisition['rows']) == len(parent['rows']) == len(requests['sites']) == len(report['sites']) == 3, 'complete POAsite schedule')
    p = exact.cards(exact.parse((record.OWNER/'configs/designs.json').read_bytes())); exact.need(report['model_cards_exact'] == {k: str(v) for k, v in p.items()}, 'exact source card coefficients')
    for supplied, new, old, site in zip(report['sites'], acquisition['rows'], parent['rows'], requests['sites'], strict=True):
        exact.need(supplied['site_id'] == new['site_id'] == old['site_id'] == site['id'], 'POAandparent identity')
        u = urlsplit(new['url']); base = urlsplit(requests['endpoint']); query = dict(requests['common_query'], lat=site['latitude_exact'], lon=site['longitude_exact'])
        exact.need((u.scheme, u.netloc, u.path) == (base.scheme, base.netloc, base.path) and parse_qs(u.query) == {k: [v] for k, v in query.items()}, 'registered tilted-POAURL')
        path, prior = record.HERE/new['body']['path'], record.OWNER/old['body']['path']
        exact.need(path.parent == record.HERE/'raw' and not path.is_symlink() and record.sha(path) == new['body']['sha256'] and record.sha(prior) == old['body']['sha256'], 'raw POAandparent hashes')
        doc = exact.parse(path.read_bytes()); old_doc = exact.parse(prior.read_bytes()); echo = metadata(doc, site)
        rows, old_rows = doc['outputs']['hourly'], old_doc['outputs']['hourly']; exact.need(len(rows) == len(old_rows) == 26280, 'complete paired calendar hours')
        total = Aggregate(); years = {}; months = {}; start = datetime(2021, 1, 1, tzinfo=timezone.utc)
        for row, ancestor in zip(rows, old_rows, strict=True):
            stamp = row['time']; exact.need(type(stamp) is str and len(stamp) == 13 and stamp[8] == ':', 'independent timestamp syntax')
            centre = datetime(int(stamp[:4]), int(stamp[4:6]), int(stamp[6:8]), int(stamp[9:11]), int(stamp[11:13]), tzinfo=timezone.utc)
            exact.need(centre == start+timedelta(minutes=30) and stamp == ancestor['time'] and 'P' not in row, 'independent UTCcalendar/PVfield')
            values = [R(row[k]) for k in ('Gb(i)', 'Gd(i)', 'Gr(i)', 'T2m', 'WS10m', 'H_sun', 'Int')]
            exact.need(all(R(row[k]) == R(ancestor[k]) for k in ('T2m', 'WS10m', 'H_sun', 'Int')), 'independent source weather lineage')
            exact.need(min(values[:3]) >= 0 and values[4] >= 0 and -90 <= values[5] <= 90 and (values[6] == 0 or values[6] == 1), 'independent source value domain')
            cert = exact.envelope(*values[:5], p, mathematical)
            for group in (total, years.setdefault(start.year, Aggregate()), months.setdefault((start.year, start.month), Aggregate())):
                group.push(stamp, values, cert)
            observed['source_hours'] += 1; observed['enclosed_hour_pairs'] += 1; observed['endpoint_equilibria'] += 4
            observed['interior_clipping_peak_hours'] += cert['cooled_clipping_root_grid'] is not None
            counts['UTC_hour_windows'] += 1; counts['weather_lineage_equalities'] += 5; counts['source_numeric_fields'] += 7
            counts['full_interval_arm_derivative_certificates'] += 2; counts['shared_optics_gain_certificates'] += 1
            start += timedelta(hours=1)
            exact.need(time.monotonic()-began < protocol['phase_wall_seconds'], '300s independent POAmodel cap')
        value = {'site_id': site['id'], 'raw_POA_sha256': record.sha(path), 'parent_horizontal_sha256': record.sha(prior), 'metadata': echo,
                 'total': total.result(), 'years': [{'year': y, **a.result()} for y, a in sorted(years.items())],
                 'months': [{'year': y, 'month': m, **a.result()} for (y, m), a in sorted(months.items())]}
        exact.need(value == supplied, 'every POAsummary and hourly model-certificate digest')
        counts['source_unit_dimensions'] += 6; counts['summary_groups_and_certificate_digests'] += 40
        print({'audited_site': site['id'], 'hours': total.hours}, flush=True)
    exact.need(report['counts'] == dict(observed), 'complete reconstructed-model counts')
    exact.need(not {'model', 'source', 'study'}.intersection(sys.modules), 'primary POAmodel/source imports')
    return {'version': record.VERSION, 'status': 'PASS', 'freeze_sha256': pin, 'acquisition_sha256': acquisition_sha, 'study_sha256': study_sha,
            'counts': dict(counts), 'exact_math_counts': dict(mathematical), 'primary_model_source_or_study_imported': False,
            'shared_written_equations_and_source_semantics': True, 'integer_pair_2x2_and_clipping_bisection': True,
            'network_calls': 0, 'formal_proof_assistant': False, 'empirical_PV_validation': False, 'actual_subhourly_electricity_enclosed': False, 'operating_authority': 'none'}


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('mode', choices=('capture', 'replay')); p.add_argument('--freeze-sha256', required=True)
    p.add_argument('--acquisition-sha256', required=True); p.add_argument('--study-sha256', required=True); p.add_argument('--audit-sha256'); a = p.parse_args()
    path = record.HERE/'results/audit.json'; original = record.HERE/'results/study.json'; exact.need(record.sha(original) == a.study_sha256, 'external POAstudy pin')
    exact.need(a.mode != 'capture' or not path.exists(), 'preserve first POAaudit')
    if a.mode == 'replay':
        exact.need(record.sha(path) == a.audit_sha256, 'external POAaudit pin')
    result = verify(record.load(original), a.freeze_sha256, a.acquisition_sha256, a.study_sha256)
    if a.mode == 'capture':
        record.write(path, result)
    else:
        exact.need(record.encoded(result) == path.read_bytes(), 'byte-exact POAaudit replay')
    print({'mode': a.mode, 'status': result['status'], 'counts': result['counts'], 'exact_math_counts': result['exact_math_counts'], 'sha256': record.sha(path)})
