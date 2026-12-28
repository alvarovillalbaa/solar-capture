"""Exposed T2 arithmetic fixtures, not the registered matrix or physical data."""
from copy import deepcopy
from fractions import Fraction as Q
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common
import kernel
import audit


class AllocationControls(unittest.TestCase):
    def setUp(self):
        self.inputs = common.load(common.HERE/'inputs.json')
        self.protocol = common.load(common.HERE/'protocol.json')
        self.p = kernel.constants(self.inputs)
        self.case = {'id': 'T2-development', 'G_W_m2': 333, 'sky_below_air_K': 7, 'K_W_m2K': 47, 'H_W_m2K': 17}
        self.c = kernel.context(self.case, self.p)
        self.z = audit.setup(self.case, self.inputs)

    def test_exact_primitive(self):
        self.assertEqual(self.p['absorptance'], Q.from_float(.9))
        self.assertNotEqual(self.p['absorptance'], Q(9, 10))

    def test_view_factor(self):
        self.assertEqual(self.p['w'], Q(4201915656573739, 4503599627370496))
        self.assertTrue(0 < self.p['w'] < 1)

    def test_matrix_metadata_only(self):
        rows = kernel.cases(self.inputs)
        self.assertEqual(len(rows), 96)
        self.assertEqual(len({row['id'] for row in rows}), 96)

    def test_zero_light(self):
        c = kernel.context(dict(self.case, G_W_m2=0), self.p)
        self.assertEqual(c['beta'], 0)
        self.assertEqual(kernel.dc(Q(280), c), 0)

    def test_low_light(self):
        c = kernel.context(dict(self.case, G_W_m2=100), self.p)
        self.assertEqual(c['beta'], self.p['efficiency']*self.p['low_irradiance_factor']*10000)

    def test_125_branch(self):
        c = kernel.context(dict(self.case, G_W_m2=125), self.p)
        self.assertEqual(c['beta'], self.p['efficiency']*self.p['low_irradiance_factor']*125**2)

    def test_above_branch(self):
        c = kernel.context(dict(self.case, G_W_m2=126), self.p)
        self.assertEqual(c['beta'], self.p['efficiency']*126)

    def test_potential_dc_decreases(self):
        self.assertGreater(kernel.dc(Q(280), self.c), kernel.dc(Q(320), self.c))
        self.assertGreater(self.c['b'], 0)

    def test_transfer_cancels(self):
        x, y, h, c = Q(310), Q(295), Q(6), self.c
        f, r = kernel.residual(x, y, h, c)
        total = c['absorbed']-kernel.dc(x, c)-h*(x-c['air_K'])-(c['H']-h)*(y-c['air_K'])
        total -= c['ef']*(x**4-c['Bf'])+c['er']*(y**4-c['Br'])
        self.assertEqual(f+r, total)

    def test_separate_horner_equations(self):
        for x, y, h in ((Q(310), Q(295), Q(6)), (Q(270), Q(280), Q(0)), (Q(320), Q(300), Q(17))):
            self.assertEqual(list(kernel.residual(x, y, h, self.c)), audit.face_values(self.z, h, x, y))

    def test_domain_fixture(self):
        primary = kernel.domain(self.c)
        self.assertEqual(primary, audit.domain_certificate(self.z))
        self.assertGreater(primary['rear_outward_radiation_at_air_W_m2'], 0)

    def test_positive_definite_identity(self):
        K, f, r, zf, zr = Q(47), Q(5), Q(8), Q(3), Q(-2)
        A, C = K+f, K+r
        self.assertEqual(A*C-K*K, K*(f+r)+f*r)
        self.assertEqual(A*zf*zf-2*K*zf*zr+C*zr*zr, K*(zf-zr)**2+f*zf**2+r*zr**2)

    def test_implicit_derivative_identity(self):
        A, C, K, df, dr = map(Q, (60, 70, 47, -2, -3))
        determinant = A*C-K*K
        xp = (-C*df+K*dr)/determinant; yp = (-K*df+A*dr)/determinant
        self.assertEqual(A*xp-K*yp, -df)
        self.assertEqual(-K*xp+C*yp, dr)

    def test_stationary_is_maximum_sign(self):
        df, C, K, second = Q(-1), Q(25), Q(20), Q(1, 20)
        dr = C/K*df; yp = dr/C
        self.assertEqual(-C*df+K*dr, 0)
        self.assertLess(df+(K-second*df)*yp, 0)

    def test_zero_K_refused(self):
        with self.assertRaises(ValueError):
            kernel.domain(dict(self.c, K=Q(0)))

    def test_warm_sky_refused(self):
        with self.assertRaises(ValueError):
            kernel.domain(dict(self.c, sky=self.c['air_K']+1))

    def test_rear_air_bath_refused(self):
        with self.assertRaises(ValueError):
            kernel.domain(dict(self.c, Br=self.c['air_K']**4))

    def test_extraction_violation_refused(self):
        with self.assertRaises(ValueError):
            kernel.domain(dict(self.c, absorbed=Q(0)))

    def test_feedback_violation_refused(self):
        with self.assertRaises(ValueError):
            kernel.domain(dict(self.c, b=Q(100)))

    def test_manufactured_ambient_root(self):
        c = kernel.context(dict(self.case, G_W_m2=0, sky_below_air_K=0), self.p)
        self.assertEqual(kernel.residual(c['air_K'], c['air_K'], Q(4), c), (0, 0))

    def test_root_enclosure_and_decimal(self):
        e = kernel.enclose(self.c, Q(1, 2), self.protocol)
        audit.check_box(e, Q(1, 2), self.z, self.protocol)
        self.assertEqual(e['box']['front_K'][1]-e['box']['front_K'][0], Q(1, 2**27))

    def test_shifted_box_refused(self):
        e = kernel.enclose(self.c, Q(1, 2), self.protocol)
        e['box']['front_K'] = [v+Q(1, 100) for v in e['box']['front_K']]
        with self.assertRaises(ValueError):
            audit.check_box(e, Q(1, 2), self.z, self.protocol)

    def test_forged_DC_refused(self):
        e = kernel.enclose(self.c, Q(1, 2), self.protocol)
        e['DC_W_m2'][0] += 1
        with self.assertRaises(ValueError):
            audit.check_box(e, Q(1, 2), self.z, self.protocol)

    def test_night_temperature_is_not_DC_gain(self):
        case = dict(self.case, G_W_m2=0)
        c = kernel.context(case, self.p); z = audit.setup(case, self.inputs)
        roots = [kernel.enclose(c, Q(s), self.protocol) for s in self.inputs['front_convection_fractions_exact']]
        result = kernel.optimum(roots, c)
        self.assertEqual(result, audit.endpoint_result(roots, z, 0))
        self.assertEqual(result['DC_maximizers'], 'all_splits')
        self.assertEqual(result['max_minus_balanced_DC_W_m2'], [0, 0])

    def test_exact_record_roundtrip_and_exclusive_write(self):
        with tempfile.TemporaryDirectory(prefix='en01-allocation-control-') as temporary:
            path = Path(temporary)/'one.json'; value = {'q': Q(1, 3)}
            common.write(path, value)
            self.assertEqual(common.load(path), value)
            with self.assertRaises(FileExistsError):
                common.write(path, deepcopy(value))

    def test_duplicate_and_nonfinite_JSON_refused(self):
        with tempfile.TemporaryDirectory(prefix='en01-allocation-json-') as temporary:
            path = Path(temporary)/'one.json'
            for raw in ('{"a":1,"a":2}', '{"a":NaN}'):
                path.write_text(raw)
                with self.assertRaises(ValueError):
                    common.load(path)


if __name__ == '__main__':
    unittest.main()
