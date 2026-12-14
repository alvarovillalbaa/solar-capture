from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run_joint_profile import pair_bound
from joint_profile import minimum_path, pair_margins


class JointProfileTests(unittest.TestCase):
    def test_opposite_transfer_cancels_the_unseen_bias(self):
        self.assertEqual(pair_margins((Q(2), Q(100), Q(100)), (Q(2), Q(100), Q(100)), Q(60), Q(20)),
                         [Q(-60), Q(300)])

    def test_search_brackets_the_continuous_pair_crossing(self):
        outbound = ([Q(100)] * 2, [Q(1)] * 2, [Q(1)] * 2, [[Q(1)] * 2, [Q(12, 11), Q(1)]])
        returning = ([Q(100)] * 2, [Q(1)] * 2, [Q(1)] * 2, [[Q(1), Q(12, 11)], [Q(1)] * 2])
        data = {"left": ("june", self.two_channel(outbound)), "right": ("august", self.two_channel(returning))}
        plan = {"opposing_transfers": [[("left", 2, 0), ("right", 0, 2)]],
                "pair_bisection_tolerance": "1/10000"}
        lower, upper = pair_bound(plan, data, (Q(-1, 4), Q(0)), Q(0), Q(1), Q(0), Q(1, 4))
        crossing = Q(3, 44)
        self.assertLess(lower["drift_per_K"], crossing)
        self.assertGreaterEqual(upper, crossing)
        self.assertLessEqual(upper - lower["drift_per_K"], Q(1, 10000))

    def test_minimum_drift_attained_at_unique_endpoints(self):
        record = ([Q(100)] * 2, [Q(1)] * 2, [Q(1)] * 2, [[Q(1), Q(10, 9)], [Q(1, 2), Q(1)]])
        seed = [Q(-1, 10), Q(0)]
        self.assertEqual(minimum_path(self.two_channel(record), (Q(-1, 10), Q(0)), [Q(0)] * 2,
                                      Q(0), Q(1), seed, 30), seed)

    def test_minimum_saves_the_full_slack_when_a_constant_path_exists(self):
        record = ([Q(100)] * 2, [Q(1)] * 2, [Q(1)] * 2, [[Q(1), Q(1, 2)], [Q(1, 2), Q(1)]])
        seed = [Q(-1, 10), Q(0)]
        path = minimum_path(self.two_channel(record), (Q(-1, 10), Q(0)), [Q(0)] * 2, Q(0), Q(1), seed, 30)
        self.assertEqual(path[0], path[1])

    @staticmethod
    def two_channel(record):
        light, warm, cool, ratios = record
        return light, warm, cool, [[r for value in row for r in (value, value)] for row in ratios for _ in range(2)]
