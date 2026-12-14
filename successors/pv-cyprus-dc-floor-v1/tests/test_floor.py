from fractions import Fraction as Q
import unittest

from floor import Link, fit, lower, metrics


def link(row, day, deficit=0, scale=1):
    return Link(row, day, Q(100), Q(90), Q(scale), Q(100 - deficit))


class FloorTests(unittest.TestCase):
    def test_daily_maximum_weights_days_equally(self):
        records = [link(1, "1", 30), link(2, "1", 20), link(3, "2", 15), link(4, "3", 10)]
        daily = fit(records, "profile_day", Q(1, 2))
        point = fit(records, "profile_point", Q(1, 2))
        self.assertEqual(daily["unit_maxima_W"], {"1": 30, "2": 15, "3": 10})
        self.assertEqual((daily["units"], daily["quantile_W"]), (3, 15))
        self.assertEqual((point["units"], point["quantile_W"]), (4, 20))

    def test_ramp_scale_normalizes_then_restores_units(self):
        record = link(1, "1", 30, 3)
        card = fit([record], "profile_ramp_day", Q(1, 2))
        self.assertEqual(card["quantile_W"], 10)
        self.assertEqual(lower(link(2, "2", scale=4), "profile_ramp_day", card["quantile_W"]), 60)

    def test_insufficient_calibration_produces_zero(self):
        record = link(1, "1")
        card = fit([record], "profile_day", Q(9, 10))
        self.assertIsNone(card["quantile_W"])
        self.assertEqual(lower(record, "profile_day", card["quantile_W"]), 0)

    def test_ties_are_covered_and_day_fails_if_one_link_misses(self):
        rows = [link(1, "1", 10), link(2, "1", 13), link(3, "2", 0)]
        score = metrics(rows, "profile_day", Q(10))
        self.assertEqual(score["covered_days"], 1)
        self.assertEqual(score["covered_links"], 2)
        self.assertEqual(score["maximum_shortfall_W"], 3)

    def test_persistence_uses_measured_origin_and_floor_is_nonnegative(self):
        record = link(1, "1")
        self.assertEqual(lower(record, "measured_dc_day", Q(10)), 80)
        self.assertEqual(lower(record, "profile_day", Q(110)), 0)
