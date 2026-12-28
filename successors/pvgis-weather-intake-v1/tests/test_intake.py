"""T2 invented arithmetic/calendar controls;no source-body network pretest."""
from collections import Counter
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import records
import intake
import audit
import acquire

SITE = {'id': 'fixture', 'latitude_exact': '40.417', 'longitude_exact': '-3.704'}


def fixture(year=2021):
    start = datetime(year, 1, 1, 0, 30); end = datetime(year+1, 1, 1, 0, 30); rows = []
    while start < end:
        rows.append({'time': start.strftime('%Y%m%d:%H%M'), 'Gb(i)': 1.25, 'Gd(i)': 2.75, 'Gr(i)': 0,
                     'T2m': 20.25, 'WS10m': 2.5, 'H_sun': 45, 'Int': 0}); start += timedelta(hours=1)
    variables = {'time': {'units': 'UTC'}, **{key: {'units': unit} for key, unit in zip(intake.FIELDS, ('W/m2', 'W/m2', 'W/m2', 'degree Celsius', 'm/s', 'degree'))}}
    return {'inputs': {'location': {'latitude': 40.417, 'longitude': -3.704, 'elevation': 100},
                       'meteo_data': {'radiation_db': 'PVGIS-ERA5', 'meteo_db': 'ERA5', 'year_min': year, 'year_max': year, 'use_horizon': False},
                       'mounting_system': {'fixed': {'slope': {'value': 0, 'optimal': False}, 'azimuth': {'value': 0, 'optimal': False}}}},
            'outputs': {'hourly': rows}, 'meta': {'outputs': {'hourly': {'variables': variables}}}}


class IntakeControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = records.encoded(fixture()); cls.doc = records.loads(cls.raw, decimal=True)

    def bad_row(self, change):
        doc = deepcopy(self.doc); change(doc['outputs']['hourly'])
        with self.assertRaises((ValueError, KeyError)):
            list(intake.windows(doc, SITE, 2021, 2021))

    def bad_metadata(self, change):
        doc = deepcopy(self.doc); change(doc)
        with self.assertRaises((ValueError, KeyError)):
            intake.metadata(doc, SITE, 2021, 2021)

    def test_integer_number(self):
        self.assertEqual(intake.number(2), 2)

    def test_duplicate_json(self):
        with self.assertRaises(ValueError):
            records.loads('{"x":1,"x":2}')

    def test_nonfinite_json(self):
        with self.assertRaises(ValueError):
            records.loads('{"x":NaN}')

    def test_quoted_number(self):
        with self.assertRaises(ValueError):
            intake.number('1')

    def test_boolean_number(self):
        with self.assertRaises(ValueError):
            intake.number(True)

    def test_exact_decimal(self):
        self.assertEqual(str(intake.number(Decimal('0.1'))), '1/10')

    def test_unit_refusal(self):
        self.bad_metadata(lambda d: d['meta']['outputs']['hourly']['variables']['T2m'].__setitem__('units', 'K'))

    def test_location_refusal(self):
        self.bad_metadata(lambda d: d['inputs']['location'].__setitem__('latitude', 0))

    def test_database_refusal(self):
        self.bad_metadata(lambda d: d['inputs']['meteo_data'].__setitem__('radiation_db', 'PVGIS-SARAH3'))

    def test_horizon_refusal(self):
        self.bad_metadata(lambda d: d['inputs']['meteo_data'].__setitem__('use_horizon', True))

    def test_tilt_refusal(self):
        self.bad_metadata(lambda d: d['inputs']['mounting_system']['fixed']['slope'].__setitem__('value', 30))

    def test_timezone_refusal(self):
        self.bad_metadata(lambda d: d['meta']['outputs']['hourly']['variables']['time'].__setitem__('units', 'local'))

    def test_missing_hour(self):
        self.bad_row(lambda rows: rows.pop())

    def test_duplicate_hour(self):
        self.bad_row(lambda rows: rows[1].__setitem__('time', rows[0]['time']))

    def test_order_refusal(self):
        self.bad_row(lambda rows: rows.reverse())

    def test_wrong_minute(self):
        self.bad_row(lambda rows: rows[0].__setitem__('time', '20210101:0000'))

    def test_negative_radiation(self):
        self.bad_row(lambda rows: rows[0].__setitem__('Gb(i)', -1))

    def test_negative_wind(self):
        self.bad_row(lambda rows: rows[0].__setitem__('WS10m', -1))

    def test_reflected_horizontal_refusal(self):
        self.bad_row(lambda rows: rows[0].__setitem__('Gr(i)', 1))

    def test_sun_height_domain(self):
        self.bad_row(lambda rows: rows[0].__setitem__('H_sun', 91))

    def test_reconstruction_flag(self):
        self.bad_row(lambda rows: rows[0].__setitem__('Int', 2))

    def test_unrequested_PV_output(self):
        self.bad_row(lambda rows: rows[0].__setitem__('P', 100))

    def test_explicit_window_endpoints(self):
        row = next(intake.windows(self.doc, SITE, 2021, 2021))
        self.assertEqual(row[0].isoformat(), '2021-01-01T00:00:00+00:00')
        self.assertEqual(row[1]-row[0], timedelta(hours=1))

    def test_exact_resource_integral(self):
        result = intake.summarize(self.doc, SITE, 2021, 2021)
        self.assertEqual(result['all_hours']['global_horizontal_Wh_m2_exact'], '35040')
        self.assertEqual(result['all_hours']['temperature_mean_C_exact'], '81/4')
        self.assertEqual(len(result['months']), 12)

    def test_no_electrical_output_claim(self):
        result = intake.summarize(self.doc, SITE, 2021, 2021)
        self.assertFalse(result['PV_model_executed_on_new_resource']); self.assertFalse(result['empirical_PV_validation'])

    def test_independent_decimal_lexeme(self):
        self.assertEqual(audit.text(audit.rational(audit.Lexeme('1.25e-1'))), '1/8')
        with self.assertRaises(ValueError):
            audit.rational('1.25')

    def test_independent_complete_year(self):
        result = intake.summarize(self.doc, SITE, 2021, 2021); result['raw_source_sha256'] = __import__('hashlib').sha256(self.raw).hexdigest()
        self.assertEqual(result, audit.summarize(self.raw, SITE, 2021, 2021, Counter()))

    def test_leap_calendar(self):
        doc = records.loads(records.encoded(fixture(2020)), decimal=True)
        self.assertEqual(sum(1 for _ in intake.windows(doc, SITE, 2020, 2020)), 8784)

    def test_legacy_admission_refused(self):
        with self.assertRaises(ValueError):
            intake.legacy_scenario(self.doc)

    def test_exact_query_builder(self):
        spec = records.load(records.HERE/'requests.json'); url = acquire.url_for(spec['sites'][0], spec)
        self.assertIn('raddatabase=PVGIS-ERA5', url); self.assertIn('startyear=2021', url); self.assertIn('/v5_3/seriescalc?', url)

    def test_redirect_refusal(self):
        with self.assertRaises(ValueError):
            acquire.NoRedirect().redirect_request(None, None, 302, None, None, 'https://example.com')

    def test_exclusive_write(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'x.json'; records.write(p, {'value': 1})
            with self.assertRaises(FileExistsError):
                records.write(p, {'value': 2})


if __name__ == '__main__':
    unittest.main()
