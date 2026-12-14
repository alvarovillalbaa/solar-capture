"""Check exact cone fits, coarse units and separation at missing windows."""

from pathlib import Path
from random import Random
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_slew import cones
from slew import aggregate, greatest, runs


class SlewTests(unittest.TestCase):
    def test_falling_slew_needs_early_curtailment(self):
        self.assertEqual(greatest((0, 20, 20, 0), 5), ([0, 5, 10, 0], [0, 5, 5, 0]))
        self.assertEqual(greatest((10,), 0), ([10], [10]))

    def test_gaps_split_without_coupling_boundaries(self):
        quarters = [(1, 2), (3, 4), None, (5, 6), None, (7, 8)]
        self.assertEqual(list(runs(quarters)), [(0, (1, 2, 3, 4)), (3, (5, 6)), (5, (7, 8))])

    def test_native_path_and_audit_agree_with_all_pointwise_cones(self):
        rng = Random(28)
        for _ in range(100):
            power = tuple(rng.randrange(21) for _ in range(rng.randrange(1, 30)))
            step = rng.randrange(7)
            up, symmetric = greatest(power, step)
            self.assertEqual(up, [min(a + step * (i - j) for j, a in enumerate(power[:i + 1]))
                                  for i in range(len(power))])
            self.assertEqual(symmetric, [min(a + step * abs(i - j) for j, a in enumerate(power))
                                         for i in range(len(power))])
            self.assertEqual(cones(power, step), (up, symmetric))

    def test_averaging_fine_path_conserves_energy_and_preserves_slew(self):
        power = (0, 60, 22, 100, 9, 12, 13, 75, 2)
        width, step = 3, 7
        fine, bounded = greatest(power, step)
        ceiling = aggregate(power, width)
        up, symmetric = greatest(ceiling, step * width * width)
        self.assertEqual(sum(ceiling), sum(power))
        for native, coarse in ((fine, up), (bounded, symmetric)):
            avg = aggregate(native, width)
            self.assertTrue(all(a <= b for a, b in zip(avg, coarse, strict=True)))
            self.assertEqual(sum(avg), sum(native))
