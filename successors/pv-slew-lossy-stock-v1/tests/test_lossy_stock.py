import sys
import unittest
from fractions import Fraction as Q
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from run_lossy_stock import charger, increments, prefix_bounds
from audit_lossy_stock import close, cuts


class LossyStockTests(unittest.TestCase):
    def test_exact_charge_breakpoint_with_efficiency(self):
        self.assertEqual(charger([-750,500,2000],1,Q(1,2)), Q(1))
        path,_ = increments([-750,500,2000],1,Q(1,2),Q(1))
        self.assertEqual(sum(path),0)

    def test_shared_initial_stock_requires_joint_envelope(self):
        before,after = [-7,7],[6,-6]
        one,i = prefix_bounds(before)
        two,j = prefix_bounds(after)
        self.assertEqual(cuts(before,i),one)
        self.assertEqual(cuts(after,j),two)
        a = max(one[0],two[0])
        capacity = max(a+max(one[1],two[1]),one[2],two[2])
        self.assertEqual(capacity,13)
        for path in (before,after):
            close(path,1,Q(a),Q(capacity))

    def test_cyclic_drawdown_can_bind_independently_of_opening(self):
        path = [10,-8,3]
        values,indices = prefix_bounds(path)
        self.assertEqual(values,(0,5,8,5))
        self.assertEqual(cuts(path,indices),values)
        close(path,1,Q(0),Q(8))


if __name__=="__main__":
    unittest.main()
