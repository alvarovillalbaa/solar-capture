"""Frozen, exclusive 256-slot radiative/transient sensitivity capture and replay.

Only authored fixtures may call the private helpers before root authorizes the
first matrix capture. No measured accuracy or annual yield is estimated here.
"""

import argparse
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import re

import pv_thermal as model


HERE = Path(__file__).resolve().parent
STUDY_ID = "EN01-radiative-transient-pv-v1.0.1"
SCHEMA = "en01-radiative-transient-pv-study/1.0.1"
ARMS = ("steady_convection", "steady_radiative", "transient_convection", "transient_radiative")
STEPS = (5, 2.5, 1.25)
PROFILES = ("night", "constant_sun", "grouped_sun", "split_sun")
MANDATORY = {"pv_thermal.py", "tests/test_pv_thermal.py", "study.py", "independent_check.py",
             "basecard.json", "matrix.json", "protocol.json", "reference.md", "README.md", "deviation.md"}
TEMPERATURE_SUPPORT_K = 1e-4
ENERGY_REFINEMENT_SUPPORT = 1e-6
ENERGY_BALANCE_SUPPORT = 1e-8
TEMPERATURE_FIELDS = ("initial_temperature_K", "final_temperature_K", "min_temperature_K", "max_temperature_K")
ENERGY_FIELDS = ("incident_J", "absorbed_J", "unabsorbed_J", "dc_J", "convection_J",
                 "radiation_outgoing_J", "radiation_incoming_J", "sky_outgoing_J", "sky_incoming_J",
                 "ground_outgoing_J", "ground_incoming_J", "ac_raw_J", "export_J", "clipping_J", "fan_J",
                 "net_export_J", "wiring_loss_J", "inverter_loss_J", "storage_J", "balance_residual_J",
                 "thermal_throughput_J")
