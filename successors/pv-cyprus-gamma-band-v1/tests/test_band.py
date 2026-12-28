from fractions import Fraction as Q
import unittest

from run_band import construct_hi
from pair_margin import Transfer, cleared_margin, minimum_candidates


class BandTests(unittest.TestCase):
    def test_elimination_matches_a_direct_margin(self):
        a = Transfer(Q(2), Q(9), Q(8), Q(120), Q(280))
        b = Transfer(Q(1, 2), Q(13), Q(11), Q(300), Q(85))
        x, w, correction, residual = Q(-1, 200), Q(1, 500), Q(60), Q(20)
        p = cleared_margin(a, b, w, correction, residual)
        left = (p[2] * x + p[1]) * x + p[0]
        da, db = [1 + t.cool_destination_delta * (x + w) for t in (a, b)]
        A, B = [t.scale * (1 + t.warm_source_delta * x) / d for t, d in ((a, da), (b, db))]
        direct = (A * (120 + correction - residual) - (280 + residual)) * B
        direct += B * (300 - residual) - (85 + correction + residual)
        self.assertEqual(left, direct * da * db)

    def test_minimum_may_be_inside_interval(self):
        self.assertEqual(minimum_candidates((Q(3), Q(-4), Q(2)), Q(0), Q(2)),
                         [(0, 3), (1, 1), (2, 3)])

    def test_concave_case_uses_endpoints(self):
        self.assertEqual(minimum_candidates((Q(0), Q(2), Q(-1)), Q(0), Q(2)), [(0, 0), (2, 0)])

    def test_constructive_search_keeps_a_feasible_endpoint(self):
        def fit(w):
            return {"minimum_residual_W_m2": 1 - w}
        hi, witness = construct_hi(fit, Q(1, 4), Q(1), Q(1, 2), Q(1, 4), 3)
        self.assertGreaterEqual(hi, Q(1, 2))
        self.assertLessEqual(witness["minimum_residual_W_m2"], Q(1, 2))
