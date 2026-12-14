from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_drift import allowed_vertices
from drift import coefficient_path, lower_ratio


class ThermalDriftTests(unittest.TestCase):
    def test_endpoint_minima_match_independent_vertices(self):
        for warm, cool in ((Q(1), Q(3)), (Q(3), Q(1)), (Q(2), Q(2)), (Q(3), Q(-2)), (Q(-1), Q(-2))):
            for move in (Q(0), Q(1, 30), Q(1, 10), Q(1)):
                lo, hi = Q(-1, 10), Q(-1, 100)
                candidates = allowed_vertices(lo, hi, move)
                exact = min((1 + warm * x) / (1 + cool * y) for x, y in candidates)
                self.assertEqual(lower_ratio(Q(1), warm, cool, lo, hi, move), exact)

    def test_bound_is_exact_on_two_sample_step(self):
        scale = [[Q(1) if i // 2 == j // 2 else Q(10, 9) if i < 2 else Q(9, 10)
                  for j in range(4)] for i in range(4)]
        episode = [Q(100)] * 2, [Q(1)] * 2, [Q(1)] * 2, scale
        domain = Q(-1, 10), Q(0)
        for movement in (Q(0), Q(1, 20)):
            self.assertIsNone(coefficient_path(episode, domain, movement, [0, 0], Q(0), Q(1), 32))
        self.assertEqual(coefficient_path(episode, domain, Q(1, 10), [0, 0], Q(0), Q(1), 32), list(domain))

    def test_common_per_episode_path_when_ratio_allows_it(self):
        episode = [Q(100)] * 2, [Q(2)] * 2, [Q(1)] * 2, [[Q(1)] * 4] * 4
        path = coefficient_path(episode, (Q(-1, 10), Q(-1, 50)), Q(0), [0, 0], Q(0), Q(1), 32)
        self.assertEqual(path, [Q(-1, 10)] * 2)

    def test_refuses_impossible_irradiance_floor(self):
        episode = [Q(1)] * 2, [Q(1)] * 2, [Q(1)] * 2, [[Q(1)] * 4] * 4
        self.assertIsNone(coefficient_path(episode, (Q(-1, 10), Q(0)), Q(0), [0, 0], Q(0), Q(2), 32))
