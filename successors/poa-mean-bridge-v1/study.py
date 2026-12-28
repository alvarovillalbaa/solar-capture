"""Stream exact reconstructed model envelopes;no duplicate hourly traces."""
import argparse
from collections import Counter
from fractions import Fraction as Q
import hashlib
import time
import record
import source
import model

ARMS = ('baseline', 'cooling')


class Aggregate:
    def __init__(self):
        self.hours = self.failed = self.clip_roots = 0; self.irradiation = Q(0); self.digest = hashlib.sha256()
        self.energy = {arm: {key: [0, 0] for key in ('dc_W', 'gross_AC_W', 'auxiliary_W', 'net_AC_W')} for arm in ARMS}
        self.temp = {arm: None for arm in ARMS}; self.peak = {arm: None for arm in ARMS}
        self.gain = [0, 0]; self.controls = [[0, 0], [0, 0]]

    def push(self, stamp, values, certificate):
        self.hours += 1; self.irradiation += sum(values[:3]); self.digest.update(record.encoded([stamp, certificate]))
        if 'failure' in certificate:
            self.failed += 1; return
        self.clip_roots += certificate['cooled_clipping_root_grid'] is not None
        for arm in ARMS:
            for key, pair in self.energy[arm].items():
                for k in (0, 1):
                    pair[k] += certificate[arm][key][k]
            pair = certificate[arm]['temperature_C']; old = self.temp[arm]
            self.temp[arm] = list(pair) if old is None else [min(old[0], pair[0]), max(old[1], pair[1])]
            pair = certificate[arm]['gross_AC_W']; old = self.peak[arm]
            self.peak[arm] = list(pair) if old is None else [max(old[0], pair[0]), max(old[1], pair[1])]
        for k in (0, 1):
            self.gain[k] += certificate['paired_net_gain_W'][k]
            for j in (0, 1):
                self.controls[j][k] += certificate['paired_endpoint_gain_W'][j][k]

    def result(self):
        return {'status': 'ENCLOSED_RECONSTRUCTION' if not self.failed else 'INCOMPLETE_MODEL_DOMAIN', 'hours': self.hours, 'failed_hours': self.failed,
                'incident_POA_Wh_m2_exact': str(self.irradiation), 'certificate_sha256': self.digest.hexdigest(), 'interior_clipping_peak_hours': self.clip_roots,
                'energy_microWh': self.energy if not self.failed else None, 'temperature_microC': self.temp if not self.failed else None,
                'peak_gross_AC_microW': self.peak if not self.failed else None, 'paired_gain_microWh': self.gain if not self.failed else None,
                'paired_endpoint_gain_microWh': self.controls if not self.failed else None}


def run(pin, acquisition_sha):
    protocol = record.checked(pin); began = time.monotonic(); ap = record.HERE/'results/acquisition.json'
    if record.sha(ap) != acquisition_sha:
        raise ValueError('external POAacquisition pin')
    acquisition = record.load(ap); requests = record.load(record.HERE/'requests.json')
    parent = record.load(record.OWNER/'successors/pvgis-weather-intake-v1.0.2/results/acquisition.json')
    if acquisition['status'] != 'PASS' or len(acquisition['rows']) != 3 or len(parent['rows']) != 3:
        raise ValueError('complete POAacquisition')
    p = model.cards(record.load(record.OWNER/'configs/designs.json', decimal=True)); sites = []; counts = Counter({'failed_hour_pairs': 0}); errors = []
    for new, old, site in zip(acquisition['rows'], parent['rows'], requests['sites'], strict=True):
        if new['site_id'] != old['site_id'] or new['site_id'] != site['id']:
            raise ValueError('source site order')
        path, prior = record.HERE/new['body']['path'], record.OWNER/old['body']['path']
        if record.sha(path) != new['body']['sha256'] or record.sha(prior) != old['body']['sha256']:
            raise ValueError('POA/parent raw source pin')
        years = {}; months = {}; total = Aggregate(); metadata = None
        for start, stamp, values, metadata in source.windows(path.read_bytes(), prior.read_bytes(), site):
            try:
                certificate = model.envelope(*values[:5], p)
                counts['enclosed_hour_pairs'] += 1; counts['endpoint_equilibria'] += 4
                counts['interior_clipping_peak_hours'] += certificate['cooled_clipping_root_grid'] is not None
            except ValueError as exc:
                certificate = {'failure': str(exc)}; errors.append({'site_id': site['id'], 'time': stamp, 'reason': str(exc)}); counts['failed_hour_pairs'] += 1
            for group in (total, years.setdefault(start.year, Aggregate()), months.setdefault((start.year, start.month), Aggregate())):
                group.push(stamp, values, certificate)
            counts['source_hours'] += 1
            if time.monotonic()-began > protocol['phase_wall_seconds']:
                raise ValueError('300s reconstructed-model phase cap')
        sites.append({'site_id': site['id'], 'raw_POA_sha256': record.sha(path), 'parent_horizontal_sha256': record.sha(prior), 'metadata': metadata,
                      'total': total.result(), 'years': [{'year': y, **a.result()} for y, a in sorted(years.items())],
                      'months': [{'year': y, 'month': m, **a.result()} for (y, m), a in sorted(months.items())]})
        print({'completed_site': site['id'], 'hours': total.hours, 'failed_hours': total.failed}, flush=True)
    return {'version': record.VERSION, 'status': 'PASS' if not errors and counts['source_hours'] == 78840 else 'INCOMPLETE', 'freeze_sha256': pin,
            'acquisition_sha256': acquisition_sha, 'source_binding_sha256': record.sha(record.HERE/'source-binding.json'), 'sites': sites, 'counts': dict(counts), 'errors': errors,
            'model_cards_exact': {k: str(v) for k, v in p.items()}, 'output_fixed_scale': 1000000, 'scope': 'hourly_mean_POA_reconstruction_over_relaxed_shared_beam_optics',
            'legacy_raw_geometry_API_changed': False, 'DNI_or_solar_azimuth_synthesized': False, 'second_POA_transposition_applied': False,
            'new_primary_measurements': 0, 'empirical_PV_validation': False, 'new_untouched_empirical_holdout': False,
            'actual_subhourly_electricity_enclosed': False, 'physical_cooling_parameters_identified': False, 'operating_authority': 'none'}


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('mode', choices=('capture', 'replay')); p.add_argument('--freeze-sha256', required=True)
    p.add_argument('--acquisition-sha256', required=True); p.add_argument('--study-sha256'); a = p.parse_args(); path = record.HERE/'results/study.json'
    if a.mode == 'capture' and path.exists():
        raise ValueError('preserve first model capture')
    if a.mode == 'replay' and record.sha(path) != a.study_sha256:
        raise ValueError('external model-study pin')
    result = run(a.freeze_sha256, a.acquisition_sha256); record.checked(a.freeze_sha256)
    if a.mode == 'capture':
        record.write(path, result)
    elif record.encoded(result) != path.read_bytes():
        raise ValueError('byte-exact reconstructed-model replay')
    print({'mode': a.mode, 'status': result['status'], 'counts': result['counts'], 'sha256': record.sha(path)})
    if result['status'] != 'PASS':
        raise SystemExit(1)
