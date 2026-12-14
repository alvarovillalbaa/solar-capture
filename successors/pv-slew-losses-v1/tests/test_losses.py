"""Fixtures for irreversible losses, terminal closure and capacity bounds."""

from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from audit_losses import backward
from losses import bracket, discharge_bound, lower_loss


class LossTests(unittest.TestCase):
    def test_terminal_efficiency_restricts_fraction(self):
        self.assertEqual(bracket([0,80],[40,40],1,100,40,100,40,Q(1,2),0),[50,51])

    def test_opening_stock_can_bind_at_unity_efficiency(self):
        self.assertEqual(bracket([0,80],[40,40],1,100,40,100,20,Q(1),0),[50,51])

    def test_backward_realizes_and_rejects_the_two_endpoints(self):
        ratings = (100,20,40,100,40,1)
        self.assertEqual(backward([0,20],[40,40],[0,100],50,100,1,ratings,Q(1,2),True),Q(20,360000))
        self.assertIsNone(backward([0,20],[40,40],[0,100],51,100,1,ratings,Q(1,2)))

    def test_disjoint_ramp_lower_bound_and_headroom(self):
        self.assertEqual(discharge_bound([0,100],[0,20],100,40,20),(40,80,[[0,1]]))
        self.assertEqual(lower_loss(40,80,0,"81/100"),Q(1520,181*360000))
        self.assertEqual(lower_loss(40,80,10,"81/100"),0)
