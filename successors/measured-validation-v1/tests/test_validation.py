"""T2 analytic checks and measurement-intake rejection boundaries."""
from copy import deepcopy
from decimal import Decimal, localcontext
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from fixtures import example
from pv_validation import compare_observations, digest


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.request = example()

    def assess(self):
        return compare_observations(**self.request)

    def test_duration_weighted_metrics_and_energy_match_independent_decimal(self):
        result = self.assess()
        metrics = result["metrics"]
        with localcontext() as context:
            context.prec = 40
            expected_rmse = (Decimal(100**2 + 2 * 200**2) / 3).sqrt()
        self.assertAlmostEqual(metrics["duration_weighted_bias_W"], -100.)
        self.assertAlmostEqual(metrics["duration_weighted_rmse_W"], float(expected_rmse))
        self.assertAlmostEqual(metrics["duration_weighted_mae_W"], 500 / 3)
        self.assertEqual(metrics["paired_predicted_Wh"], 6000)
        self.assertEqual(metrics["paired_observed_Wh"], 6300)
        self.assertEqual(metrics["paired_energy_bias_Wh"], -300)
        self.assertEqual(result["scheduled_seconds"], 10800)

    def test_simultaneous_metrology_bounds_do_not_assume_independent_noise(self):
        result = self.assess()
        self.assertEqual(result["metrology_bounds"]["bias_W"], [-110., -90.])
        self.assertAlmostEqual(result["metrology_bounds"]["rmse_W"][0], math.sqrt((90**2 + 2 * 190**2) / 3))
        self.assertAlmostEqual(result["metrology_bounds"]["rmse_W"][1], math.sqrt((110**2 + 2 * 210**2) / 3))

    def test_synthetic_pass_never_establishes_empirical_acceptance(self):
        result = self.assess()
        self.assertEqual(result["conditional_numeric_disposition"], "passed")
        self.assertEqual(result["measurement_evidence"], "synthetic_fixture")
        self.assertEqual(result["empirical_acceptance"], "not_established")
        self.assertFalse(result["provenance_rights_and_registration_verified"])
        self.assertIsNone(result["annual_energy_comparison_Wh"])

    def test_declared_measurement_metadata_remains_unverified(self):
        observation = self.request["observation"]
        observation["provenance"]["evidence_class"] = "declared_measurement"
        for row in observation["rows"]:
            row["quality"] = "observed"
        result = self.assess()
        self.assertEqual(result["measurement_evidence"], "declared_unverified")
        self.assertEqual(result["empirical_acceptance"], "not_established")

    def test_missing_and_rejected_rows_preserve_full_scheduled_denominator(self):
        for quality in ("missing", "rejected", "imputed"):
            request = example()
            row = request["observation"]["rows"][1]
            row.update(quality=quality, reason="T2 excluded interval")
            if quality == "missing":
                row.update(power_W=None, uncertainty_W=None)
            result = compare_observations(**request)
            self.assertEqual(result["coverage_fraction"], 1 / 3)
            self.assertEqual(result["scheduled_seconds"], 10800)
            self.assertEqual(result["missing_or_rejected_seconds"], 7200)
            self.assertEqual(result["conditional_numeric_disposition"], "indeterminate")
            self.assertEqual(len(result["rows"]), 2)

    def test_absent_observation_is_visible_and_zero_pairs_do_not_invent_metrics(self):
        self.request["observation"]["rows"] = []
        result = self.assess()
        self.assertEqual(result["coverage_fraction"], 0)
        self.assertIsNone(result["metrics"])
        self.assertIsNone(result["metrology_bounds"])
        self.assertTrue(all(row["reason"] == "observation_not_supplied" for row in result["rows"]))

    def test_missing_uncertainty_blocks_threshold_pass(self):
        self.request["observation"]["rows"][0]["uncertainty_W"] = None
        result = self.assess()
        self.assertIsNotNone(result["metrics"])
        self.assertIsNone(result["metrology_bounds"])
        self.assertEqual(result["conditional_numeric_disposition"], "indeterminate")

    def test_unknown_weather_does_not_gain_a_valid_pair(self):
        row = self.request["scenario"]["rows"][1]
        row.update(weather=None, quality="missing")
        self.request["protocol"]["scenario_sha256"] = digest(self.request["scenario"])
        result = self.assess()
        self.assertEqual(result["coverage_fraction"], 1 / 3)
        self.assertEqual(result["rows"][1]["reason"], "prediction_weather_missing")
        self.assertEqual(result["conditional_numeric_disposition"], "indeterminate")

    def test_uncertainty_overlap_with_tolerance_remains_indeterminate(self):
        self.request["protocol"]["maximum_abs_bias_fraction"] = .02
        self.assertEqual(self.assess()["conditional_numeric_disposition"], "indeterminate")
        self.request["protocol"]["maximum_abs_bias_fraction"] = .017
        self.assertEqual(self.assess()["conditional_numeric_disposition"], "failed")

    def test_nonfinite_or_negative_metrology_rejected(self):
        for value in (float("nan"), float("inf"), -1., True):
            request = example()
            request["observation"]["rows"][0]["uncertainty_W"] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                compare_observations(**request)

    def test_oversized_integer_fields_are_rejected_without_float_overflow(self):
        for key in ("uncertainty_W", "power_W", "duration_s"):
            request = example()
            request["observation"]["rows"][0][key] = 10**400
            with self.subTest(key=key), self.assertRaises(ValueError):
                compare_observations(**request)
        for key in ("minimum_coverage_fraction", "maximum_abs_bias_fraction", "maximum_rmse_fraction"):
            request = example()
            request["protocol"][key] = 10**400
            with self.subTest(key=key), self.assertRaises(ValueError):
                compare_observations(**request)

    def test_campaign_and_whole_site_year_split_leakage_rejected(self):
        for field, duplicate in (("calibration_campaign_ids", ["T2-evaluation"]),
                                 ("calibration_site_years", [["dry", 2021]]),
                                 ("evaluation_campaign_ids", ["unregistered"]),
                                 ("evaluation_site_years", [["dry", 2022]])):
            request = example()
            request["protocol"][field] = duplicate
            with self.subTest(field=field), self.assertRaises(ValueError):
                compare_observations(**request)

    def test_boundary_time_alignment_order_and_overlap_rejected(self):
        for field, value in (("quantity", "gross_ac_before_auxiliaries"), ("unit", "kW"),
                             ("interval_semantics", "instantaneous")):
            request = example()
            request["observation"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                compare_observations(**request)
        for rows in (list(reversed(self.request["observation"]["rows"])),
                     [self.request["observation"]["rows"][0]] * 2):
            self.request["observation"]["rows"] = rows
            with self.assertRaises(ValueError):
                self.assess()
        request = example()
        request["observation"]["rows"][0]["duration_s"] = 3599
        with self.assertRaises(ValueError):
            compare_observations(**request)

    def test_rights_or_meter_calibration_provenance_cannot_be_omitted(self):
        for field, value in (("allowed_uses", []), ("rights_basis", ""), ("calibration_source", ""),
                             ("uncertainty_semantics", "standard_deviation_W")):
            request = example()
            request["observation"]["provenance"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                compare_observations(**request)

    def test_registered_thresholds_and_input_hashes_remain_explicit(self):
        result = self.assess()
        self.assertEqual(result["input_sha256"]["protocol"], digest(self.request["protocol"]))
        self.request["protocol"]["maximum_rmse_fraction"] = .01
        self.assertEqual(self.assess()["conditional_numeric_disposition"], "failed")
        self.request["design"]["fan_W"] = 100
        with self.assertRaisesRegex(ValueError, "boundary mismatch|binding mismatch"):
            self.assess()

    def test_negative_net_power_preserves_auxiliary_imports(self):
        request = example()
        request["design"]["fan_W"] = 3000
        request["protocol"]["design_sha256"] = digest(request["design"])
        request["observation"]["design_sha256"] = digest(request["design"])
        for row in request["observation"]["rows"]:
            row["power_W"] = -1000
        result = compare_observations(**request)
        self.assertEqual(result["metrics"]["paired_predicted_Wh"], -3000)
        self.assertEqual(result["metrics"]["paired_observed_Wh"], -3000)

    def test_source_binding_and_inputs_are_preserved(self):
        before = deepcopy(self.request)
        result = self.assess()
        self.assertEqual(before, self.request)
        self.assertTrue(all(len(value) == 64 for value in result["source_sha256"].values()))
        with tempfile.TemporaryDirectory(prefix="en01-source-test-") as folder:
            fake = Path(folder) / "model.py"
            fake.write_text("changed\n", encoding="utf-8")
            with patch("pv_validation.model.__file__", str(fake)), self.assertRaisesRegex(ValueError, "Unsupported frozen"):
                self.assess()


if __name__ == "__main__":
    unittest.main()
