from fractions import Fraction as Q
import unittest

from linear import cut_solve,maximize
from run_profile import reparameterize,row_slack,sample_constraints


class ProfileTests(unittest.TestCase):
    def test_simplex_dual_certificate(self):
        rows=[([1,0],4),([0,1],5),([2,1],9)]
        x,y=maximize(rows,[1,1])
        self.assertEqual(x,[2,5])
        self.assertEqual(y,[0,Q(1,2),Q(1,2)])

    def test_cut_generation_keeps_global_active_constraint(self):
        box=[("bias",[1,0],60),("radius",[0,1],140)]
        source=[("live",[-1,1],20),("lazy",[0,1],120)]
        x,y,_=cut_solve(box,source,[0,1],10)
        self.assertEqual(x,[60,80])
        self.assertEqual(y,{"bias":1,"live":1})

    def test_affine_shift_matches_original_constraint(self):
        row=("node",((1,Q(2)),(3,Q(-1))),Q(-3),Q(42))
        profile=[0,5,0,-3,0,0]
        _,c,r=reparameterize(row,[1,3],Q(50),Q(140))
        transformed=[55,47,130]
        self.assertEqual(r-sum(i*j for i,j in zip(c,transformed)),row_slack(row,profile,Q(10)))

    def test_no_bias_origin_in_trivial_episode(self):
        rows=sample_constraints("t",[Q(120)],[Q(100),Q(100)],[(Q(1),Q(1))],
             [[Q(1),Q(1)],[Q(1),Q(1)]],Q(10),Q(1))
        self.assertTrue(all(row_slack(a,[Q(0)],Q(0))>=0 for a in rows))


if __name__=="__main__":
    unittest.main()
