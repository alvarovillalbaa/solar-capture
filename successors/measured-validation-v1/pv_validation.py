"""Aligned net-AC residuals with registered denominators and explicit metrology bounds."""
from copy import deepcopy
from datetime import timedelta
import hashlib
import json
import math
from pathlib import Path

from solar_capture import model

VERSION = "1.0.1"
MODEL_SHA256 = "0424715e191fb96f4ee735e61175d084614fbad916dccd524c4b5d97e70de92d"


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(value, expected):
    require(isinstance(value, dict) and set(value) == set(expected.split()), "Unsupported field set: " + expected)


def text(value):
    require(isinstance(value, str) and bool(value.strip()), "Nonempty provenance/identity required")


def number(value, lower, upper):
    require(type(value) in (int, float) and lower <= value <= upper and math.isfinite(value),
            "Finite numeric value outside supported range")


def identities(values):
    require(isinstance(values, list), "Identity list required")
    for value in values:
        text(value)
    require(len(values) == len(set(values)), "Duplicate identity")
    return set(values)


def site_years(values):
    require(isinstance(values, list), "Site-year list required")
    result = []
    for value in values:
        require(isinstance(value, list) and len(value) == 2, "Site-year pair required")
        text(value[0])
        require(type(value[1]) is int and 1900 <= value[1] <= 2200, "Integer year required")
        result.append(tuple(value))
    require(len(result) == len(set(result)), "Duplicate site-year")
    return set(result)


def validate_protocol(protocol, scenario, design, observation):
    fields(protocol, "schema protocol_id analysis_class registration_ref calibration_campaign_ids evaluation_campaign_ids calibration_site_years evaluation_site_years scenario_sha256 design_sha256 minimum_coverage_fraction maximum_abs_bias_fraction maximum_rmse_fraction threshold_basis")
    require(protocol["schema"] == "en01-net-ac-validation-protocol-v1", "Unknown protocol schema")
    require(protocol["analysis_class"] in {"exploratory", "registered_claim"}, "Unknown analysis class")
    for name in ("protocol_id", "registration_ref", "threshold_basis"):
        text(protocol[name])
    calibration = identities(protocol["calibration_campaign_ids"])
    evaluation = identities(protocol["evaluation_campaign_ids"])
    require(evaluation and not calibration & evaluation, "Campaign calibration/evaluation leakage")
    fit_years = site_years(protocol["calibration_site_years"])
    evaluation_years = site_years(protocol["evaluation_site_years"])
    require(evaluation_years and not fit_years & evaluation_years, "Whole site-year calibration/evaluation leakage")
    require(observation["campaign_id"] in evaluation, "Unregistered evaluation campaign")
    require((scenario["site_id"], scenario["year"]) in evaluation_years, "Unregistered evaluation site-year")
    require(protocol["scenario_sha256"] == digest(scenario) and protocol["design_sha256"] == digest(design),
            "Protocol scenario/design input binding mismatch")
    number(protocol["minimum_coverage_fraction"], 1e-12, 1)
    for name in ("maximum_abs_bias_fraction", "maximum_rmse_fraction"):
        number(protocol[name], 0, 10)


