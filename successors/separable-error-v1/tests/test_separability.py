import copy
from fractions import Fraction as F
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import audit
import model
import records


def rows(matrix):
    return [{'source_row': len(line) * i + j, 'G': F(i + 1), 'T': F(j + 1), 'P': F(p)} for i, line in enumerate(matrix) for j, p in enumerate(line)]


class SeparabilityControls(unittest.TestCase):
    def setUp(self):
        self.r = rows([[1, 2], [3, 6]])
        self.bad = rows([[1, 2], [3, 7]])
        self.inp = records.load(records.HERE / 'inputs.json')
        self.cyclic = rows(self.inp['authored_counterexample_power'])

    def test_rank_one_exact_primal(self):
        result = model.feasible(self.r, 0)
        self.assertEqual(audit.certificate(self.r, records.pack(result), 0), (4, 0))

    def test_inconsistent_cycle(self):
        result = model.feasible(self.bad, 0)
        self.assertEqual(audit.certificate(self.bad, records.pack(result), 0), (0, 4))

    def test_exact_zero_minimum(self):
        self.assertEqual(model.minimize(self.r, F(1, 2), 12)['relative_minimum_interval'], [0, 0])

    def test_all_rectangles_pass_but_joint_fails(self):
        self.assertTrue(all(r['individually_feasible'] for r in model.rectangles(self.cyclic, F(1, 2))))
        self.assertEqual(model.feasible(self.cyclic, F(1, 2))['status'], 'NO_SEPARABLE_FIT_IN_BOX')

    def test_rectangle_feasibility_formula_matches_global_four_points(self):
        for rectangle in model.rectangles(self.cyclic, F(1, 2)):
            subset = [r for r in self.cyclic if r['G'] in rectangle['G'] and r['T'] in rectangle['T']]
            self.assertEqual(model.feasible(subset, F(1, 2))['status'], 'SEPARABLE_WITHIN_BOX')

    def test_counterexample_independent_exact_proof(self):
        result = model.counterexample(self.inp)
        audit.counterexample(records.pack(result), self.inp)

    def test_counterexample_threshold_bracket(self):
        lo, hi = model.minimize(self.cyclic, F(3, 4), 20)['relative_minimum_interval']
        self.assertLess(lo, F(3, 5))
        self.assertGreaterEqual(hi, F(3, 5))
        self.assertLessEqual(hi - lo, F(1, 2**20))

    def test_threshold_equality_feasible(self):
        result = model.feasible(self.cyclic, F(3, 5))
        self.assertEqual(audit.certificate(self.cyclic, records.pack(result), F(3, 5)), (9, 0))

    def test_common_gain_invariance(self):
        scaled = [dict(r, P=r['P'] * 71) for r in self.bad]
        self.assertEqual(model.minimize(self.bad, F(1, 2), 20)['relative_minimum_interval'], model.minimize(scaled, F(1, 2), 20)['relative_minimum_interval'])

    def test_axis_gain_invariance(self):
        scaled = [dict(r, P=r['P'] * (r['G'] + 2) / (r['T'] + 3)) for r in self.cyclic]
        for eta in [F(1, 2), F(3, 5), F(2, 3)]:
            self.assertEqual(model.feasible(self.cyclic, eta)['status'], model.feasible(scaled, eta)['status'])

    def test_row_order_invariance(self):
        for eta in [0, F(1, 100), F(1, 2)]:
            self.assertEqual(model.feasible(self.bad, eta)['status'], model.feasible(list(reversed(self.bad)), eta)['status'])

    def test_missing_edge_not_imputed(self):
        self.assertEqual(model.feasible(self.bad[:-1], 0)['status'], 'SEPARABLE_WITHIN_BOX')

    def test_disconnected_components(self):
        self.assertEqual(model.feasible([self.r[0], self.r[3]], 0)['status'], 'SEPARABLE_WITHIN_BOX')

    def test_nonpositive_power_refused(self):
        with self.assertRaises(ValueError):
            model.feasible([dict(self.r[0], P=0)], 0)

    def test_duplicate_coordinate_refused(self):
        with self.assertRaises(ValueError):
            model.feasible(self.r + [dict(self.r[0], source_row=100)], 0)

    def test_duplicate_source_row_refused(self):
        with self.assertRaises(ValueError):
            model.feasible([self.r[0], dict(self.r[1], source_row=0)], 0)

    def test_bad_allowances_refused(self):
        for eta in [F(-1, 10), 1, 2]:
            with self.assertRaises(ValueError):
                model.feasible(self.r, eta)

    def test_forged_primal_refused(self):
        cert = records.pack(model.feasible(self.r, 0))
        cert['positive_potentials']['G:1'] = '1000'
        with self.assertRaises(AssertionError):
            audit.certificate(self.r, cert, 0)

    def test_forged_cycle_product_refused(self):
        cert = records.pack(model.feasible(self.bad, 0))
        cert['cycle_multiplier'] = '1'
        with self.assertRaises(AssertionError):
            audit.certificate(self.bad, cert, 0)

    def test_open_cycle_refused(self):
        cert = records.pack(model.feasible(self.bad, 0))
        cert['cycle'][0]['to'] = 'T:999'
        with self.assertRaises(AssertionError):
            audit.certificate(self.bad, cert, 0)


if __name__ == '__main__':
    unittest.main()
