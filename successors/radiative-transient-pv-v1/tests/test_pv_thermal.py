"""T2 authored physics/numerical fixtures; never load the registered matrix."""

from copy import deepcopy
import math
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pv_thermal as pv


def card(**changes):
    value = {"aperture_m2": 2.0, "absorptance": 0.87, "efficiency": 0.18,
        "gamma_per_K": -0.003, "wiring_efficiency": 0.97,
        "inverter_efficiency": 0.95, "inverter_W": 10000.0, "fan_W": 0.0,
        "tilt_deg": 41.0, "emissivity_front": 0.76, "emissivity_back": 0.93,
        "heat_capacity_J_m2K": 1200.0, "convection_W_m2K": 12.0,
        "temperature_domain_K": [213.15, 393.15]}
    value.update(changes)
    return value


def row(duration=90.0, irradiance=0.0, air=290.0, sky=270.0, ground=290.0):
    return {"duration_s": duration, "G_W_m2": irradiance, "air_K": air,
            "sky_K": sky, "ground_K": ground}


def forcing(*rows, initial=320.0):
    return {"initial_temperature_K": initial, "rows": list(rows) or [row()]}


class ThermalTests(unittest.TestCase):
    def assert_close(self, actual, expected, absolute=1e-7):
        self.assertLessEqual(abs(actual - expected), absolute)

    def test_convection_cooling_matches_exact_rc_and_integral(self):
        c, f = card(), forcing(row())
        result = pv.simulate(c, f, "transient_convection", 1.0)
        expected = 290 + 30 * math.exp(-0.9)
        s = result["summary"]
        self.assert_close(s["final_temperature_K"], expected, 1e-8)
        self.assert_close(s["convection_J"], 2 * 1200 * (320 - expected), 1e-5)
        self.assert_close(s["storage_J"] + s["convection_J"], 0, 1e-6)

    def test_illuminated_linear_rc_and_temperature_dependent_dc(self):
        c, r = card(), row(duration=173, irradiance=650, air=288)
        f = forcing(r, initial=301)
        beta, gamma, h, capacity = 0.18 * 650, -0.003, 12, 1200
        coefficient = h + beta * gamma
        eq = (0.87*650 - beta + beta*gamma*298.15 + h*288) / coefficient
        decay = math.exp(-coefficient * 173 / capacity)
        final = eq + (301 - eq) * decay
        integrated_t = eq*173 + (301-eq)*capacity/coefficient*(1-decay)
        dc = 2*beta*((1-gamma*298.15)*173 + gamma*integrated_t)
        s = pv.simulate(c, f, "transient_convection", 0.5)["summary"]
        self.assert_close(s["final_temperature_K"], final, 1e-8)
        self.assert_close(s["dc_J"], dc, 1e-5)

    def test_area_scales_extensive_channels_not_temperature(self):
        f = forcing(row(duration=23, irradiance=400), initial=295)
        a = pv.simulate(card(), f, "transient_radiative", 0.5)["summary"]
        b = pv.simulate(card(aperture_m2=4), f, "transient_radiative", 0.5)["summary"]
        self.assertEqual(a["final_temperature_K"], b["final_temperature_K"])
        for name in a:
            if name.endswith("_J"):
                self.assert_close(b[name], 2*a[name], 1e-6)

    def test_radiative_equilibrium_satisfies_independent_quartic(self):
        c = card(convection_W_m2K=8)
        r = row(irradiance=0, air=310, sky=260, ground=295)
        s = pv.simulate(c, forcing(r), "steady_radiative")["summary"]
        t = s["final_temperature_K"]
        cosine = math.cos(41*math.pi/180)
        ks = 0.76*(1+cosine)/2 + 0.93*(1-cosine)/2
        kg = 0.76*(1-cosine)/2 + 0.93*(1+cosine)/2
        residual = 8*(t-310) + 5.670374419e-8*(ks*(t**4-260**4)+kg*(t**4-295**4))
        self.assert_close(residual, 0, 1e-8)

    def test_night_radiation_cools_below_air_without_dc(self):
        c = card()
        f = forcing(row(duration=120, air=300, sky=250, ground=300), initial=300)
        a = pv.simulate(c, f, "transient_convection", 0.5)["summary"]
        b = pv.simulate(c, f, "transient_radiative", 0.5)["summary"]
        self.assertEqual(a["final_temperature_K"], 300)
        self.assertLess(b["final_temperature_K"], 300)
        self.assertEqual(b["dc_J"], 0)
        self.assertLess(b["convection_J"], 0)

    def test_zero_emissivity_recovers_both_convection_arms(self):
        c = card(emissivity_front=0, emissivity_back=0)
        f = forcing(row(duration=31, irradiance=550), initial=294)
        for prefix, step in [("steady", None), ("transient", 0.5)]:
            a = pv.simulate(c, f, prefix+"_convection", step)
            b = pv.simulate(c, f, prefix+"_radiative", step)
            self.assertEqual(a["summary"], b["summary"])

    def test_equal_face_emissivities_remove_tilt_dependence(self):
        f = forcing(row(duration=19, irradiance=300), initial=293)
        a = pv.simulate(card(emissivity_front=0.8, emissivity_back=0.8, tilt_deg=0),
                        f, "transient_radiative", 0.5)["summary"]
        b = pv.simulate(card(emissivity_front=0.8, emissivity_back=0.8, tilt_deg=73),
                        f, "transient_radiative", 0.5)["summary"]
        self.assert_close(a["final_temperature_K"], b["final_temperature_K"], 1e-10)

    def test_two_face_view_factors_and_gross_incoming_radiation(self):
        f = forcing(row(duration=7, sky=255, ground=305), initial=300)
        for tilt in [0, 90]:
            c = card(tilt_deg=tilt)
            s = pv.simulate(c, f, "transient_radiative", 0.25)["summary"]
            front_sky = (1 + math.cos(math.radians(tilt))) / 2
            ks = 0.76*front_sky + 0.93*(1-front_sky)
            kg = 0.76*(1-front_sky) + 0.93*front_sky
            self.assert_close(s["sky_incoming_J"], 2*pv.SIGMA*ks*255**4*7, 1e-8)
            self.assert_close(s["ground_incoming_J"], 2*pv.SIGMA*kg*305**4*7, 1e-8)
            self.assert_close(ks+kg, 0.76+0.93, 1e-14)

    def test_legacy_low_light_branch_and_exact_125_boundary(self):
        c = card(gamma_per_K=0, convection_W_m2K=100)
        for g in [0, 62.5, 125, 125.0001]:
            s = pv.simulate(c, forcing(row(duration=11, irradiance=g)),
                            "steady_convection")["summary"]
            light = 0.008*g*g if g <= 125 else g
            self.assert_close(s["dc_J"], 2*0.18*light*11, 1e-9)

    def test_downstream_clipping_keeps_same_extracted_dc_and_heat(self):
        f = forcing(row(duration=47, irradiance=900), initial=300)
        a = pv.simulate(card(inverter_W=1), f, "transient_radiative", 0.5)["summary"]
        b = pv.simulate(card(), f, "transient_radiative", 0.5)["summary"]
        self.assertEqual(a["final_temperature_K"], b["final_temperature_K"])
        self.assertEqual(a["dc_J"], b["dc_J"])
        self.assertGreater(a["clipping_J"], 0)
        self.assert_close(a["ac_raw_J"], a["export_J"]+a["clipping_J"])
        self.assert_close(a["dc_J"], a["ac_raw_J"]+a["wiring_loss_J"]+a["inverter_loss_J"])

    def test_constant_external_fan_can_produce_negative_net_export(self):
        f = forcing(row(duration=13, air=300, sky=300, ground=300), initial=300)
        s = pv.simulate(card(fan_W=3), f, "steady_convection")["summary"]
        self.assertEqual(s["export_J"], 0)
        self.assertEqual(s["fan_J"], 39)
        self.assertEqual(s["net_export_J"], -39)

    def test_segment_state_carries_and_partial_step_is_integrated(self):
        f = forcing(row(duration=37, air=286), row(duration=19, air=306), initial=320)
        r = pv.simulate(card(), f, "transient_convection", 3)
        a, b = r["segments"]
        self.assertEqual(b["start_temperature_K"], a["end_temperature_K"])
        self.assertEqual((a["integration_steps"], b["integration_steps"]), (13, 7))
        first = 286 + (320-286)*math.exp(-37/100)
        final = 306 + (first-306)*math.exp(-19/100)
        self.assert_close(r["summary"]["final_temperature_K"], final, 2e-7)
        self.assertEqual(b["end_s"], 56)

    def test_steady_arms_declare_massless_jumps_not_stored_energy(self):
        f = forcing(row(duration=17, air=280), row(duration=23, air=310), initial=320)
        r = pv.simulate(card(), f, "steady_convection")
        self.assertEqual(r["summary"]["effective_heat_capacity_J_m2K"], 0)
        self.assertEqual(r["summary"]["storage_J"], 0)
        self.assertEqual(r["segments"][0]["start_temperature_K"], 320)
        self.assertEqual(r["segments"][0]["end_temperature_K"], 280)
        self.assertEqual(r["segments"][1]["start_temperature_K"], 280)

    def test_nonfinite_oversized_bool_and_unknown_fields_refuse_without_mutation(self):
        c, f = card(), forcing()
        originals = deepcopy((c, f))
        for invalid in [float("nan"), float("inf"), 10**400, True]:
            bad = deepcopy(c); bad["heat_capacity_J_m2K"] = invalid
            with self.assertRaises(pv.ModelError):
                pv.simulate(bad, f, "transient_convection", 1)
        bad = deepcopy(f); bad["rows"][0]["mystery"] = 3
        with self.assertRaises(pv.ModelError):
            pv.simulate(c, bad, "steady_convection")
        self.assertEqual((c, f), originals)

    def test_unstable_unbracketed_and_unsupported_temperatures_refuse(self):
        cases = [(card(convection_W_m2K=0.1), forcing(row(irradiance=1000))),
                 (card(), forcing(initial=200)),
                 (card(), forcing(row(irradiance=2000)))]
        for c, f in cases:
            with self.assertRaises(pv.ModelError):
                pv.simulate(c, f, "steady_convection")

    def test_unsupported_step_budget_and_arm_refuse_before_integration(self):
        for c, f, arm, step in [
            (card(heat_capacity_J_m2K=1), forcing(), "transient_convection", 1),
            (card(), forcing(row(duration=200)), "transient_convection", 0.001),
            (card(), forcing(), "transient_radiative", None),
            (card(), forcing(), "steady_convection", 1),
            (card(), forcing(), "unknown", None)]:
            with self.assertRaises(pv.ModelError):
                pv.simulate(c, f, arm, step)

    def test_source_binding_and_loaded_source_drift(self):
        c, f = card(), forcing()
        r = pv.simulate(c, f, "steady_convection")
        self.assertEqual(r["input_sha256"], {"card": pv.digest(c), "forcing": pv.digest(f)})
        self.assertEqual(r["source_sha256"], pv.SOURCE_SHA256)
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)/"different.py"; p.write_text("different bytes")
            with patch.object(pv, "_SOURCE_PATH", p), self.assertRaises(pv.ModelError):
                pv.simulate(c, f, "steady_convection")

    def test_rk4_refinement_and_full_thermal_ledger(self):
        c = card(heat_capacity_J_m2K=500, convection_W_m2K=10)
        f = forcing(row(duration=115, air=285), initial=330)
        expected = 285 + 45*math.exp(-115/50)
        a = pv.simulate(c, f, "transient_convection", 5)["summary"]
        b = pv.simulate(c, f, "transient_convection", 2.5)["summary"]
        coarse = abs(a["final_temperature_K"]-expected)
        fine = abs(b["final_temperature_K"]-expected)
        self.assertGreater(coarse, 0)
        self.assertLess(fine, coarse/10)
        self.assert_close(b["balance_residual_J"], 0, 1e-6)
        self.assertGreaterEqual(b["thermal_throughput_J"], abs(b["convection_J"]))


if __name__ == "__main__":
    unittest.main()
