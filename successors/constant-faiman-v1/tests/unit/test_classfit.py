"""T2 authored finite samples,dual alternatives and strict-domain boundaries."""
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import audit
import record
import solver as s


def row(i, G=100, wind=1, rise=10):
    return {'source_row': i, 'G': Q(G), 'wind': Q(wind), 'rise': Q(rise), 'reasons': []}


class ClassFit(unittest.TestCase):
    def setUp(self):
        self.rows = [row(0, rise=10), row(1, rise=20)]
        self.box = s.derive_box(self.rows, Q(10))

    def check(self, result, delta, rows=None, box=None):
        rows = self.rows if rows is None else rows
        box = self.box if box is None else box
        return audit.check_query(record.pack({'allowance_K': Q(delta), **result}), rows, record.pack(box), {r['source_row']: r for r in rows})

    def test_global_conflict(self):
        result = s.feasible(self.rows, Q(4), self.box)
        self.assertEqual(result['status'], 'GLOBAL_DUAL_REFUTATION')
        self.assertEqual(len(result['certificate']['terms']), 2)
        self.check(result, 4)

    def test_equality_admitted(self):
        result = s.feasible(self.rows, Q(5), self.box)
        self.assertEqual(result['status'], 'FINITE_POSITIVE_WITNESS')
        self.assertEqual(result['maximum_absolute_residual_K'], 5)
        self.check(result, 5)

    def test_sharp_known_infimum(self):
        fit = s.search(self.rows, [(Q(10), Q(0))], Q(1, 10**9), budgets=[0, 5, 10])
        a, b = fit['minimax_interval_K']
        self.assertTrue(a <= 5 <= b and b-a <= Q(1, 10**9))
        self.assertFalse(fit['finite_optimizer_attainment_claimed'])

    def test_strict_u0_boundary(self):
        rows = [row(0, G=100, wind=1, rise=1), row(1, G=100, wind=2, rise=Q(1, 2))]
        upper = s.primal(rows, (Q(1), Q(100)))['maximum_absolute_residual_K']
        box = s.derive_box(rows, upper)
        result = s.feasible(rows, Q(0), box)
        self.assertEqual(result['status'], 'STRICT_U0_BOUNDARY_REFUTATION')
        self.check(result, 0, rows, box)

    def test_unattained_zero_infimum_bracket(self):
        rows = [row(0, G=100, wind=1, rise=1), row(1, G=100, wind=2, rise=Q(1, 2))]
        fit = s.search(rows, [(Q(1), Q(100))], Q(1, 10**6))
        self.assertEqual(fit['minimax_interval_K'][0], 0)
        self.assertLessEqual(fit['minimax_interval_K'][1], Q(1, 10**6))
        self.assertGreater(fit['upper_witness']['U0'], 0)

    def test_exact_fit_zero(self):
        rows = [row(0, G=100, wind=0, rise=10), row(1, G=100, wind=1, rise=5)]
        fit = s.search(rows, [(Q(10), Q(10))], Q(1, 10**9))
        self.assertEqual(fit['minimax_interval_K'], [0, 0])
        self.assertEqual(fit['bisections'], [])

    def test_missing_global_box_refused(self):
        with self.assertRaisesRegex(ValueError, 'no source-derived'):
            s.derive_box([row(0, wind=0)], Q(1))

    def test_box_is_derived_not_arbitrary(self):
        self.assertEqual(self.box['source_row'], 1)
        self.assertEqual(self.box['U0_upper'], 10)
        self.assertEqual(self.box['U1_upper'], 10)

    def test_dark_row_refutation(self):
        rows = self.rows+[row(2, G=0, rise=-3)]
        result = s.feasible(rows, Q(2), self.box)
        self.assertEqual(result['reason'], 'dark_residual_exceeds_allowance')
        self.check(result, 2, rows)

    def test_positive_rise_required(self):
        rows = self.rows+[row(2, rise=-3)]
        result = s.feasible(rows, Q(3), self.box)
        self.assertEqual(result['reason'], 'positive_irradiance_requires_positive_rise')
        self.check(result, 3, rows)

    def test_zero_lower_rise_not_divided(self):
        rows = [row(0, rise=5)]
        cs, refusal = s.constraints(rows, Q(5), self.box)
        self.assertIsNone(refusal)
        self.assertEqual(len(cs), 5)

    def test_zero_irradiance_requires_only_residual(self):
        rows = [row(0, G=0, rise=5)]
        cs, refusal = s.constraints(rows, Q(5), self.box)
        self.assertIsNone(refusal)
        self.assertEqual(len(cs), 4)

    def test_three_constraint_farkas(self):
        cs = [s.constraint('a', -1, 0, 0), s.constraint('b', 0, -1, 0), s.constraint('c', 1, 1, -1)]
        result = s.certificate(cs, [0, 1, 2])
        self.assertEqual(len(result['terms']), 3)
        self.assertLess(result['weighted_rhs'], 0)

    def test_parallel_same_direction_not_false_conflict(self):
        cs = [s.constraint('a', 1, 1, 1), s.constraint('b', 2, 2, 1)]
        with self.assertRaises(ValueError):
            s.certificate(cs, [0, 1])

    def test_duplicate_vertices_retained_as_single_point(self):
        cs = [s.constraint('a', -1, 0, 0), s.constraint('b', 0, -1, 0),
              s.constraint('c', 1, 0, 10), s.constraint('d', 0, 1, 10), s.constraint('e', 1, 1, 0)]
        poly = s.clip(s.rectangle(self.box), 4, cs)
        self.assertEqual(len(poly), 1)
        self.assertEqual(poly[0][:2], (0, 0))

    def test_wrong_weight_refused(self):
        result = record.pack(s.feasible(self.rows, Q(4), self.box))
        result['certificate']['terms'][0]['weight'] = '0'
        with self.assertRaises(AssertionError):
            self.check(result, 4)

    def test_wrong_primal_max_refused(self):
        result = record.pack(s.feasible(self.rows, Q(5), self.box))
        result['maximum_absolute_residual_K'] = '0'
        with self.assertRaises(ValueError):
            self.check(result, 5)

    def test_negative_parameter_refused(self):
        with self.assertRaises(AssertionError):
            s.primal(self.rows, (Q(-1), Q(1)))

    def test_float_parameter_refused(self):
        result = record.pack(s.feasible(self.rows, Q(5), self.box))
        result['U0'] = 10.0
        with self.assertRaises(AssertionError):
            self.check(result, 5)

    def test_iteration_cap_kept(self):
        with self.assertRaisesRegex(ValueError, 'iteration cap'):
            s.search(self.rows, [(Q(10), Q(0))], Q(1, 10**9), maximum=1)


if __name__ == '__main__':
    unittest.main()
