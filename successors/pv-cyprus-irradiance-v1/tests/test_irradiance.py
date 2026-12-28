from fractions import Fraction as Q
from typing import NamedTuple
import unittest

from irradiance import Origin, deviations, origins, prediction, profile, raw_trend


class Row(NamedTuple):
    source_row: int
    label: str
    G: Q


class IrradianceTest(unittest.TestCase):
    support = (0, 2000)

    def test_exact_history_and_no_future_peek(self):
        rows = [Row(i, "2015-06-" + label + ":00", Q(g)) for i, (label, g) in enumerate(
            [("01T23:45", 50), ("02T00:00", 20), ("02T00:15", 100),
             ("02T00:45", 400), ("02T01:00", 2100), ("02T01:15", 500)])]
        current = dict(origins(rows, 900, self.support))
        changed = dict(origins(rows[:3] + [rows[3]._replace(G=Q(2000))], 900, self.support))
        self.assertEqual(current[2], changed[2])
        self.assertEqual(current[2].previous, 20)
        self.assertTrue(all(current[i].previous is None for i in (0, 1, 3, 5)))

    def test_profile_end_is_exclusive_and_preserves_exact_median(self):
        rows = [Row(i, f"2015-06-{i + 19}T12:00:00", Q(value))
                for i, value in enumerate((300, 301, 1900))]
        rows.append(Row(3, "2015-06-19T12:15:00", Q(500)))
        self.assertEqual(profile(rows, "2015-06-19", "2015-06-21", self.support, 2),
                         {"12:00:00": (Q(601, 2), 2)})

    def test_departure_and_slope_use_their_own_clock(self):
        origin = Origin("2015-06-21T10:00:00", Q(540), Q(450))
        clocks = {"09:45:00": (400, 10), "10:00:00": (500, 10), "10:15:00": (560, 10)}
        features = deviations(origin, clocks, 900)
        self.assertEqual(features, (560, 40, -10))
        self.assertEqual(prediction(origin, features, Q(1, 2), Q(1, 4), self.support), Q("577.5"))

    def test_fallback_and_support_clipping(self):
        origin = Origin("2015-06-21T10:00:00", Q(1400), Q(10))
        self.assertEqual(prediction(origin, None, 1, 0, self.support), 1400)
        self.assertEqual(raw_trend(origin, self.support), 2000)
        self.assertEqual(raw_trend(origin._replace(previous=None), self.support), 1400)
        self.assertEqual(prediction(origin, (50, -300, 0), 1, 0, self.support), 0)
