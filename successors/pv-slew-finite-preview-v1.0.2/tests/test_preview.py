from itertools import product
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run_preview import decisions, forecast_paths, reconcile
from audit_preview import audit_paths


class PreviewTests(unittest.TestCase):
    def test_each_emitted_decision_reads_only_its_window(self):
        for horizon in (0, 1, 3, 5):
            fetched = []

            def availability():
                for power in (3, 2, 0, 3, 3, 1):
                    fetched.append(power)
                    yield power

            for i, _ in enumerate(decisions(availability(), 6, 1, horizon)):
                self.assertEqual(len(fetched), min(6, i + horizon + 1))

    def test_greatest_path_matches_exhaustive_feasible_small_paths(self):
        tapes = list(product(range(3), repeat=4))
        for availability, horizon in product(tapes, range(4)):
            bounds = []
            for i in range(len(availability)):
                end = min(i + horizon + 1, len(availability))
                candidates = [availability[j] + j - i for j in range(i, end)]
                if end < len(availability):
                    candidates.append(end - i)
                bounds.append(min(candidates))
            down, sym = zip(*decisions(availability, len(availability), 1, horizon), strict=True)
            for path, symmetric in ((down, False), (sym, True)):
                feasible = [
                    x for x in tapes
                    if all(power <= bound for power, bound in zip(x, bounds, strict=True))
                    and all(a - b <= 1 and (not symmetric or b - a <= 1) for a, b in zip(x, x[1:]))
                ]
                self.assertIn(path, feasible)
                self.assertEqual(path, tuple(map(max, zip(*feasible, strict=True))))

    def test_universal_bound_is_tight_and_run_end_drops_hidden_cap(self):
        powers = [2100] * 40
        self.assertEqual(next(decisions(powers, len(powers), 70, 28)), (2030, 2030))
        self.assertEqual(list(decisions(powers, len(powers), 70, 29)), [(2100, 2100)] * 40)
        self.assertEqual(list(decisions([2100, 2100], 2, 70, 0)), [(70, 70), (2100, 140)])

    def test_independent_paths_and_versioned_capture_reconciliation(self):
        tape = (8, 8, 5, 1, 0, 8, 8, 8)
        self.assertEqual(list(forecast_paths(tape, 2, 3)), list(audit_paths(tape, 2, 3)))
        first = {"study": "first", "freeze_sha256": "old", "summary": {"1": 2, "29": 98}}
        corrected = {"study": "corrected", "freeze_sha256": "new", "summary": {1: 2, 29: 98}}
        reconcile(corrected, first)
        with self.assertRaisesRegex(ValueError, "identical first capture"):
            reconcile({**corrected, "summary": {1: 3, 29: 97}}, first)
