from fractions import Fraction as F
import importlib.util
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import model
import source


class Controls(unittest.TestCase):
    def test_zero_irradiance(self):
        self.assertEqual(model.predict(F(20), F(0), F(4), F(25), F(6)), 20)

    def test_literal_formula(self):
        self.assertEqual(model.predict(F(20), F(800), F(1), F(25), F(5)), F(140, 3))

    def test_wind_reduces_positive_rise(self):
        self.assertLess(model.predict(F(20), F(800), F(2), F(25), F(5)), model.predict(F(20), F(800), F(1), F(25), F(5)))

    def test_bad_wind_refused(self):
        with self.assertRaises(AssertionError):
            model.predict(F(20), F(800), F(-1), F(25), F(5))

    def test_negative_irradiance_refused(self):
        with self.assertRaises(AssertionError):
            model.predict(F(20), F(-1), F(1), F(25), F(5))

    def test_missing_is_not_zero(self):
        self.assertIsNone(source.number('NaN'))
        self.assertEqual(source.number('0'), 0)

    def test_nonfinite_refused(self):
        for value in ['inf', '-Infinity', 'NULL']:
            with self.assertRaises(ValueError):
                source.number(value)

    def test_decimal_exact(self):
        self.assertEqual(source.number('0.1'), F(1, 10))

    def sample(self, g, w):
        return {'Gpoa': F(g), 'WIND_SPEED': F(w), 'AIR_TEMP': F(0)}

    def test_constant_wind_commutes(self):
        self.assertEqual(model.group([self.sample(0, 1), self.sample(100, 1)], F(1), F(1))['aggregation_delta'], 0)

    def test_constant_irradiance_positive_Jensen(self):
        self.assertGreater(model.group([self.sample(100, 0), self.sample(100, 1)], F(1), F(1))['aggregation_delta'], 0)

    def test_covariance_can_reverse_sign(self):
        self.assertLess(model.group([self.sample(0, 0), self.sample(100, 1)], F(1), F(1))['aggregation_delta'], 0)

    def test_no_wind_coefficient_commutes(self):
        self.assertEqual(model.group([self.sample(0, 0), self.sample(100, 1)], F(1), F(0))['aggregation_delta'], 0)

    def test_single_point_group_commutes(self):
        self.assertEqual(model.group([self.sample(100, 1)], F(1), F(1))['aggregation_delta'], 0)

    def test_negative_dyadic_rounding(self):
        a, b = map(F, model.mean_box([F(-1, 3)], bits=2))
        self.assertLessEqual(a, F(-1, 3))
        self.assertGreaterEqual(b, F(-1, 3))

    def test_exact_dyadic_value(self):
        self.assertEqual(model.mean_box([F(1, 2)], bits=2), ['1/2', '1/2'])

    def test_root_box(self):
        a, b = map(F, model.sqrt_box(F(2)))
        self.assertLessEqual(a*a, 2)
        self.assertGreaterEqual(b*b, 2)


if __name__ == '__main__':
    unittest.main()
