from collections import Counter
from fractions import Fraction as Q
from itertools import product
import unittest

from audit_summary import independent_summaries
from summaries import extremes, summaries


def clipped(counts, cap):
    return sum(n * min(p, cap) for p, n in counts.items())


class SummaryTests(unittest.TestCase):
    def test_box_extrema_are_milligrid_attainable(self):
        for total in range(13):
            possible = [x for x in product(range(4), repeat=4) if sum(x) == total]
            low, high = extremes(4, total, 0, 3)
            for cap in (Q(1, 2), Q(3, 2), Q(5, 2)):
                bound = [sum(min(i, cap) for i in row) for row in possible]
                self.assertEqual((clipped(low, cap), clipped(high, cap)), (min(bound), max(bound)))

    def test_attained_extrema_retain_both_endpoints(self):
        block = (0, 1, 3, 4)
        data = list(summaries(block, 6, []))
        self.assertEqual(data[1], ("attained_extrema", (Counter({0: 2, 4: 2}), Counter({0: 1, 2: 2, 4: 1})), 0))

    def test_histogram_membership_refines_box(self):
        block = (0, 600, 1200, 1800, 2400, 3400, 5100)
        widths = [2000, 1000]
        data = list(summaries(block, 6000, widths))
        self.assertEqual(data, list(independent_summaries(block, 6000, widths)))
        for cap in (999, 1999, 2450, 2700, 3400, 6000):
            clipped_native = clipped(Counter(block), cap)
            minima = [clipped(pair[0], cap) for _, pair, _ in data] + [clipped_native]
            maxima = [clipped(pair[1], cap) for _, pair, _ in data] + [clipped_native]
            self.assertEqual(minima, sorted(minima))
            self.assertEqual(maxima, sorted(maxima, reverse=True))

    def test_no_residual_bins_are_needed_for_a_constant_window(self):
        card = list(summaries([800] * 5, 4620, [1000]))
        self.assertEqual(card[-1], ("bands_1", (Counter({800: 5}), Counter({800: 5})), 0))


if __name__ == "__main__":
    unittest.main()
