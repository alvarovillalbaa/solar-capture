from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import audit
import record
import solver
import study


class MemoryTests(unittest.TestCase):
    def sample(self, i, g, w, now, previous):
        return record.Sample(i, (Q(g), -Q(w)), Q(now), Q(previous))

    def test_exact_minimum_between_active_affine_lines(self):
        rows = [self.sample(1, 1, 0, -1, -2), self.sample(2, 2, 0, 0, 2)]
        result = solver.optimize(solver.Envelope(rows, False, False), Q(1), 10)
        self.assertEqual((result['parameter'], result['error_K']), (Q(1, 4), Q(1, 2)))
        self.assertTrue(result['attained'])
        self.assertEqual(set(result['active_rows']), {(1,), (2,)})

    def test_excluded_persistence_endpoint_is_infimum(self):
        rows = [self.sample(1, 1, 0, -1, -1)]
        result = solver.optimize(solver.Envelope(rows, False, False), Q(1), 10)
        self.assertEqual((result['parameter'], result['error_K']), (1, 0))
        self.assertFalse(result['attained'])

    def test_joint_bound_with_distinct_inputs(self):
        rows = [self.sample(1, 1, 2, 8, 0), self.sample(2, 2, 1, 2, 0)]
        self.assertEqual(solver.steady(solver.Envelope(rows, True, False))['error_K'], 3)
        self.assertEqual(solver.steady(solver.Envelope(rows, False, False))['error_K'], 0)

    def test_right_and_left_forcing_are_distinct_records(self):
        left = record.Row(4, '2018-07-01T00:00:00', Q(5), Q(2), Q(12), Q(22), ())
        right = record.Row(5, '2018-07-01T00:05:00', Q(6), Q(3), Q(15), Q(26), ())
        self.assertEqual(list(record.samples([(left, right)], 'left'))[0],
                         self.sample(5, 5, 2, 14, 10))
        self.assertEqual(list(record.samples([(left, right)], 'right'))[0],
                         self.sample(5, 6, 3, 11, 7))

    def test_gap_and_refused_endpoint_are_retained(self):
        rows = [record.Row(i, f'2018-07-01T00:{m}:00', Q(5), Q(2), Q(12), Q(22), reasons)
                for i, (m, reasons) in enumerate([('00', ()), ('05', ()), ('10', ('missing:Tbom',)), ('20', ())])]
        ledger, links = record.matrix(rows, 300)
        self.assertEqual(len(links), 1)
        self.assertEqual(ledger[3]['link_reasons'], ['interval', 'endpoint_refused'])

    def test_coherent_trace_does_not_restart_inside_segment(self):
        samples = [self.sample(i, 1, 0, 2, 0) for i in (1, 2, 5)]
        self.assertEqual(study.coherent(samples, Q(1, 2), [Q(0)]*3, 80), [3, 3])

    def test_transposed_shape_audit_rejects_a_hidden_order_violation(self):
        pairs = [(record.Row(i-1, '', Q(g), Q(w), Q(0), Q(0), ()),
                  record.Row(i, '', Q(g), Q(w), Q(0), Q(0), ()))
                 for i, g, w in ((1, 1, 3), (3, 2, 1), (5, 1, 1))]
        audit.verify_shape_and_errors(pairs, 'left', [Q(1), Q(2), Q(1)], Q(1, 3), Q(3), False, True)
        with self.assertRaises(AssertionError):
            audit.verify_shape_and_errors(pairs, 'left', [Q(2), Q(1), Q(2)], Q(1, 3), Q(3), False, True)

    def test_relaxation_divides_one_step_error_by_one_plus_memory(self):
        row = self.sample(1, 1, 0, -2, -1)
        a = Q(3, 5)
        b = a/(1+a)
        first = solver.Envelope([row], False, False).oracle(a)[0]
        normalized = solver.Envelope([row], False, True).oracle(b)[0]
        self.assertEqual(first/(1+a), normalized)
