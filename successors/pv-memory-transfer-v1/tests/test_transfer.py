"""Exercise the ordered extension and no-reset-within-run recurrence."""

from collections import namedtuple
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from forecast import extend, predict
from scoring import error_bounds
from verify import scan_band, trajectory

Sample = namedtuple('Sample','point current previous')
Row = namedtuple('Row','source_row air backside')


class Transfer(unittest.TestCase):
    def test_ordered_extension_covers_equal_and_outside_training_points(self):
        train = [Sample((0,0),Q(2),Q(0)), Sample((2,2),Q(4),Q(0))]
        points = [(0,0),(1,1),(3,3),(-1,-1)]
        result = extend(train,points,Q(0),Q(1))
        self.assertEqual(result,(Q(5),1,[(Q(1),Q(3)),(Q(1),Q(5)),(Q(3),Q(5)),(Q(0),Q(3))]))
        self.assertEqual(result,scan_band([(r.point,r.current) for r in train],points,Q(1)))

    def test_only_beginning_weather_and_one_measured_start_in_a_run(self):
        a,b,c = Row(1,0,Q(8)),Row(2,10,Q(90)),Row(3,20,Q(100))
        d,e = Row(5,2,Q(4)),Row(6,99,Q(9))
        links = [(a,b),(b,c),(d,e)]
        bands = [(Q(0),Q(0))]*3
        r = predict(links,'left',Q(1,2),bands,256)
        self.assertEqual([v[1] for v in r],[4*256,7*256,3*256])
        self.assertEqual(trajectory(links,'left',Q(1,2),bands,r,256),2)
        r[0][1] += 1
        with self.assertRaisesRegex(ValueError,'exact trajectory'):
            trajectory(links,'left',Q(1,2),bands,r,256)

    def test_numeric_error_interval_spanning_zero(self):
        self.assertEqual(error_bounds(Q(11),Q(9),Q(12)),(0,2))


if __name__ == '__main__':
    unittest.main()