def observation_rows(observation, scenario, design):
    fields(observation, "schema campaign_id site_id year quantity unit interval_semantics design_sha256 provenance rows")
    require(observation["schema"] == "en01-net-ac-observations-v1", "Unknown observation schema")
    text(observation["campaign_id"])
    require(observation["site_id"] == scenario["site_id"] and type(observation["year"]) is int
            and observation["year"] == scenario["year"], "Observation site-year mismatch")
    require((observation["quantity"], observation["unit"], observation["interval_semantics"]) ==
            ("net_ac_after_auxiliaries", "W", "UTC_start_window_average"), "Incompatible metering boundary/units/time semantics")
    require(observation["design_sha256"] == digest(design), "Metered design boundary mismatch")
    provenance = observation["provenance"]
    fields(provenance, "evidence_class source version rights_basis allowed_uses measurement_system calibration_source uncertainty_semantics")
    require(provenance["evidence_class"] in {"synthetic_fixture", "declared_measurement"}, "Unsupported evidence class")
    for name in ("source", "version", "rights_basis", "measurement_system", "calibration_source"):
        text(provenance[name])
    require("research_validation" in identities(provenance["allowed_uses"]), "Research validation use not declared")
    require(provenance["uncertainty_semantics"] == "simultaneous_absolute_bound_W", "Uncertainty requires absolute simultaneous bounds, not standard deviations")
    require(isinstance(observation["rows"], list), "Observation rows required")
    rows, previous = {}, None
    for row in observation["rows"]:
        fields(row, "start duration_s power_W uncertainty_W quality reason")
        start = model.timestamp(row["start"])
        number(row["duration_s"], 1, 86400)
        require(previous is None or start >= previous, "Overlapping, repeated or unordered observations")
        previous = start + timedelta(seconds=row["duration_s"])
        require(row["quality"] in {"observed", "synthetic", "missing", "rejected", "imputed"}, "Unknown observation quality")
        require(isinstance(row["reason"], str), "Observation reason must be text")
        if row["power_W"] is not None:
            number(row["power_W"], -1e12, 1e12)
        if row["uncertainty_W"] is not None:
            number(row["uncertainty_W"], 0, 1e12)
        if row["quality"] in {"observed", "synthetic"}:
            expected = "observed" if provenance["evidence_class"] == "declared_measurement" else "synthetic"
            require(row["quality"] == expected and row["power_W"] is not None, "Observation/evidence classification mismatch")
        else:
            text(row["reason"])
            if row["quality"] == "missing":
                require(row["power_W"] is None and row["uncertainty_W"] is None, "Missing observation must remain null")
        rows[(start, row["duration_s"])] = row
    return rows


