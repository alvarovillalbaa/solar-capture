"""Exact public-resource tables;no photovoltaic simulation or validation score."""
import argparse
import csv
from fractions import Fraction as Q
import hashlib
import io
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent; OWNER = Path(__file__).resolve().parents[4]; STAGE = OWNER/'successors/pvgis-weather-intake-v1.0.2'
sys.path.insert(0, str(STAGE)); import common
FREEZE = '0bc02705bde5e66421cb4123bda99919951917c2fb220fb09ef02968c3e36113'
ACQUISITION = '6bedf5181fd0af121f5f12d21211a3e542df17febd0d8a64c977aa69c3d1440a'
STUDY = '063f932b82c5e9679995a1ccadefbc58845de47df43cda04ee511180ba10df34'
AUDIT = '347d37dee5948a037f311b6453059425700c371cb61ada7818b60726c9f63f0e'


def csv_bytes(rows):
    stream = io.StringIO(newline=''); writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader(); writer.writerows(rows)
    return stream.getvalue().encode()


def shown(q, upper=False):
    q = Q(q)*1000; n = -((-q.numerator)//q.denominator) if upper else q.numerator//q.denominator
    return str(n//1000)+'.'+str(n % 1000).zfill(3)


def analyze():
    common.checked(FREEZE)
    for name, pin in [('acquisition.json', ACQUISITION), ('study.json', STUDY), ('audit.json', AUDIT)]:
        assert common.sha(STAGE/'results'/name) == pin
    report = common.load(STAGE/'results/study.json'); audit = common.load(STAGE/'results/audit.json'); source = common.load(STAGE/'results/acquisition.json')
    assert report['status'] == audit['status'] == source['status'] == 'PASS'
    annual = []; monthly = []; sources = []; display = []
    for row, raw in zip(report['rows'], source['rows'], strict=True):
        assert row['site_id'] == raw['site_id'] and common.sha(OWNER/raw['body']['path']) == raw['body']['sha256'] == row['raw_source_sha256']
        for year in row['years']:
            annual.append({'site_id': row['site_id'], **year})
            resource = Q(year['global_horizontal_Wh_m2_exact'])/1000
            display.append({'site_id': row['site_id'], 'year': year['year'], 'hours': year['hours'],
                            'global_horizontal_kWh_m2_outward3': '['+shown(resource)+', '+shown(resource, True)+']'})
        monthly.extend({'site_id': row['site_id'], **m} for m in row['months'])
        sources.append({'site_id': row['site_id'], 'hours': row['all_hours']['hours'], 'source_bytes': raw['body']['bytes'],
                        'raw_source_sha256': raw['body']['sha256'], 'raw_source_path': raw['body']['path'],
                        'normalized_window_sha256': row['all_hours']['normalized_window_sha256'],
                        'radiation_db': row['metadata']['radiation_db'], 'meteo_db': row['metadata']['meteo_db'],
                        'UTC_basis': row['metadata']['time_units_basis'], 'source_time_variable_present': row['metadata']['time_units_basis'] == 'response_metadata_UTC',
                        'reconstructed_radiation_hours': row['all_hours']['reconstructed_radiation_hours'],
                        'positive_beam_nonpositive_sun_height_hours': row['all_hours']['positive_beam_nonpositive_reported_sun_height_hours'],
                        'legacy_simulation_admission': row['legacy_simulation_admission'], 'source_recovery_or_inheritance': raw['provenance']})
        for year in row['years']:
            parts = [m for m in row['months'] if m['year'] == year['year']]
            assert len(parts) == 12 and sum(m['hours'] for m in parts) == year['hours'] == 8760
            for field in ('beam_horizontal_Wh_m2_exact', 'diffuse_horizontal_Wh_m2_exact', 'reflected_horizontal_Wh_m2_exact', 'global_horizontal_Wh_m2_exact'):
                assert sum(Q(m[field]) for m in parts) == Q(year[field])
    tables = {'pvgis-intake-years.csv': annual, 'pvgis-intake-months.csv': monthly, 'pvgis-intake-sources.csv': sources}
    payloads = {name: csv_bytes(rows) for name, rows in tables.items()}
    result = {'version': common.VERSION, 'status': 'PASS', 'pins': {'freeze.json': FREEZE, 'results/acquisition.json': ACQUISITION,
              'results/study.json': STUDY, 'results/audit.json': AUDIT}, 'analyzer_sha256': common.sha(Path(__file__)),
              'counts': report['counts'], 'independent_counts': audit['counts'], 'display': display,
              'unique_successful_source_bytes': sum(r['source_bytes'] for r in sources), 'data_GET_attempts': 4,
              'successful_GETs': 3, 'retained_failed_GETs': 1, 'automatic_retries': 0, 'prior_source_bodies_reused_without_copy_or_refetch': 2,
              'new_primary_measurements': 0, 'empirical_PV_validation': False, 'new_untouched_empirical_holdout': False,
              'PV_model_executed_on_new_resource': False, 'annual_PV_yield_established': False,
              'legacy_simulation_admission': 'REFUSED_missing_solar_azimuth_and_interval_geometry_contract',
              'CSV': {name: {'rows': len(tables[name]), 'sha256': hashlib.sha256(raw).hexdigest()} for name, raw in payloads.items()},
              'rights_basis': 'PVGIS publisher usage conditions and retained acknowledgment;no inferred SPDX or public-domain status',
              'operating_authority': 'none'}
    return result, tables, payloads


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--check', action='store_true'); args = p.parse_args(); result, tables, payloads = analyze()
    if args.check:
        assert (OUT/'pvgis-intake-analysis.json').read_bytes() == common.encoded(result)
        for name, raw in payloads.items():
            assert (OUT/name).read_bytes() == raw, name
    else:
        common.write(OUT/'pvgis-intake-analysis.json', result)
        for name, raw in payloads.items():
            with (OUT/name).open('xb') as stream:
                stream.write(raw)
    print({'status': 'PASS', 'site_years': len(tables['pvgis-intake-years.csv']), 'source_bytes': result['unique_successful_source_bytes'], 'display': result['display']})
