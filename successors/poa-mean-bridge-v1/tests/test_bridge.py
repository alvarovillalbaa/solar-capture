"""Pre-outcome algebra,source-contract and signed paired-envelope controls."""
from collections import Counter
from copy import deepcopy
from decimal import Decimal
from fractions import Fraction as Q
import json
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import audit
import audit_math as independent
import model
import record
import source
import study


class Bridge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.designs = record.load(record.OWNER/'configs/designs.json', decimal=True)
        cls.p = model.cards(cls.designs)
        cls.ip = independent.cards(independent.parse((record.OWNER/'configs/designs.json').read_bytes()))

    def pair(self, values):
        a = model.envelope(*map(Q, values), self.p)
        b = independent.envelope(*(independent.R(independent.Token(str(v))) for v in values), self.ip, Counter())
        self.assertEqual(a, b)
        return a

    def test_pair_source_coefficients(self):
        self.assertEqual(self.p['bus'], Q('9.312'))
        self.assertEqual({k: str(v) for k, v in self.p.items()}, {k: str(v) for k, v in self.ip.items()})

    def test_pair_changed_optics_refused(self):
        cards = deepcopy(self.designs)
        next(d for d in cards if d['design_id'] == 'tilt30-opt0-cool1')['diffuse_factor'] = Decimal('.9')
        with self.assertRaises(ValueError): model.cards(cards)

    def test_pair_rating_refused(self):
        cards = deepcopy(self.designs)
        for d in cards: d['nominal_W'] = Decimal('2001')
        with self.assertRaises(ValueError): model.cards(cards)

    def test_pair_mass_refused(self):
        cards = deepcopy(self.designs)
        next(d for d in cards if d['design_id'] == 'tilt30-opt0-cool1')['mass_kg_m2'] = Decimal('16')
        with self.assertRaises(ValueError): model.cards(cards)

    def test_zero(self):
        c = self.pair((0, 0, 0, 25, 0))
        self.assertEqual(c['cooling']['net_AC_W'], [0, 0])
        self.assertEqual(c['paired_net_gain_W'], [0, 0])

    def test_branch_join(self):
        self.assertEqual(model.beta(Q(125), self.p), Q(25))
        low = model.response(Q(125), Q(25), Q(20), self.p)
        expected = Q(25)*(20-self.p['q']*self.p['absorptance']*125)/(20-self.p['q']*25)
        self.assertEqual(low['dc_W'], expected*10)
        self.pair((100, 25, 0, 25, 0))

    def test_exact_balances(self):
        for E in (Q(1, 3), Q(100), Q(125), Q(800), Q(1500)):
            result = model.response(E, Q(15), Q(32), self.p)
            T, p = result['temperature_C'], result['dc_W']/10
            self.assertEqual(32*(T-15)+p, self.p['absorptance']*E)
            self.assertEqual(p, model.beta(E, self.p)*(1-self.p['q']*(T-25)))

    def test_unstable_refused(self):
        with self.assertRaises(ValueError): model.response(Q(1000), Q(25), Q(1, 100), self.p)

    def test_temperature_refused(self):
        with self.assertRaises(ValueError): model.response(Q(2000), Q(65), Q(1), self.p)

    def test_input_domain_refused(self):
        for E, air in ((-1, 25), (2001, 25), (0, 66), (0, -61)):
            with self.subTest(E=E, air=air), self.assertRaises(ValueError): model.response(Q(E), Q(air), Q(20), self.p)

    def test_outward_negative(self):
        self.assertEqual(model.quantize(Q(-1, 3)), [-333334, -333333])
        self.assertEqual(independent.bound(independent.R(-1, 3)), [-333334, -333333])

    def test_negative_import(self):
        c = self.pair((0, 1, 0, 25, 1))
        self.assertLess(c['cooling']['net_AC_W'][1], 0)
        self.assertLess(c['paired_net_gain_W'][1], 0)

    def test_fan_jump(self):
        c = self.pair((10, 0, 0, 25, 0))
        self.assertEqual(c['cooling']['net_AC_W'][0], -15000000)
        self.assertEqual(c['paired_net_gain_W'][0], -15000000)
        self.assertEqual(c['paired_net_gain_W'][1], 0)

    def test_shared_optical_controls(self):
        c = self.pair((900, 80, 20, 30, 1))
        h = Q(26)
        for lam in (Q(0), Q(1, 4), Q(1, 2), Q(3, 4), Q(1)):
            E = Q(95)+lam*900
            a = model.response(E, Q(30), h, self.p)
            b = model.response(E, Q(30), h+12, self.p, Q(15))
            gain = (b['net_AC_W']-a['net_AC_W'])*1000000
            self.assertLessEqual(c['paired_net_gain_W'][0], gain)
            self.assertLessEqual(gain, c['paired_net_gain_W'][1])

    def test_clipping_interior_maximum(self):
        c = self.pair((2000, 0, 0, 25, 0))
        self.assertEqual(c['paired_endpoint_gain_W'], [[0, 0], [-15000000, -15000000]])
        self.assertGreater(c['paired_net_gain_W'][1], 0)
        root = c['cooled_clipping_root_grid']; self.assertIsNotNone(root)
        self.assertLessEqual(root[1]-root[0], 1)
        E = Q(sum(root), 2*model.ROOT_SCALE)
        b = model.response(E, Q(25), Q(20), self.p)
        a = model.response(E, Q(25), Q(32), self.p, Q(15))
        self.assertLessEqual((a['net_AC_W']-b['net_AC_W'])*1000000, c['paired_net_gain_W'][1])

    def test_both_already_clipped(self):
        c = self.pair((50, 1500, 0, 25, 0))
        self.assertEqual(c['paired_net_gain_W'], [-15000000, -15000000])
        self.assertIsNone(c['cooled_clipping_root_grid'])

    def test_root_algorithms(self):
        for air, wind in ((-10, 0), (25, 0), (40, 3)):
            self.pair((1800, 50, 0, air, wind))

    def test_increasing_dc_and_temperature(self):
        rows = [model.response(Q(E), Q(25), Q(20), self.p) for E in (0, 50, 125, 126, 500, 1000, 1800)]
        for key in ('temperature_C', 'dc_W', 'gross_AC_W'):
            self.assertEqual([r[key] for r in rows], sorted(r[key] for r in rows))

    def test_cooling_difference_identity(self):
        for E in (Q(25), Q(125), Q(700)):
            b = model.beta(E, self.p); q = self.p['q']; alpha = self.p['absorptance']; h, d = Q(20), Q(12)
            expected = q*b*d*(alpha*E-b)/((h-q*b)*(h+d-q*b))
            before = model.response(E, Q(25), h, self.p)['dc_W']/10
            after = model.response(E, Q(25), h+d, self.p)['dc_W']/10
            self.assertEqual(after-before, expected)

    def test_averaging_counterexample(self):
        f = lambda E: model.response(Q(E), Q(25), Q(20), self.p)['dc_W']
        self.assertNotEqual(f(100), (f(0)+f(200))/2)

    def test_availability_refused(self):
        with self.assertRaises(ValueError): model.envelope(*map(Q, (0, 0, 0, 25, 0)), self.p, available=False)

    def test_poa_domain_refused(self):
        for values in ((-1, 0, 0, 25, 0), (2001, 0, 0, 25, 0), (0, 0, 0, 25, 61)):
            with self.subTest(values=values), self.assertRaises(ValueError): model.envelope(*map(Q, values), self.p)

    def test_legacy_refusal(self):
        with self.assertRaises(ValueError): source.legacy_input({'Gb(i)': 800})

    def test_source_numeric_lexemes(self):
        self.assertEqual(source.number(Decimal('0.0')), 0)
        for value in (True, '0', Decimal('NaN'), 0.0):
            with self.subTest(value=value), self.assertRaises(ValueError): source.number(value)

    def test_integer_pair_parser(self):
        self.assertEqual(str(independent.R(independent.Token('-1.25e-2'))), '-1/80')
        for value in (True, '1.2', 1.2):
            with self.subTest(value=value), self.assertRaises(ValueError): independent.R(value)

    def test_strict_json(self):
        for raw in ('{"x":1,"x":2}', '[NaN]', '[Infinity]'):
            with self.subTest(raw=raw), self.assertRaises(ValueError): record.loads(raw)
            with self.subTest(raw=raw), self.assertRaises(ValueError): independent.parse(raw)

    def test_exclusive_record(self):
        with tempfile.TemporaryDirectory(prefix='poa-test-', dir='/private/tmp') as folder:
            p = Path(folder)/'record.json'; record.write(p, {'a': 1})
            with self.assertRaises(FileExistsError): record.write(p, {'a': 2})
            self.assertEqual(record.load(p), {'a': 1})

    def fixture(self):
        units = dict(zip(source.FIELDS[:6], ('W/m2', 'W/m2', 'W/m2', 'degree Celsius', 'm/s', 'degree')))
        return {'inputs': {'location': {'latitude': 1, 'longitude': 2}, 'meteo_data': {'radiation_db': 'PVGIS-ERA5', 'meteo_db': 'ERA5', 'use_horizon': False, 'year_min': 2021, 'year_max': 2023}, 'mounting_system': {'fixed': {'slope': {'value': 30, 'optimal': False}, 'azimuth': {'value': 0, 'optimal': False}}}}, 'meta': {'outputs': {'hourly': {'timestamp': 'hourly averages', 'variables': {k: {'units': v} for k, v in units.items()}}}}}

    def test_metadata_geometry(self):
        doc = self.fixture(); site = {'latitude_exact': '1', 'longitude_exact': '2'}
        self.assertEqual(source.metadata(doc, site)['legacy_surface_azimuth_deg'], 180)
        doc['inputs']['mounting_system']['fixed']['slope']['value'] = 0
        with self.assertRaises(ValueError): source.metadata(doc, site)

    def test_metadata_units_and_timezone(self):
        for key, value in (('Gb(i)', {'units': 'kW/m2'}), ('time', {'units': 'local'})):
            doc = self.fixture(); doc['meta']['outputs']['hourly']['variables'][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError): source.metadata(doc, {'latitude_exact': '1', 'longitude_exact': '2'})

    def test_reflected_poa_retained(self):
        c = self.pair((0, 20, 10, 25, 1))
        self.assertEqual(c['effective_irradiance_W_m2_exact'], ['57/2', '57/2'])

    def test_failed_group_has_no_annual_enclosure(self):
        for cls, values in ((study.Aggregate, [Q(0)]*7), (audit.Aggregate, [independent.R(0)]*7)):
            a = cls(); a.push('invented', values, {'failure': 'deliberate domain refusal'})
            result = a.result(); self.assertEqual(result['status'], 'INCOMPLETE_MODEL_DOMAIN')
            self.assertIsNone(result['paired_gain_microWh']); self.assertIsNone(result['energy_microWh'])

    def test_shared_bounds_tighter_than_independent_subtraction(self):
        c = self.pair((900, 50, 0, 30, 1))
        naive = [c['cooling']['net_AC_W'][0]-c['baseline']['net_AC_W'][1], c['cooling']['net_AC_W'][1]-c['baseline']['net_AC_W'][0]]
        self.assertGreater(c['paired_net_gain_W'][0], naive[0])
        self.assertLess(c['paired_net_gain_W'][1], naive[1])


if __name__ == '__main__':
    unittest.main()
