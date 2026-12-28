"""Hand-checkable converter-power and stock cases."""

from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from converter import solve, threshold


class ConverterTests(unittest.TestCase):
    def test_pointwise_cut_binds_for_two_bins(self):
        d = solve([0,100], [0,20], [80,100], 100, 1)
        self.assertEqual(d["converter_W"], Q(40,1000))
        self.assertEqual(d["relative_stock_Wh"], [-Q(40,360000),0])
        self.assertEqual(d["capacity_lower_Wh_at_run_power"], Q(40,360000))

    def test_lower_energy_cut_binds_for_constant_export(self):
        d = solve([0,100,0], [0,0,0], [100,100,100], 100, 1)
        self.assertEqual(d["converter_W"], Q(200,3000))
        self.assertEqual(d["converter_W"], d["lower_cuts_W"]["lower_energy"])
        self.assertEqual(d["relative_stock_Wh"], [-Q(100,1080000),Q(100,1080000)])

    def test_upper_energy_cut_can_bind_instead(self):
        d = solve([100,0,100], [0,0,0], [100,100,100], 100, 1)
        self.assertEqual(d["converter_W"], Q(200,3000))
        self.assertEqual(d["converter_W"], d["lower_cuts_W"]["upper_energy"])

    def test_flat_and_capped_energy_thresholds(self):
        self.assertEqual(threshold([7,1], 0), 7)
        self.assertEqual(threshold([7,1], 8), 0)
        self.assertEqual(threshold([7,1], 5), 2)
        self.assertEqual(threshold([3,2], 2), Q(3,2))
        self.assertEqual(solve([10,10],[10,10],[10,10],10,1)["converter_W"], 0)
