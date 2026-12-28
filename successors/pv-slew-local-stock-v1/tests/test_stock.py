"""Check the reflection, two stock cuts and exact closing shift."""

from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from local_stock import closing_offset, contrast_cut, guide, schedule


class LocalStockTests(unittest.TestCase):
    def test_reflection_keeps_mass(self):
        self.assertEqual(guide([0,100],1),[100,300])
        self.assertEqual(sum(guide([0,2,4,3,20,1],3)),12*30)

    def test_closure_uses_rational_shift(self):
        self.assertEqual(closing_offset([0,0],[0,0],[2,9],3),Q(3,2))
        self.assertEqual(closing_offset([7,1],[4,0],[4,0],4),0)

    def test_adjacent_contrast_and_witness_when_converter_binds(self):
        self.assertEqual(contrast_cut([0,100],20,100),(Q(80,720000),[1,1]))
        self.assertEqual(schedule([0,100],[0,20],[80,100],100,Q(40),1),(0,[-Q(40,360000),0]))
