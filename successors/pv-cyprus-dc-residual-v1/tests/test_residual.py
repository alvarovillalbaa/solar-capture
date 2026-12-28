from fractions import Fraction as Q
import unittest

from residual import by_view, corrected, select, ticks


class ResidualTests(unittest.TestCase):
    def test_zero_weight_and_full_corrections(self):
        for family in ("additive", "relative_scale"):
            self.assertEqual(corrected(Q(60), Q(40), Q(30), family, Q(0)), 60)
        self.assertEqual(corrected(Q(60), Q(40), Q(30), "additive", Q(1)), 50)
        self.assertEqual(corrected(Q(60), Q(40), Q(30), "relative_scale", Q(1)), 45)
        with self.assertRaisesRegex(ValueError, "positive origin"):
            corrected(Q(60), Q(0), Q(30), "relative_scale", Q(1))

    def test_milliwatt_grid_ties_even_and_clipping(self):
        self.assertEqual(ticks(Q(1, 2000), 1000), 0)
        self.assertEqual(ticks(Q(3, 2000), 1000), 2)
        self.assertEqual(ticks(Q(5, 2000), 1000), 2)
        self.assertEqual(ticks(Q(-2), 1000), 0)

    def test_calibration_prefers_smaller_weight_then_first_family(self):
        rows = [("2015-06-21T12:15:00", Q(40), Q(40), {"profile": Q(60)}, Q(75))]
        trials, chosen = select(rows, ["additive", "relative_scale"], [Q(0), Q(1, 2), Q(1)], 1000)
        self.assertEqual(len(trials), 6)
        self.assertEqual(chosen, {"family": "additive", "weight": Q(0), "absolute_error_total_mW": 15000})

    def test_clamp_sign_and_daily_comparison(self):
        rows = [
            ("2015-07-01T12:15:00", Q(60), Q(2), {"profile": Q(20)}, Q(0)),
            ("2015-07-02T12:15:00", Q(60), Q(2), {"profile": Q(20)}, Q(20)),
            ("2015-07-03T12:15:00", Q(20), Q(20), {"profile": Q(20)}, Q(20)),
        ]
        report, tape = by_view(rows, "profile", {"family": "additive", "weight": Q(1)}, 1000)
        self.assertEqual(report["daily_selected_vs"]["absolute"], {"better": 1, "equal": 1, "worse": 1})
        self.assertEqual(report["negative_powers_clamped"]["selected"], 2)
        self.assertEqual(report["arms"]["selected"]["bias_W"], Q(-20, 3))
        self.assertEqual([row[1]["selected"] for row in tape], [0, -20000, 0])
