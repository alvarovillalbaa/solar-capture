from fractions import Fraction as Q
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bridge import compose, direct
from run import available_links, day_links


class BridgeTests(unittest.TestCase):
    def test_exact_held_weather_composition(self):
        for rho in (Q(0), Q(4, 7), Q(15, 16)):
            state, air, rise = Q("91/3"), Q("47/2"), Q("11/7")
            merged, factor = compose(rho, 3)
            predicted = state
            for _ in range(3):
                predicted = direct(predicted, air, rho, rise)
            self.assertEqual(predicted, direct(state, air, merged, rise * factor))
            self.assertEqual(rise * factor / (1 - merged), rise / (1 - rho))

    def test_resets_at_day_or_missing_endpoint(self):
        rows = [
            SimpleNamespace(label="2015-07-01T23:45:00", reasons=()),
            SimpleNamespace(label="2015-07-02T00:00:00", reasons=()),
            SimpleNamespace(label="2015-07-02T00:15:00", reasons=("missing/Gpoa",)),
            SimpleNamespace(label="2015-07-02T00:30:00", reasons=()),
            SimpleNamespace(label="2015-07-02T00:45:00", reasons=()),
        ]
        links, tally = day_links(rows, 900)
        self.assertEqual(links, [(rows[-2], rows[-1])])
        self.assertEqual(tally, {"day_boundary": 1, "rejected_endpoint": 2, "scored": 1})

    def test_recursion_never_receives_query_or_later_module_values(self):
        from collections import namedtuple
        Row = namedtuple("Row", "source_row label G wind air backside reasons")
        a, b, c = (Row(i, str(i), Q(20), Q(1), Q(23), Q(27), ()) for i in range(3))
        roles = list(available_links([(a, b), (b, c)], Row))
        self.assertEqual(roles[0][0].backside, Q(27))
        self.assertIsNone(roles[1][0].backside)
        self.assertTrue(all(r.backside is None and r.air is None for _, r in roles))


if __name__ == "__main__":
    unittest.main()
