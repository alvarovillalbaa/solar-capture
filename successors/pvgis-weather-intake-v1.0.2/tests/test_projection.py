"""T2 publisher-shape correction controls;no Madrid body pretest."""
from collections import Counter
from copy import deepcopy
from decimal import Decimal
import importlib.util
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common
import bridge
import independent
spec = importlib.util.spec_from_file_location('_pvgis_T2_fixture', common.CORE/'tests/test_intake.py')
fixture_module = importlib.util.module_from_spec(spec); spec.loader.exec_module(fixture_module)


class ProjectionControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        doc = fixture_module.fixture(); hour = doc['meta']['outputs']['hourly']; hour['timestamp'] = 'hourly averages'; hour['variables'].pop('time')
        for row in doc['outputs']['hourly']:
            row['Int'] = 0.0
        cls.raw = common.encoded(doc); cls.doc = common.records.loads(cls.raw, decimal=True)

    def test_missing_time_explicit_view(self):
        view, supplied = bridge.projected(self.doc)
        self.assertFalse(supplied); self.assertEqual(view['meta']['outputs']['hourly']['variables']['time']['units'], 'UTC')

    def test_contrary_timezone(self):
        doc = deepcopy(self.doc); doc['meta']['outputs']['hourly']['variables']['time'] = {'units': 'local'}
        with self.assertRaises(ValueError):
            bridge.projected(doc)

    def test_decimal_flag(self):
        view, _ = bridge.projected(self.doc); self.assertIs(type(view['outputs']['hourly'][0]['Int']), int)

    def test_fractional_flag(self):
        doc = deepcopy(self.doc); doc['outputs']['hourly'][0]['Int'] = Decimal('0.5')
        with self.assertRaises(ValueError):
            bridge.projected(doc)

    def test_boolean_flag(self):
        doc = deepcopy(self.doc); doc['outputs']['hourly'][0]['Int'] = False
        with self.assertRaises(ValueError):
            bridge.projected(doc)

    def test_quoted_flag(self):
        doc = deepcopy(self.doc); doc['outputs']['hourly'][0]['Int'] = '0.0'
        with self.assertRaises(ValueError):
            bridge.projected(doc)

    def test_other_database(self):
        doc = deepcopy(self.doc); doc['inputs']['meteo_data']['radiation_db'] = 'PVGIS-SARAH3'
        with self.assertRaises(ValueError):
            bridge.projected(doc)

    def test_hourly_mean_required(self):
        doc = deepcopy(self.doc); doc['meta']['outputs']['hourly']['timestamp'] = 'instantaneous'
        with self.assertRaises(ValueError):
            bridge.projected(doc)

    def test_original_object_unchanged(self):
        bridge.projected(self.doc)
        self.assertNotIn('time', self.doc['meta']['outputs']['hourly']['variables'])
        self.assertIs(type(self.doc['outputs']['hourly'][0]['Int']), Decimal)

    def test_independent_token_serializer(self):
        self.assertEqual(independent.serialize({'x': independent.old.Lexeme('1.25'), 's': '1.25'}), '{"x":1.25,"s":"1.25"}')

    def test_complete_T2_year_parity(self):
        site = fixture_module.SITE
        self.assertEqual(bridge.summarize(self.raw, site, 2021, 2021), independent.summarize(self.raw, site, 2021, 2021, Counter()))

    def test_original_missing_field_refusal_preserved(self):
        with self.assertRaises(KeyError):
            bridge.intake.metadata(self.doc, fixture_module.SITE, 2021, 2021)


if __name__ == '__main__':
    unittest.main()
