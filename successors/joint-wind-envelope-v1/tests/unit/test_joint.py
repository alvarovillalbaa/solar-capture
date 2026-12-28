"""Authored sharp-profile/dual/rounding controls,never the complete source matrix."""
from copy import deepcopy
from fractions import Fraction as F
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import audit
import kernel
import record
from summaries import Group
PARAMS = {'U0': '25', 'U1': '6.84', 'maximum_POA': '2000', 'maximum_wind10m': '60'}


def case(g, w, air=0):
    return {'site_id': 'AUTHORED', 'source_midpoint_UTC': '20210101:0030', 'year': 2021, 'month': 1,
        'source_Int_flag': 0, 'incident_POA_mean': F(g), 'wind10m_mean': F(w), 'ambient_mean_C': F(air)}


class JointControls(unittest.TestCase):
    def test_01_forced_dark_mean(self):
        p = kernel.certificate(case(0, 3), PARAMS)
        self.assertEqual([p['proof'][k] for k in ['lower', 'mean_hold', 'upper']], ['0', '0', '0'])
        audit.validate_certificate(p, PARAMS)

    def test_02_zero_wind_unique(self):
        p = kernel.certificate(case(500, 0), PARAMS)
        self.assertEqual(p['proof']['lower'], p['proof']['upper'])

    def test_03_max_wind_unique(self):
        p = kernel.certificate(case(500, 60), PARAMS)
        self.assertEqual(p['proof']['lower'], p['proof']['upper'])

    def test_04_low_wind_lower_tangent(self):
        p = kernel.certificate(case(500, 3), PARAMS)
        self.assertEqual(p['proof']['lower_branch'], 'TANGENT_ON_ACTIVE_IRRADIANCE')
        self.assertLess(F(p['proof']['lower']), F(p['proof']['mean_hold']))

    def test_05_high_wind_lower_endpoint(self):
        p = kernel.certificate(case(500, 50), PARAMS)
        self.assertEqual(p['proof']['lower_branch'], 'MAXIMUM_ACTIVE_WIND')

    def test_06_upper_wind_in_dark(self):
        p = kernel.certificate(case(500, 3), PARAMS)
        self.assertEqual(p['proof']['upper'], '20')

    def test_07_upper_requires_three_atoms(self):
        p = kernel.certificate(case(1500, 40), PARAMS)
        self.assertEqual(p['proof']['upper_branch'], 'ENDPOINT_WIND_MIXTURE')
        self.assertEqual(len(p['proof']['upper_profile']), 3)

    def test_08_full_irradiance_duty(self):
        p = kernel.certificate(case(2000, 10), PARAMS)
        self.assertEqual(p['proof']['lower'], p['proof']['mean_hold'])
        self.assertGreater(F(p['proof']['upper']), F(p['proof']['mean_hold']))

    def test_09_both_branch_ties(self):
        for g, w in [(500, 15), (500, 45)]:
            p = kernel.certificate(case(g, w), PARAMS)
            audit.validate_certificate(p, PARAMS)
            self.assertEqual(p, audit.solve(case(g, w), PARAMS))

    def test_10_exhaustive_authored_means(self):
        for g in [0, 100, 500, 1000, 1500, 2000]:
            for w in [0, 1, 10, 15, 30, 45, 59, 60]:
                a = kernel.certificate(case(g, w), PARAMS)
                self.assertEqual(a, audit.solve(case(g, w), PARAMS))
                audit.validate_certificate(a, PARAMS)

    def test_11_irradiance_outside_retained(self):
        p = kernel.certificate(case(2001, 2), PARAMS)
        self.assertIsNone(p['proof'])
        audit.validate_certificate(p, PARAMS)

    def test_12_wind_outside_retained(self):
        p = kernel.certificate(case(100, 61), PARAMS)
        self.assertEqual(p['status'], 'OUTSIDE_DECLARED_JOINT_SUPPORT')

    def test_13_false_primal_mean_refused(self):
        p = kernel.certificate(case(500, 3), PARAMS)
        p['proof']['lower_profile'][0][2] = '1'
        with self.assertRaises(ValueError):
            audit.validate_certificate(p, PARAMS)

    def test_14_false_dual_refused(self):
        p = kernel.certificate(case(500, 3), PARAMS)
        p['proof']['upper_dual'][0] = '0'
        with self.assertRaises(ValueError):
            audit.validate_certificate(p, PARAMS)

    def test_15_negative_quadratic_interior_refused(self):
        self.assertFalse(audit.quadratic_nonnegative([F(3), F(-4), F(1)], F(4)))

    def test_16_quadratic_tangent_zero(self):
        self.assertTrue(audit.quadratic_nonnegative([F(4), F(-4), F(1)], F(4)))

    def test_17_signed_outward_display(self):
        for x in [F(-1, 3), F(1, 3), F(-2), F(0), F(25, 7)]:
            down, up = kernel.display(x), kernel.display(x, True)
            self.assertTrue(F(down) <= x <= F(up))
            self.assertEqual(down, audit.round_text(x))
            self.assertEqual(up, audit.round_text(x, True))

    def test_18_group_integer_mean_enclosure(self):
        group = Group('T2')
        cert = kernel.certificate(case(500, 3, -10), PARAMS)
        for _ in range(7):
            group.push(cert)
        result = group.result()
        for name, value in [('lower_C', F(-10) + F(cert['proof']['lower'])), ('upper_C', F(-10) + F(cert['proof']['upper']))]:
            low, high = map(F, result['mean_intervals'][name])
            self.assertTrue(low <= value <= high and high - low <= F(1, 10 ** 9))

    def test_19_unsupported_group_withholds_mean(self):
        group = Group('T2')
        group.push(kernel.certificate(case(2001, 3), PARAMS))
        self.assertFalse(group.result()['full_group_mean_bounds_available'])
        self.assertTrue(all(v is None for v in group.result()['mean_intervals'].values()))

    def test_20_zero_budget_classification(self):
        group = Group('T2')
        group.push(kernel.certificate(case(500, 3), PARAMS))
        self.assertEqual(group.result()['budget_counts']['0'], {'REFUTED_BY_ATTAINED_PROFILE': 1})

    def test_21_air_additive_only(self):
        a = kernel.certificate(case(500, 3, 0), PARAMS)
        b = kernel.certificate(case(500, 3, 20), PARAMS)
        self.assertEqual(a['proof'], b['proof'])

    def test_22_global_edge_duals_on_interior_points(self):
        p = kernel.certificate(case(1500, 40), PARAMS)['proof']
        for x in [F(0), F(123), F(1999), F(2000)]:
            for w in [F(0), F(7, 3), F(50), F(60)]:
                val = x / (25 + F('6.84') * w)
                lo = sum(a * b for a, b in zip(map(F, p['lower_dual']), [x, w, F(1)], strict=True))
                hi = sum(a * b for a, b in zip(map(F, p['upper_dual']), [x, w, F(1)], strict=True))
                self.assertTrue(lo <= val <= hi)

    def test_23_strict_JSON(self):
        for raw in [b'{"x":1,"x":2}', b'{"x":NaN}', b'{"x":Infinity}']:
            with self.assertRaises(ValueError):
                record.decode(raw)

    def test_24_string_number_not_a_raw_number(self):
        doc = audit.raw_document(b'{"numeric":1.2,"string":"1.2"}')
        self.assertEqual(audit.number(doc['numeric']), F(6, 5))
        with self.assertRaises(ValueError):
            audit.number(doc['string'])


if __name__ == '__main__':
    unittest.main()
