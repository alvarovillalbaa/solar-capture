from itertools import product
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run_persistence import descent_labels, dispatch, fit
from audit_persistence import affine_descent, cdf_margins, projected_path


class CausalPersistenceTests(unittest.TestCase):
    def test_request_survives_unknown_current_and_logs_downward_violation(self):
        prefix = (100, 100, 100)
        falling = list(dispatch((*prefix, 0, 100, 100), 0, 25))
        constant = list(dispatch((*prefix, 100, 100, 100), 0, 25))
        self.assertEqual(falling[3], (100, 75, 0, 25))
        self.assertEqual(constant[3], (100, 75, 75, 25))
        self.assertEqual(falling[4], (0, 0, 0, 0))
        self.assertEqual(falling[5], (100, 25, 25, 0))

    def test_unavailable_generation_can_clip_a_request_without_a_violation(self):
        self.assertEqual(list(dispatch((20, 1, 0), 0, 10)), [(0, 0, 0, 0), (20, 10, 1, 0), (1, 1, 0, 0)])
        self.assertEqual(list(dispatch((100, 100, 0), None, 10)), [(0, 0, 0, 0)] * 3)

    def test_descent_proof_and_independent_requests_on_small_tapes(self):
        for available in product((0, 2, 4), repeat=5):
            step = 1
            explicit = [min(available[j] + step * (j - i) for j in range(i, len(available)))
                        for i in range(len(available))]
            self.assertEqual(descent_labels(available, step), explicit)
            self.assertEqual(affine_descent(available, step), explicit)
            for margin in (None, 0, 1, 4):
                paths = list(dispatch(available, margin, step))
                self.assertEqual(paths, list(projected_path(available, margin, step)))
                if all(target <= label for (target, _, _, _), label in zip(paths, explicit, strict=True)):
                    self.assertTrue(all(actual == request and actual >= floor
                                        for _, request, actual, floor in paths))

    def test_fit_counts_only_positive_lag_and_uses_integer_ranks(self):
        available = (0, 10, 9, 5, 0, 10, 10, 9)
        down = descent_labels(available, 2)
        tapes = [("2023-06-01", 0, available, down, 0)]
        ranks = [500, 950, 1000]
        margins, sizes = fit(tapes, ranks)
        self.assertEqual((margins, sizes), cdf_margins(tapes, ranks))
        self.assertEqual(sizes, {"one_step": 5, "descent": 5})
        self.assertEqual(margins["one_step/500"], 1)
        self.assertEqual(margins["one_step/950"], 5)
        self.assertEqual(margins["descent/1000"], 7)
