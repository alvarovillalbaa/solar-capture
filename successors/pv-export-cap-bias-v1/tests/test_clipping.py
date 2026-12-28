from fractions import Fraction as Q
import unittest

from clipping import accumulate, curve, histograms


def result(values, caps):
    sizes = (1, 6, 30, 90)
    counts = histograms(sizes)
    accumulate(counts, values, sizes)
    return curve(counts, sizes, caps)


class ClippingTests(unittest.TestCase):
    def test_nested_straddling_and_exact_maximizer(self):
        study = result([0] * 45 + [1000] * 45, [0, 1])
        expected = {"60": Q(1, 240), "300": Q(1, 48), "900": Q(1, 16)}
        for k, vals in study["maxima"].items():
            self.assertEqual(vals["maximum_Wh"], expected[k])
            self.assertEqual(vals["first_maximizing_cap_W"], Q(1, 2))
        self.assertEqual(study["native_uncapped_Wh"], Q(1, 8))

    def test_recorded_limit_inside_each_group(self):
        study = result([0, 2000] * 45, [0, 1, 2])
        self.assertEqual(study["at_caps"]["1"]["native_Wh"], Q(1, 8))
        self.assertEqual(study["at_caps"]["1"]["bias_Wh"], {"60": Q(1, 8), "300": Q(1, 8), "900": Q(1, 8)})
        self.assertEqual(study["at_caps"]["2"]["bias_Wh"], {"60": 0, "300": 0, "900": 0})

    def test_flat_power_has_zero_bias_at_every_cap(self):
        study = result([1433] * 90, [0, 1, 2, 3])
        for vals in study["maxima"].values():
            self.assertEqual((vals["maximum_Wh"], vals["first_maximizing_cap_W"]), (0, 0))
        self.assertEqual(study["at_caps"]["1"]["native_Wh"], Q(1, 4))