IMPORTED_MODEL_PATH = Path(model.__file__).resolve()
IMPORTED_MODEL_SHA256 = hashlib.sha256(IMPORTED_MODEL_PATH.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def read(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, "duplicate JSON key")
            result[key] = value
        return result

    def invalid(value):
        raise ValueError("nonfinite JSON token: " + value)

    return json.loads(path.read_bytes(), object_pairs_hook=unique, parse_constant=invalid)


def validate_freeze(expected_sha256):
    require(isinstance(expected_sha256, str) and re.fullmatch(r"[0-9a-f]{64}", expected_sha256),
            "explicit reviewed root freeze SHA256 required")
    require(sha(HERE / "freeze.json") == expected_sha256, "root freeze raw hash differs")
    files = read(HERE / "freeze.json").get("files")
    require(isinstance(files, dict) and MANDATORY <= files.keys(), "mandatory frozen scientific files missing")
    for name, expected in files.items():
        require(isinstance(name, str) and not Path(name).is_absolute() and ".." not in Path(name).parts,
                "invalid frozen file locator")
        path = HERE / name
        require(path.resolve().is_relative_to(HERE.resolve()), "frozen file escapes stage")
        require(sha(path) == expected, "frozen source/input changed: " + name)
    require(IMPORTED_MODEL_PATH == (HERE / "pv_thermal.py").resolve() and
            IMPORTED_MODEL_SHA256 == files["pv_thermal.py"], "loaded model source differs from frozen implementation")
    return files


def validate_registration(protocol, matrix):
    require(protocol["study_id"] == matrix["study_id"] == STUDY_ID, "registered study identity differs")
    require(protocol["arms"] == list(ARMS) and protocol["transient_steps_s"] == list(STEPS) and
            protocol["steady_step_s"] is None, "registered arms or integration steps differ")
    require(protocol["scheduled_cases"] == 32 and protocol["scheduled_logical_arms"] == 128 and
            protocol["scheduled_run_slots"] == 256, "registered denominator differs")
    gate = protocol["primary_refinement"]
    require(gate["coarse_steps_s"] == [5, 2.5] and gate["reference_step_s"] == 1.25 and
            gate["temperature_absolute_K"] == TEMPERATURE_SUPPORT_K and
            gate["energy_gross_normalized"] == ENERGY_REFINEMENT_SUPPORT and
            protocol["energy_balance_gross_normalized_tolerance"] == ENERGY_BALANCE_SUPPORT,
            "registered arithmetic support differs")
    cases = matrix.get("cases")
    require(isinstance(cases, list) and len(cases) == 32, "all 32 registered cases required")
    expected = {f"{profile}-h{h}-sky{sky}-C{capacity}": (profile, h, offset, capacity)
                for profile in PROFILES for h in (10, 30) for sky, offset in (("ambient", 0), ("clear", -20))
                for capacity in (4000, 12000)}
    seen = set()
    for case in cases:
        identity = case["case_id"]
        require(identity in expected and identity not in seen, "unregistered or duplicate case_id")
        seen.add(identity)
        values = (case["profile_id"], case["h_W_m2_K"], case["sky_offset_K"], case["C_A_J_m2_K"])
        require(values == expected[identity], "case factor metadata differs from registered identity")
        card, forcing = case["card"], case["forcing"]
        require(card["convection_W_m2K"] == values[1] and card["heat_capacity_J_m2K"] == values[3],
                "case factor differs from actual card")
        require(forcing["initial_temperature_K"] == protocol["shared_initial_air_ground_K"] and
                all(row["air_K"] == row["ground_K"] == protocol["shared_initial_air_ground_K"] and
                    row["sky_K"] - row["air_K"] == values[2] for row in forcing["rows"]),
                "registered forcing temperatures differ")
        require(math.fsum(row["duration_s"] for row in forcing["rows"]) == protocol["duration_per_case_s"] == 3600,
                "registered case duration differs")
    require(seen == expected.keys(), "registered matrix incomplete")


def slot_id(case_id, arm, step):
    return f"{case_id}:{arm}:" + ("steady" if step is None else f"step-{step:g}s")


def _validate_result(result, case, arm, step):
    require(isinstance(result, dict) and result["schema"] == "en01-radiative-transient-pv/1.0.1" and
            result["arm"] == arm and result["step_s"] == step, "model result identity differs")
    require(result["source_sha256"] == IMPORTED_MODEL_SHA256 and result["input_sha256"] ==
            {"card": digest(case["card"]), "forcing": digest(case["forcing"])}, "model result source/input binding differs")
    require(len(result["segments"]) == len(case["forcing"]["rows"]), "model segment denominator differs")
    for record in [result["summary"], *result["segments"]]:
        for field in ENERGY_FIELDS:
            require(type(record[field]) in (int, float) and math.isfinite(record[field]), "finite energy channel required: " + field)
    for field in TEMPERATURE_FIELDS:
        require(type(result["summary"][field]) in (int, float) and math.isfinite(result["summary"][field]),
                "finite summary temperature required")
    for segment in result["segments"]:
        for field in ("start_temperature_K", "end_temperature_K", "equilibrium_temperature_K"):
            require(type(segment[field]) in (int, float) and math.isfinite(segment[field]),
                    "finite segment temperature required")
    for record in [result["summary"], *result["segments"]]:
        for field in ("integration_steps", "internal_substeps"):
            require(type(record[field]) is int and record[field] >= 0, "nonnegative integer step count required")
        require(record["internal_substeps"] >= record["integration_steps"], "internal substeps cannot omit outer steps")
        counts = record["event_counts"]
        require(isinstance(counts, dict) and set(counts) == {"air_zero", "ac_clipping", "dc_floor"} and
                all(type(value) is int and value >= 0 for value in counts.values()), "event count schema differs")
    for field in ("integration_steps", "internal_substeps"):
        require(result["summary"][field] == sum(segment[field] for segment in result["segments"]),
                "summary step count differs from retained segments")
    for event in ("air_zero", "ac_clipping", "dc_floor"):
        require(result["summary"]["event_counts"][event] == sum(segment["event_counts"][event] for segment in result["segments"]),
                "summary event count differs from retained segments")
    canonical(result)


def _run_slots(cases):
    rows = []
    for case in cases:
        for arm in ARMS:
            for step in (STEPS if arm.startswith("transient_") else (None,)):
                row = {"slot_id": slot_id(case["case_id"], arm, step), "case_id": case["case_id"],
                       "profile_id": case["profile_id"], "arm": arm, "step_s": step}
                try:
                    # A failed call must not modify another registered request.
                    result = model.simulate(deepcopy(case["card"]), deepcopy(case["forcing"]), arm, step)
                    _validate_result(result, case, arm, step)
                    row.update(status="succeeded", result=result)
                except Exception as exc:
                    row.update(status="error", error_type=type(exc).__name__, reason=str(exc))
                rows.append(row)
    return rows


def _gross(record):
    # Throughput integrates absolute instantaneous convection, not the absolute
    # value of its potentially cancelling signed integral. Storage is explicit.
    return max(1., abs(record["thermal_throughput_J"]), abs(record["storage_J"]))


def _balance_checks(rows):
    checks = []
    for row in rows:
        check = {"slot_id": row["slot_id"]}
        if row["status"] != "succeeded":
            check.update(status="unavailable", reason="run_failed")
        else:
            result = row["result"]
            records = [result["summary"], *result["segments"]]
            residuals = [abs(record["balance_residual_J"]) / _gross(record) for record in records]
            check.update(status="passed" if max(residuals) <= ENERGY_BALANCE_SUPPORT else "failed",
                         maximum_gross_normalized_residual=max(residuals), record_count=len(records),
                         support=ENERGY_BALANCE_SUPPORT)
        checks.append(check)
    return checks


def _refinement_checks(cases, rows):
    lookup = {(row["case_id"], row["arm"], row["step_s"]): row for row in rows}
    checks = []
    for case in cases:
        for arm in ARMS[2:]:
            for coarse_step in STEPS[:-1]:
                coarse, fine = (lookup[case["case_id"], arm, step] for step in (coarse_step, STEPS[-1]))
                check = {"case_id": case["case_id"], "arm": arm, "coarse_step_s": coarse_step,
                         "reference_step_s": STEPS[-1], "temperature_support_K": TEMPERATURE_SUPPORT_K,
                         "energy_gross_normalized_support": ENERGY_REFINEMENT_SUPPORT}
                if coarse["status"] != "succeeded" or fine["status"] != "succeeded":
                    check.update(status="unavailable", reason="one_or_both_runs_failed")
                else:
                    a, b = coarse["result"], fine["result"]
                    temp_errors = [abs(a["summary"][key] - b["summary"][key]) for key in TEMPERATURE_FIELDS]
                    temperature_fields = ("start_temperature_K", "end_temperature_K", "equilibrium_temperature_K")
                    records = [(a["summary"], b["summary"]), *zip(a["segments"], b["segments"])]
                    for ca, fb in zip(a["segments"], b["segments"]):
                        temp_errors.extend(abs(ca[key] - fb[key]) for key in temperature_fields)
                    energy_errors = [abs(ca[key] - fb[key]) / max(_gross(ca), _gross(fb))
                                     for ca, fb in records for key in ENERGY_FIELDS]
                    max_t, max_e = max(temp_errors), max(energy_errors)
                    check.update(status="passed" if max_t <= TEMPERATURE_SUPPORT_K and max_e <= ENERGY_REFINEMENT_SUPPORT else "failed",
                                 maximum_temperature_difference_K=max_t, maximum_gross_normalized_energy_difference=max_e)
                checks.append(check)
    return checks


def _difference(left, right):
    return {key: left[key] - right[key] for key in (*TEMPERATURE_FIELDS, *ENERGY_FIELDS)}


def _paired_analysis(cases, rows):
    lookup = {(row["case_id"], row["arm"]): row for row in rows
              if row["step_s"] is None or row["step_s"] == STEPS[-1]}

    def pair(left_id, left_arm, right_id, right_arm, **metadata):
        left, right = lookup[left_id, left_arm], lookup[right_id, right_arm]
        result = dict(metadata, left_slot_id=left["slot_id"], right_slot_id=right["slot_id"], subtraction="left_minus_right")
        if left["status"] == right["status"] == "succeeded":
            result.update(status="reported", differences=_difference(left["result"]["summary"], right["result"]["summary"]))
        else:
            result.update(status="unavailable", reason="one_or_both_runs_failed")
        return result

    contrasts = []
    for case in cases:
        identity = case["case_id"]
        for state in ("steady", "transient"):
            contrasts.append(pair(identity, state + "_radiative", identity, state + "_convection",
                                  contrast="radiation_on_minus_off", case_id=identity, formulation=state))
        for exchange in ("convection", "radiative"):
            contrasts.append(pair(identity, "transient_" + exchange, identity, "steady_" + exchange,
                                  contrast="transient_minus_steady", case_id=identity, exchange=exchange))
    factor_lookup = {(case["profile_id"], case["h_W_m2_K"], case["sky_offset_K"], case["C_A_J_m2_K"]): case for case in cases}
    history = []
    for case in cases:
        if case["profile_id"] != "split_sun":
            continue
        grouped = factor_lookup["grouped_sun", case["h_W_m2_K"], case["sky_offset_K"], case["C_A_J_m2_K"]]
        def incident(item):
            return item["card"]["aperture_m2"] * math.fsum(row["G_W_m2"] * row["duration_s"] for row in item["forcing"]["rows"])
        same_incident = incident(case) == incident(grouped)
        for arm in ARMS:
            comparison = pair(case["case_id"], arm, grouped["case_id"], arm, contrast="split_minus_grouped", arm=arm,
                              same_incident_energy=same_incident, incident_energy_J=incident(case))
            if not same_incident:
                comparison.update(status="unavailable", reason="illumination_energy_mismatch")
                comparison.pop("differences", None)
            history.append(comparison)
    night = []
    for case in cases:
        if case["profile_id"] != "night":
            continue
        for arm in ARMS:
            row = lookup[case["case_id"], arm]
            item = {"case_id": case["case_id"], "arm": arm, "slot_id": row["slot_id"]}
            if row["status"] == "succeeded":
                summary = row["result"]["summary"]
                item.update(status="reported", minimum_temperature_K=summary["min_temperature_K"],
                            initial_air_K=case["forcing"]["rows"][0]["air_K"],
                            minimum_minus_air_K=summary["min_temperature_K"] - case["forcing"]["rows"][0]["air_K"],
                            net_export_J=summary["net_export_J"])
            else:
                item.update(status="unavailable", reason="run_failed")
            night.append(item)
    return {"contrasts": contrasts, "equal_irradiation_history": history, "night_mechanism": night,
            "transient_analysis_step_s": STEPS[-1], "inference": "Conditional authored sensitivities; no directional benefit, annual yield or empirical accuracy assumed."}


def generate(expected_freeze_sha256):
    files = validate_freeze(expected_freeze_sha256)
    # Registration inputs are read only after every source/input byte is pinned.
    protocol, matrix = read(HERE / "protocol.json"), read(HERE / "matrix.json")
    validate_registration(protocol, matrix)
    rows = _run_slots(matrix["cases"])
    balance = _balance_checks(rows)
    refinement = _refinement_checks(matrix["cases"], rows)
    succeeded = sum(row["status"] == "succeeded" for row in rows)
    complete = len(rows) == 256 and succeeded == 256 and all(check["status"] == "passed" for check in [*balance, *refinement])
    return {"schema": SCHEMA, "study_id": STUDY_ID, "source_freeze_sha256": expected_freeze_sha256,
            "source_files_sha256": files, "matrix_sha256": sha(HERE / "matrix.json"), "protocol_sha256": sha(HERE / "protocol.json"),
            "scheduled_cases": 32, "scheduled_logical_arms": 128, "scheduled_rows": 256,
            "attempted_rows": len(rows), "succeeded_rows": succeeded, "failed_rows": len(rows) - succeeded,
            "status": "complete" if complete else "retained_failures_or_numerical_gate_not_satisfied",
            "rows": rows, "energy_balance_checks": balance, "refinement_checks": refinement,
            "paired_analysis": _paired_analysis(matrix["cases"], rows),
            "evidence_class": "authored_software_sensitivity", "empirical_validation": False,
            "independent_measured_datasets_admitted": 0, "annual_yield_estimate": None,
            "interpretation": "Finite authored thermal/radiative sensitivity with explicit transient storage; numerical support is not a physical model-error bound."}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--capture", action="store_true")
    action.add_argument("--check", action="store_true")
    parser.add_argument("--freeze-sha256", required=True)
    args = parser.parse_args(argv)
    destination = HERE / "results" / "study.json"
    if args.capture:
        require(not destination.exists(), "first study already exists; refusing rerun/overwrite")
    result = generate(args.freeze_sha256)
    if args.capture:
        destination.parent.mkdir(exist_ok=True)
        with destination.open("xb") as stream:
            stream.write(encoded(result))
    else:
        require(destination.read_bytes() == encoded(result), "first scientific result exact-byte replay differs")
    print(json.dumps({"status": result["status"], "scheduled_rows": result["scheduled_rows"],
                      "attempted_rows": result["attempted_rows"], "succeeded_rows": result["succeeded_rows"],
                      "failed_rows": result["failed_rows"], "result_file_sha256": sha(destination)}, sort_keys=True, allow_nan=False))
    return 0 if result["status"] == "complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
