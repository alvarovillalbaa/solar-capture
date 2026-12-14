from collections import Counter
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from blend_audit import check_choices, check_curve, minimum_cap, rebuild
from blend_source import HERE, admit, inherited, partitions
from frontier import cap_for_mean, choices, efficient, maximum_curve, mean_curve, pooled, scores, value


class BlendTests(unittest.TestCase):
    def test_exact_tradeoff_and_ties(self):
        rows = [(Q(4),Q(-2)),(Q(0),Q(3)),(Q(0),Q(3))]
        mean,peak = mean_curve(rows),maximum_curve(rows)
        curve = efficient(mean,peak)
        self.assertEqual(curve,[(Q(12,5),Q(12,5)),(Q(4),Q(4,3))])
        minimum_cap(rows,Q(12,5))
        center, = check_curve([rows],curve,[Q(12,5)],Counter())
        check_choices(rows,curve,choices(rows,mean,peak),center)
        self.assertEqual(choices(rows,mean,peak)['minimax_at_steady_mae']['weight'],0)

    def test_same_worst_profile_with_intersecting_minimizers(self):
        rows = [(Q(5),Q(0)),(Q(1),Q(-2))]
        mean,peak = mean_curve(rows),maximum_curve(rows)
        self.assertEqual(efficient(mean,peak),[(Q(5),Q(5,2))])
        self.assertEqual(choices(rows,mean,peak)['mae_at_steady_worst']['weight'],Q(1,2))

    def test_aggregate_frontier_has_exact_inverse(self):
        a = [(Q(1),Q(5)),(Q(3),Q(1))]
        b = [(Q(2),Q(4)),(Q(5),Q(1))]
        joined = pooled([a,b],[1,3])
        self.assertEqual(joined,[(Q(2),Q(15,4)),(Q(3),Q(5,2)),(Q(5),Q(1))])
        cap = cap_for_mean(joined,Q(3))
        self.assertEqual(value(joined,cap),3)

    def test_degenerate_zero_error_and_duplicate_lines(self):
        rows = [(Q(0),Q(0)),(Q(0),Q(1)),(Q(0),Q(1))]
        peak = maximum_curve(rows)
        self.assertEqual(value(peak,Q(1,2)),scores(rows,Q(1,2))['maximum_K'])
        minimum_cap(rows,Q(0))

    def test_real_source_and_operational_tick_rebuild(self):
        protocol = inherited.load(HERE/'protocol.json')
        previous,study,links = admit(protocol,independent=True)
        training,test = inherited.chronological(links,protocol['folds'][0])
        s = study['folds'][0]['arms']['left_memory']
        train_rebuilt,_ = rebuild(training,test,s,'memory',previous)
        self.assertEqual(len(train_rebuilt),832)
        day,past,later = next(partitions(protocol))
        self.assertEqual((day,len(past),len(later)),([8,14],832,779))
