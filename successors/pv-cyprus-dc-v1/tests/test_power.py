from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from power import attribution, fit_scale, response


class PowerTests(unittest.TestCase):
    def test_piecewise_boundary_and_temperature_sign(self):
        gamma = Q("-0.0037")
        self.assertEqual(response(125, 25, gamma), Q(1, 8))
        self.assertEqual(response(50, 25, gamma), Q(1, 50))
        self.assertEqual(response(1000, 35, gamma), Q(".963"))
        with self.assertRaisesRegex(ValueError, "nonnegative irradiance"):
            response(-1, 25, gamma)

    def test_calibration_exact_slope(self):
        gamma = Q("-0.0037")
        points = [(Q(350), Q(29)), (Q(950), Q(60))]
        training = [(g, t, 1400 * response(g, t, gamma)) for g, t in points]
        self.assertEqual(fit_scale(training, gamma), 1400)

    def test_attribution_keeps_signs_and_full_residual(self):
        gamma = Q("-.004")
        solar, heat, remaining = attribution(1000, gamma, 500, 900, 35, 50, 795)
        self.assertEqual((solar, heat, remaining), (Q(-384), Q(54), Q(15)))
        self.assertEqual(solar + heat + remaining, Q(-315))


if __name__ == "__main__":
    unittest.main()
