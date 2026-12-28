from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from timing_audit import check_decomposition, check_metrics
from timing_metrics import decomposition, measures
from timing_source import HERE, inherited, source


class ForcingTimingTests(unittest.TestCase):
    def test_exact_minima_and_active_slope_proofs(self):
        rows = [(Q(-1),Q(4)),(Q(2),Q(-2)),(Q(0),Q(0))]
        data = measures(rows)
        self.assertEqual(data['minimum_MAE_K']['weight'],Q(1,4))
        self.assertEqual(data['minimum_maximum_K']['weight'],Q(1,2))
        check_metrics(rows,data)

    def test_earliest_weight_on_flat_minimum(self):
        rows = [(Q(-1),Q(2)),(Q(1),Q(0))]
        data = measures(rows)
        self.assertEqual(data['minimum_maximum_K']['weight'],Q(0))
        check_metrics(rows,data)
        data['minimum_maximum_K'] = data['midpoint']
        with self.assertRaisesRegex(ValueError,'earliest minimum'):
            check_metrics(rows,data)

    def test_crossed_effects_sum_to_diagonal_gain(self):
        values = {'left_memory':measures([(Q(5),Q(-2))]),
                  'right_memory':measures([(Q(6),Q(-5))])}
        report = decomposition(values,['memory'])
        self.assertEqual(report['memory']['MAE_K']['timing_contribution'],Q(7,2))
        self.assertEqual(report['memory']['MAE_K']['calibration_contribution'],Q(1,2))
        check_decomposition(values,report,['memory'])

    def test_source_alignment_and_all_original_links(self):
        protocol = inherited.load(HERE/'protocol.json')
        _,study,links = source(protocol)
        self.assertEqual(len(links),3073)
        self.assertEqual(len(study['folds']),3)
        self.assertEqual(sum(len(f['test_edge_ids']) for f in study['folds']),2241)
