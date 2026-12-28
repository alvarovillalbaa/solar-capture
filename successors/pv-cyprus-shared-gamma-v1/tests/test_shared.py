from fractions import Fraction as Q
import unittest

from run_shared import classify,split_budget


class SharedGammaTests(unittest.TestCase):
    def test_exact_threshold_sides(self):
        self.assertEqual(classify(21,25,20),"target_excluded")
        self.assertEqual(classify(19,20,20),"target_compatible")
        self.assertEqual(classify(20,21,20),"unresolved")

    def test_directed_leaf_cover_and_best_attained_value(self):
        plan={"gamma_range_per_K":["0","1"],"maximum_residual_bracket_width_W_m2":"1/4",
              "maximum_bisections":5,"maximum_depth":4,"target_residual_W_m2":"20"}

        def fit(a,b):
            return {"minimum_residual_W_m2":Q(21)+a-(b-a)}

        r=split_budget(plan,fit)
        self.assertEqual(r["residual_bracket_W_m2"],[Q(83,4),Q(21)])
        self.assertEqual(r["best_evaluated_gamma_per_K"],0)
        self.assertEqual([c["interval_per_K"] for c in r["closed_gamma_cover"]],
                         [[0,Q(1,4)],[Q(1,4),Q(1,2)],[Q(1,2),1]])
        self.assertEqual(r["status"],"target_excluded")


if __name__=="__main__":
    unittest.main()
