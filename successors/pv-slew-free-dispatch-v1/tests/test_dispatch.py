"""Checks of dual support bounds and exact export truncation."""

from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from audit_dispatch import dual_bound
from certificates import box, target_weight, upper_export


class CertificateTests(unittest.TestCase):
    ratings = (100,20,40,100,10,1)

    def test_dual_closure_bound_one_bin(self):
        raw = [50]
        self.assertEqual(box(raw,self.ratings),[(0,90),(10,10),(10,10)])
        self.assertEqual(upper_export(raw,self.ratings,Q(1,2),[0,0,10],10),50)
        self.assertEqual(dual_bound(raw,self.ratings,Q(1,2),[0,0,10],10),50)

    def test_nonzero_box_residual_is_included(self):
        self.assertEqual(upper_export([50],self.ratings,Q(1,2),[0,0,9],10),54)
        self.assertEqual(dual_bound([50],self.ratings,Q(1,2),[0,0,9],10),54)
        self.assertEqual(upper_export([50],self.ratings,Q(1,2),[0,0,0],10),90)

    def test_independent_dual_layout_for_ramp_and_stock(self):
        weights = [2,3,5,7,11,13,17,19]
        raw = [0,100]
        self.assertEqual(upper_export(raw,self.ratings,Q(81,100),weights,23),
                         dual_bound(raw,self.ratings,Q(81,100),weights,23))
        with self.assertRaises(ValueError):
            upper_export(raw,self.ratings,Q(81,100),[-1,*weights[1:]],23)

    def test_exact_target_mix(self):
        self.assertEqual(target_weight(1350,10,10,80),Q(14,25))
        self.assertEqual(target_weight(750,10,10,80),1)
