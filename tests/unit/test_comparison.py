"""T2 invented annual units; uncertainty and exclusion behavior."""

from copy import deepcopy
import unittest

from solar_capture import compare
from solar_capture.comparison import interval
from test_model import constant, P


class ComparisonTests(unittest.TestCase):
    def annual(self, site):
        s, d = constant()
        s["site_id"] = site; s["scenario_id"] = site
        template = s["rows"][0]; s["rows"] = []
        from datetime import datetime, timedelta, timezone
        for day in range(365):
            r = deepcopy(template); r["duration_s"] = 86400
            r["start"] = (datetime(2021, 1, 1, tzinfo=timezone.utc) + timedelta(days=day)).isoformat()
            s["rows"].append(r)
        return s, d

    def test_identical_arm_has_exact_null_interval(self):
        a, d = self.annual("a"); b, _ = self.annual("b")
        duplicate = deepcopy(d); duplicate["design_id"] = "same"
        r = compare([a, b], [d, duplicate], P)
        effect = r["effects"][1]
        self.assertEqual(effect["site_count"], 2)
        self.assertEqual(effect["site_bootstrap_95"], [0., 0.])
        self.assertEqual(effect["mean_site_delta_kWh_m2"], 0)

    def test_one_missing_pair_blocks_primary_effect(self):
        a, d = self.annual("a"); b, _ = self.annual("b")
        b["rows"][0].update(weather=None, quality="missing")
        r = compare([a, b], [d], P)
        self.assertEqual(r["effects"][0]["paired_count"], 1)
        self.assertEqual(r["effects"][0]["status"], "not_reported")
        self.assertIsNone(r["effects"][0]["mean_site_delta_kWh_m2"])

    def test_cell_out_of_domain_is_retained_failure(self):
        s, d = self.annual("a")
        for r in s["rows"]:
            r["weather"]["air_C"] = 65
        d.update(h0_W_m2K=10, gamma_per_K=-.009, absorptance=1)
        r = compare([s], [d], P)
        self.assertEqual(r["rows"][0]["status"], "failed")
        self.assertEqual(r["effects"][0]["scheduled_count"], 1)
        self.assertEqual(r["effects"][0]["valid_count"], 0)

    def test_site_bootstrap_does_not_invent_replication(self):
        self.assertIsNone(interval([10], 0, 100))
        self.assertEqual(interval([0, 0], 0, 100), [0, 0])
