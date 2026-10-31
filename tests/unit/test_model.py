"""T2 invented inputs: analytic physics/accounting invariants and failure paths."""

from copy import deepcopy
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import json
from pathlib import Path
import tempfile
import unittest

from solar_capture import compare, simulate
from solar_capture.cli import load, main
from solar_capture.fixtures import design, scenario
from solar_capture.model import irradiance, power_at_temperature, validate_design, validate_scenario


def constant(hours=1, irradiance_W_m2=1000):
    s = scenario(days=1); s["rows"] = s["rows"][:hours]
    for row in s["rows"]:
        row.update(soiling=0, shading=0, albedo=0)
        row["weather"] = {"dni": irradiance_W_m2, "dhi": 0., "ghi": irradiance_W_m2,
                          "air_C": 25., "wind_m_s": 0., "zenith_deg": 0., "azimuth_deg": 180.}
    d = design(); d.update(tilt_deg=0., diffuse_factor=1., dc_loss=0., inverter_efficiency=1., inverter_W=1e5)
    return s, d


P = {"baseline_id": "baseline", "max_mass_kg_m2": 15., "bootstrap_seed": 9, "bootstrap_draws": 100}


class ModelTests(unittest.TestCase):
    def test_hand_coupled_balance(self):
        s, d = constant()
        # qabs=900 W/m2; DC/m2=200*(1-.004*(T-25)); h=20.
        # Thus T-25=700/(20-.8), not 900/20 (which double counts electricity).
        expected_t = 25 + 700 / 19.2
        expected_dc = 2000 * (1 - .004 * (expected_t - 25))
        v = simulate(s, d)["trace"][0]["values"]
        self.assertAlmostEqual(v["cell_C"], expected_t)
        self.assertAlmostEqual(v["dc_W"], expected_dc)
        self.assertAlmostEqual(v["net_Wh"], expected_dc)

    def test_zero_irradiance_no_free_heat_or_power(self):
        s, d = constant(irradiance_W_m2=0)
        v = simulate(s, d)["trace"][0]["values"]
        self.assertEqual(v["net_W"], 0)
        self.assertEqual(v["cell_C"], 25)

    def test_pvwatts_independent_branch_reference(self):
        d = design()
        for light, expected in [(1000, 2000), (125, 250), (100, 160), (0, 0)]:
            self.assertAlmostEqual(power_at_temperature(light, 25, d), expected)
        self.assertAlmostEqual(power_at_temperature(1000, 50, d), 1800)

    def test_transposition_independent_geometry(self):
        s, d = constant(); d.update(tilt_deg=60., iam_b0=0.)
        incident, effective = irradiance(s["rows"][0]["weather"], s["rows"][0], d)
        self.assertAlmostEqual(incident, 500)
        self.assertAlmostEqual(effective, 500)

    def test_diffuse_ground_view_factors(self):
        s, d = constant(irradiance_W_m2=0)
        w = s["rows"][0]["weather"]; w.update(dhi=100., ghi=100.)
        s["rows"][0]["albedo"] = .2; d["tilt_deg"] = 90.
        incident, _ = irradiance(w, s["rows"][0], d)
        self.assertAlmostEqual(incident, 60)

    def test_clipping_and_fan_are_separate(self):
        s, d = constant(); d.update(thermal_feedback=False, inverter_W=1000, fan_W=30)
        v = simulate(s, d)["trace"][0]["values"]
        self.assertEqual((v["ac_W"], v["parasitic_W"], v["net_W"], v["clipping_W"]), (1000, 30, 970, 1000))
        d["fan_W"] = 3000
        self.assertEqual(simulate(s, d)["summary"]["known_net_Wh"], -2000)

    def test_absorption_increase_can_reduce_electrical_output(self):
        s, d = constant()
        before = simulate(s, d)["summary"]
        d["absorptance"] = 1.
        after = simulate(s, d)["summary"]
        self.assertGreater(after["absorbed_Wh"], before["absorbed_Wh"])
        self.assertLess(after["known_net_Wh"], before["known_net_Wh"])

    def test_unavailable_not_unknown(self):
        s, d = constant(); s["rows"][0]["available"] = False; d["fan_W"] = 5
        r = simulate(s, d)
        self.assertEqual(r["summary"]["known_net_Wh"], -5)
        self.assertEqual(r["summary"]["missing_s"], 0)
        self.assertEqual(r["summary"]["unavailable_s"], 3600)

    def test_missing_not_zero_or_annualized(self):
        s, d = constant(2)
        s["rows"][0].update(weather=None, quality="missing")
        r = simulate(s, d)
        self.assertIsNone(r["trace"][0]["values"])
        self.assertIsNone(r["summary"]["annual_net_Wh"])
        self.assertEqual(r["summary"]["missing_s"], 3600)

    def test_annual_and_leap_day_coverage(self):
        s, d = constant()
        row = s["rows"][0]
        for year, days in [(2021, 365), (2020, 366)]:
            s["year"] = year; s["rows"] = []
            for i in range(days):
                r = deepcopy(row); r["start"] = (datetime(year, 1, 1, tzinfo=timezone.utc) + timedelta(days=i)).isoformat(); r["duration_s"] = 86400
                s["rows"].append(r)
            result = simulate(s, d)
            independent = sum(Decimal(str(r["values"]["net_W"])) * Decimal(r["duration_s"]) / Decimal(3600) for r in result["trace"])
            self.assertTrue(result["summary"]["complete_year"])
            self.assertLess(abs(float(independent) - result["summary"]["annual_net_Wh"]), .001)
            del s["rows"][60]
            self.assertFalse(simulate(s, d)["summary"]["complete_year"])

    def test_unit_timezone_overlap_and_bad_numeric_rejected(self):
        s, _ = constant(2)
        for mutate in [lambda x: x["units"].update(power="Wh"),
                       lambda x: x["rows"][0].update(start="2021-01-01T00:00:00"),
                       lambda x: x["rows"][1].update(start=x["rows"][0]["start"]),
                       lambda x: x["rows"][0]["weather"].update(dni=float("nan")),
                       lambda x: x["rows"][0]["weather"].update(ghi=999),
                       lambda x: x["rows"][0].update(duration_s=True)]:
            with self.subTest(mutation=mutate):
                bad = deepcopy(s); mutate(bad)
                with self.assertRaises(ValueError):
                    validate_scenario(bad)

    def test_optical_domain_and_nominal_closure(self):
        for key, value in [("optical_domain", "already_corrected_POA"), ("nominal_W", 9999), ("efficiency", float("inf"))]:
            d = design(); d[key] = value
            with self.assertRaises(ValueError):
                validate_design(d)

    def test_pure_deterministic(self):
        s, d = constant(2); original = deepcopy((s, d))
        self.assertEqual(simulate(s, d), simulate(s, d))
        self.assertEqual((s, d), original)

    def test_comparison_retains_constraints_and_missing(self):
        s, d = constant(); invalid = deepcopy(d); invalid.update(design_id="bigger", inverter_W=2e5)
        r = compare([s], [d, invalid], P)
        self.assertEqual([x["status"] for x in r["rows"]], ["incomplete", "infeasible"])
        self.assertIsNone(r["effects"][0]["mean_site_delta_kWh_m2"])
        self.assertEqual(r["effects"][1]["scheduled_count"], 1)
        self.assertEqual(r["effects"][1]["attempted_count"], 0)

    def test_duplicate_units_fail_before_pseudoreplication(self):
        s, d = constant(); other = deepcopy(s); other["scenario_id"] = "other"
        with self.assertRaises(ValueError):
            compare([s, other], [d], P)

    def test_duplicate_json_and_cli_invalid_exit(self):
        with tempfile.TemporaryDirectory(prefix="en01-unit-") as td:
            p = Path(td) / "input.json"; p.write_text('{"a":1,"a":2}')
            with self.assertRaises(ValueError):
                load(p)
            p.write_text('{}')
            from contextlib import redirect_stdout
            import io
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main(["validate", "--scenario", str(p), "--design", str(p)]), 2)


if __name__ == "__main__":
    unittest.main()
