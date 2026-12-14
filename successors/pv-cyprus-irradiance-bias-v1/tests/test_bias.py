from fractions import Fraction as Q
import unittest

from audit import exact_interval, via_path_length
from bias import (
    affine_light_boxes, assignment, best_coverage, common_range, graph_closure,
    interval_from_slacks, slack_constraints,
)


class BiasTests(unittest.TestCase):
    def setUp(self):
        self.lights = [Q(100), Q(50)]
        self.factors = [(Q(1), Q(1))]*2
        self.power = (Q(100),)*4
        self.graph = graph_closure((self.power[:2], self.power[2:]), Q(0), Q(0))

    def evaluate(self, mode):
        boxes, domain = affine_light_boxes(self.lights, mode, 1, Q(20))
        result = interval_from_slacks(slack_constraints(boxes, self.factors, self.power, self.graph, Q(0), Q(1), domain))
        reference = exact_interval(mode, self.lights, self.factors,
                                   via_path_length(self.power, Q(0), Q(0)), self.power, 1, Q(20), Q(0), Q(1))[0]
        self.assertEqual(result["interval"], reference)
        return result["interval"], boxes

    def test_sharp_samplewise_halfwidth(self):
        interval, boxes = self.evaluate("samplewise_halfwidth")
        self.assertEqual(interval, [Q(25), None])
        witness = assignment(interval[0], boxes, self.factors, self.power, self.graph, Q(0), Q(1))
        self.assertEqual([row["irradiance_W_m2"] for row in witness], [Q(75), Q(75)])
        self.assertEqual([row["powers_W"] for row in witness], [[Q(100),Q(100)]]*2)

    def test_absolute_and_fractional_pulse(self):
        self.assertEqual(self.evaluate("pulse_additive")[0], [Q(10), Q(90)])
        self.assertEqual(self.evaluate("pulse_relative")[0], [Q(1, 5), Q(9, 5)])

    def test_incompatible_electrical_ratios(self):
        pairs = [(Q(100),Q(100)), (Q(200),Q(100))]
        self.assertIsNone(graph_closure(pairs, Q(0), Q(0)))
        self.assertIsNone(via_path_length([p for line in pairs for p in line], Q(0), Q(0)))

    def test_best_coverage_uses_closed_point_and_nearest_zero(self):
        intervals = [[Q(-3),Q(-2)], [Q(-2),Q(0)], [Q(3),None], [None,Q(3)]]
        self.assertEqual(best_coverage(intervals), (Q(-2), [0,1,3]))
        self.assertIsNone(common_range(intervals))
        self.assertEqual(best_coverage([[Q(-4),Q(-1)], [Q(1),Q(4)]]), (Q(-1), [0]))

    def test_zero_slope_and_unbounded_interval_are_preserved(self):
        self.assertEqual(interval_from_slacks([(Q(0),Q(1),["valid"])])["interval"], [None,None])
        blocked = interval_from_slacks([(Q(0),Q(-1),["empty"])])
        self.assertIsNone(blocked["interval"])
        self.assertEqual(blocked["constant_refusal"], ["empty"])
