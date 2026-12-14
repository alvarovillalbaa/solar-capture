from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from linked_thermal import clip, linked_minimum, path_fits


class LinkedThermalTests(unittest.TestCase):
    def test_linear_restrictions_include_exact_boundary(self):
        self.assertEqual(clip(Q(-1), Q(1), Q(2), Q(1)), (Q(-1), Q(-1, 2)))
        self.assertEqual(clip(Q(-1), Q(1), Q(-2), Q(1)), (Q(1, 2), Q(1)))
        self.assertIsNone(clip(Q(-1), Q(1), Q(0), Q(1)))

    def test_minimum_uses_transfer_crossing_instead_of_box_endpoints(self):
        controls = (1, Q(2), Q(100), Q(100))
        other = (2, Q(1, 2), Q(100), Q(100))
        optimum = linked_minimum((Q(-1, 10), Q(0)), Q(0), Q(1), controls, other, Q(100, 18))
        self.assertEqual(optimum, (Q(-100, 39), Q(-1, 20)))

    def test_shared_source_checks_clipped_receivers_and_empty_corridor(self):
        controls = (1, Q(2), Q(100), Q(100))
        other = (2, Q(2), Q(100), Q(100))
        domain = Q(-1, 10), Q(0)
        self.assertEqual(linked_minimum(domain, Q(1, 40), Q(1), controls, other, Q(100)), (Q(100, 9), Q(0)))
        self.assertIsNone(linked_minimum(domain, Q(0), Q(1), controls, other, Q(-1)))

    def test_existing_path_must_fit_both_channels_after_profile_change(self):
        record = ([Q(100)] * 2, [Q(1)] * 2, [Q(1)] * 2,
                  [[Q(1), Q(1), Q(1, 2), Q(10, 9)], [Q(1), Q(1), Q(1, 2), Q(1)],
                   [Q(1, 2), Q(1, 2), Q(1), Q(1)], [Q(1, 2), Q(1, 2), Q(1), Q(1)]])
        self.assertTrue(path_fits(record, [Q(0), Q(0)], Q(0), Q(1), [Q(-1, 10), Q(0)]))
        self.assertFalse(path_fits(record, [Q(1), Q(0)], Q(0), Q(1), [Q(-1, 10), Q(0)]))
