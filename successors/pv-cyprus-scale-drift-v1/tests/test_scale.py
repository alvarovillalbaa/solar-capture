from fractions import Fraction as Q
import unittest

from audit import audited_ratio
from scale import critical_drift, daily_box, factor, light, meaning, scale_ratio, supported


class RatioTests(unittest.TestCase):
    def setUp(self):
        self.widths = (Q(10),Q(20),Q(1))
        self.gamma = (Q("-0.0037"),)

    def test_shared_gain_ratio_has_attainable_extremes(self):
        actual = factor(Q(100),Q(120),Q(10),Q(0),lambda x:x)
        self.assertEqual(actual,(Q(13,11),Q(11,9)))

    def test_diagonal_crosses_irradiance_join(self):
        self.assertEqual(light(Q(125)),Q(1,8))
        a,b = (Q(100),Q(120),Q(25)),(Q(110),Q(130),Q(40))
        gammas = (Q("-0.006"),Q("-0.002"))
        for drift in (Q(0),Q(1,4),Q(1,2),Q(1)):
            actual = scale_ratio(a,b,self.widths,drift,gammas)
            self.assertEqual(actual,audited_ratio(a,b,self.widths,drift,gammas))

    def test_critical_drift_retains_incompatible_neighbor(self):
        def ratio(r):
            return factor(Q(100),Q(110),Q(10),r,lambda x:x)
        self.assertEqual(critical_drift(ratio(Q(0)),ratio(Q(1)),ratio,64),[31,32])
        self.assertEqual(critical_drift((Q(1),Q(2)),(Q(0),Q(3)),ratio,64),[0,0])
        self.assertIsNone(critical_drift((Q(2),Q(4)),(Q(2),Q(5)),ratio,64))

    def test_daily_box_and_nonpositive_support(self):
        box = daily_box((Q(100),Q(200),Q(25)),self.widths,(Q(0),))
        self.assertEqual(box,(Q(4500,11),Q(5500,9)))
        a,b = (Q(10),Q(200),Q(25)),(Q(100),Q(200),Q(25))
        self.assertFalse(supported(a,b,self.widths,self.gamma))

    def test_boundary_equal_to_material_change_is_unresolved(self):
        self.assertEqual(meaning((Q(21,20),Q(30,20)),Q(1,20)),"unresolved")
        self.assertEqual(meaning((Q(22,20),Q(30,20)),Q(1,20)),"increase")


if __name__=="__main__":
    unittest.main()