def compare_observations(scenario, design, observation, protocol):
    """Compute residuals without certifying supplied provenance, rights or preregistration."""
    scenario, design, observation, protocol = deepcopy((scenario, design, observation, protocol))
    actual_source = hashlib.sha256(Path(model.__file__).read_bytes()).hexdigest()
    require(actual_source == MODEL_SHA256, "Unsupported frozen solar model bytes")
    prediction = model.simulate(scenario, design)
    observed = observation_rows(observation, scenario, design)
    validate_protocol(protocol, scenario, design, observation)
    scheduled = {(model.timestamp(row["start"]), row["duration_s"]) for row in prediction["trace"]}
    require(set(observed).issubset(scheduled), "Observation interval is outside the registered prediction grid")
    rows, pairs = [], []
    for row in prediction["trace"]:
        match = observed.get((model.timestamp(row["start"]), row["duration_s"]))
        reason = ("prediction_weather_missing" if row["values"] is None else
                  "observation_not_supplied" if match is None else
                  "observation_" + match["quality"] if match["quality"] not in {"observed", "synthetic"} else None)
        entry = {"start": row["start"], "duration_s": row["duration_s"], "paired": reason is None,
                 "reason": reason, "prediction_weather_quality": row["quality"], "observation": match}
        if reason is None:
            values = row["values"]
            error = values["net_W"] - match["power_W"]
            entry.update(predicted_net_W=values["net_W"], residual_W=error,
                         cell_C=values["cell_C"], incident_W_m2=values["incident_W_m2"],
                         clipping_W=values["clipping_W"], available=row["available"])
            pairs.append((row["duration_s"], values["net_W"], match["power_W"], error, match["uncertainty_W"]))
        rows.append(entry)
    total_s = math.fsum(row["duration_s"] for row in prediction["trace"])
    paired_s = math.fsum(pair[0] for pair in pairs)
    coverage = paired_s / total_s
    metrics, bounds = None, None
    if pairs:
        weighted = lambda function: math.fsum(dt * function(p, o, e, u) for dt, p, o, e, u in pairs) / paired_s
        bias = weighted(lambda p, o, e, u: e)
        metrics = {"duration_weighted_bias_W": bias,
                   "duration_weighted_rmse_W": math.sqrt(weighted(lambda p, o, e, u: e * e)),
                   "duration_weighted_mae_W": weighted(lambda p, o, e, u: abs(e)),
                   "paired_predicted_Wh": math.fsum(dt * p / 3600 for dt, p, o, e, u in pairs),
                   "paired_observed_Wh": math.fsum(dt * o / 3600 for dt, p, o, e, u in pairs),
                   "paired_energy_bias_Wh": math.fsum(dt * e / 3600 for dt, p, o, e, u in pairs)}
        if all(u is not None for dt, p, o, e, u in pairs):
            bias_u = weighted(lambda p, o, e, u: u)
            bounds = {"bias_W": [bias - bias_u, bias + bias_u],
                      "rmse_W": [math.sqrt(weighted(lambda p, o, e, u: max(0, abs(e) - u)**2)),
                                 math.sqrt(weighted(lambda p, o, e, u: (abs(e) + u)**2))],
                      "semantics": "Deterministic bounds conditional on every supplied metrology bound; no confidence level"}
    disposition = "indeterminate"
    if bounds is not None and coverage >= protocol["minimum_coverage_fraction"]:
        lo, hi = bounds["bias_W"]
        bias_min = 0 if lo <= 0 <= hi else min(abs(lo), abs(hi))
        bias_max = max(abs(lo), abs(hi))
        bias_limit = design["inverter_W"] * protocol["maximum_abs_bias_fraction"]
        rmse_limit = design["inverter_W"] * protocol["maximum_rmse_fraction"]
        disposition = ("failed" if bias_min > bias_limit or bounds["rmse_W"][0] > rmse_limit else
                       "passed" if bias_max <= bias_limit and bounds["rmse_W"][1] <= rmse_limit else "indeterminate")
    measured = observation["provenance"]["evidence_class"] == "declared_measurement"
    return {"schema": "en01-net-ac-validation-result-v1", "version": VERSION,
            "input_sha256": {"scenario": digest(scenario), "design": digest(design),
                             "observation": digest(observation), "protocol": digest(protocol)},
            "source_sha256": {"legacy_model": actual_source,
                              "validation": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},
            "protocol_id": protocol["protocol_id"], "analysis_class": protocol["analysis_class"],
            "registration_reference": protocol["registration_ref"],
            "campaign_id": observation["campaign_id"], "site_year": [scenario["site_id"], scenario["year"]],
            "scheduled_intervals": len(rows), "scheduled_seconds": total_s, "paired_seconds": paired_s,
            "coverage_fraction": coverage, "missing_or_rejected_seconds": total_s - paired_s,
            "required_coverage_fraction": protocol["minimum_coverage_fraction"],
            "prediction_weather_evidence": prediction["summary"]["weather_evidence"],
            "prediction_parameter_evidence": prediction["summary"]["parameter_evidence"],
            "imputed_weather_seconds": prediction["summary"]["imputed_s"],
            "uncovered_calendar_seconds": prediction["summary"]["uncovered_s"],
            "inverter_normalizer_W": design["inverter_W"], "metrics": metrics, "metrology_bounds": bounds,
            "registered_thresholds": {"maximum_abs_bias_fraction": protocol["maximum_abs_bias_fraction"],
                                      "maximum_rmse_fraction": protocol["maximum_rmse_fraction"],
                                      "maximum_abs_bias_W": design["inverter_W"] * protocol["maximum_abs_bias_fraction"],
                                      "maximum_rmse_W": design["inverter_W"] * protocol["maximum_rmse_fraction"],
                                      "basis": protocol["threshold_basis"]},
            "conditional_numeric_disposition": disposition,
            "measurement_evidence": "declared_unverified" if measured else "synthetic_fixture",
            "empirical_acceptance": "not_established", "provenance_rights_and_registration_verified": False,
            "annual_energy_comparison_Wh": {"predicted": metrics["paired_predicted_Wh"], "observed": metrics["paired_observed_Wh"]}
                if metrics is not None and coverage == 1 and prediction["summary"]["complete_year"] else None,
            "rows": rows,
            "limits": ["Comparison covers the registered net-AC boundary only, not optical or component attribution",
                       "Supplied metrology bounds exclude weather-input/model discrepancy unless externally included",
                       "Synthetic diagnostics and supplied declarations cannot establish empirical validation",
                       "No interpolation, excluded-period fill or independent-sample claim"]}
