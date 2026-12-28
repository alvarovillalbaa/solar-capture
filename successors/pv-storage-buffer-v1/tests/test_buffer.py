from fractions import Fraction as Q
import unittest

from check import polygon_energy, verify_buffer
from energy import bounds, prefix_buffer
from observations import Link, runs


class BufferTests(unittest.TestCase):
    def test_ramp_energy_with_nonnegative_floor(self):
        self.assertEqual(bounds(0, 2, 2, Q(2)), (Q(1, 3600), Q(7, 7200)))
        for i, upper in enumerate((False, True)):
            self.assertEqual(bounds(0, 2, 2, Q(2))[i], polygon_energy(0, 2, 2, Q(2), upper))

    def test_minimal_ramp_and_stationary_cases(self):
        self.assertEqual(bounds(0, 2, 2, 1), (Q(1, 1800), Q(1, 1800)))
        self.assertEqual(bounds(5, 5, 300, 0), (Q(5, 12), Q(5, 12)))
        with self.assertRaises(ValueError):
            bounds(0, 2, 2, Q(1, 2))

    def test_shared_initial_stock_must_cover_different_extreme_paths(self):
        schedule = [3, 3]
        paths = ([1, 5], [5, 7])
        cap = prefix_buffer(schedule, *paths)
        self.assertEqual(cap, {"capacity_Wh": Q(8), "initial_Wh": Q(2), "lower_binding_knot": 1,
                               "upper_binding_knot": 2, "terminal_stock_limits_Wh": [Q(2), Q(8)]})
        verify_buffer(schedule, paths, cap)
        with self.assertRaises(ValueError):
            verify_buffer(schedule, paths, {**cap, "capacity_Wh": Q(799, 100)})

    def test_gap_breaks_stock_continuity(self):
        record = [Link(2, "a", "b", 1, 2, ()), Link(3, "b", "c", 2, 3, ()),
                  Link(6, "f", "g", 7, 8, ())]
        self.assertEqual([[link.edge for link in group] for group in runs(record)], [[2, 3], [6]])


if __name__ == "__main__":
    unittest.main()
