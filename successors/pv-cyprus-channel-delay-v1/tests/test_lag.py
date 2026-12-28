from fractions import Fraction as Q
import unittest

from audit import checked_regions
from lag import common, compatibility, score, shifted, simultaneous


class LagTests(unittest.TestCase):
    def test_shifted_linear_support(self):
        values = tuple(map(Q,(200,300,500,900)))
        self.assertEqual(shifted(values,Q(-450),900),(250,400))
        self.assertEqual(shifted(values,Q(450),900),(400,700))
        self.assertEqual(shifted(values,Q(900),900),(500,900))

    def test_symmetric_change_scoring(self):
        g,t,p = tuple(map(Q,(90,100,110,120))),(Q(25),Q(25)),((Q(100),Q(50)),(Q(110),Q(55)))
        self.assertEqual(score(g,t,p,0,900,Q(0),10000),(0,0))
        self.assertEqual(score(g,t,p,-900,900,Q(0),10000),(101,101))

    def test_isolated_solutions_and_common_intersection(self):
        inputs = tuple(map(Q,(100,200,100,200))),(Q(25),Q(25)),((Q(100),Q(100)),(Q(100),Q(100)))
        params = (Q(0),Q(0),Q(0)),(Q(0),Q(0)),Q(0),900
        regions = compatibility(*inputs,*params)
        self.assertEqual(regions,[(-450,-450),(450,450)])
        self.assertEqual(checked_regions(inputs,*params),regions)
        self.assertEqual(common([regions,[(Q(0),Q(900))]],900),[(450,450)])
        self.assertEqual(simultaneous([regions,[(Q(0),Q(900))]],900),(2,450))

    def test_two_power_channels_must_allow_same_optical_ratio(self):
        inputs = tuple(map(Q,(200,200,200,200))),(Q(25),Q(25)),((Q(100),Q(100)),(Q(100),Q(200)))
        params = (Q(0),Q(0),Q(0)),(Q(0),Q(0)),Q(1,20),900
        self.assertEqual(compatibility(*inputs,*params),[])
        self.assertEqual(checked_regions(inputs,*params),[])

    def test_nuisance_intervals_match_outer_control(self):
        inputs = tuple(map(Q,(200,150,80,130))),(Q(20),Q(35)),((Q(150),Q(151)),(Q(120),Q(118)))
        params = (Q(10),Q(20),Q(1)),(Q("-0.006"),Q("-0.002")),Q(1,20),900
        self.assertEqual(compatibility(*inputs,*params),checked_regions(inputs,*params))


if __name__=="__main__":
    unittest.main()
