"""Independent Heun/steady-root PV heat and energy reconstruction.

No project model is imported. Before coordinated freeze/capture authorization,
run only authored --self-test; registered matrix/results are not development
fixtures. Numerical agreement supplies no physical parameter validation.
"""

import argparse
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import re

SIGMA = 5.670374419e-8
REFERENCE_K = 298.15
TEMPERATURE_GATE_K = 1e-4
ENERGY_GATE = 5e-6
CLOSURE_GATE = 1e-8
HEUN_STEP_S = 0.25
ARMS = ("steady_convection", "steady_radiative", "transient_convection", "transient_radiative")
EVENT_KEYS = ("air_zero", "ac_clipping", "dc_floor")
CHANNELS = ("incident_J", "absorbed_J", "unabsorbed_J", "dc_J", "convection_J",
            "radiation_outgoing_J", "radiation_incoming_J", "sky_outgoing_J", "sky_incoming_J",
            "ground_outgoing_J", "ground_incoming_J", "ac_raw_J", "export_J", "clipping_J",
            "fan_J", "net_export_J", "wiring_loss_J", "inverter_loss_J", "thermal_throughput_J")


def require(condition, reason):
    if not condition:
        raise AssertionError(reason)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def number(value):
    require(type(value) in (int, float) and math.isfinite(value), "finite numerical field required")
    return float(value)


def view_factors(card):
    sky_front = (1+math.cos(math.pi*card["tilt_deg"]/180))/2
    sky_back = 1-sky_front
    sky = card["emissivity_front"]*sky_front+card["emissivity_back"]*sky_back
    ground = card["emissivity_front"]*sky_back+card["emissivity_back"]*sky_front
    require(abs(sky+ground-card["emissivity_front"]-card["emissivity_back"]) <= 1e-14, "two-face view-factor closure differs")
    return sky, ground


def rates(card, row, temperature, radiative):
    """Return W/m2 heat terms and W electrical terms, independently composed."""
    area, irradiance = card["aperture_m2"], row["G_W_m2"]
    light = irradiance if irradiance > 125 else 0.008*irradiance*irradiance
    dc_density = card["efficiency"]*light*max(0., 1+card["gamma_per_K"]*(temperature-REFERENCE_K))
    absorbed = card["absorptance"]*irradiance
    convection = card["convection_W_m2K"]*(temperature-row["air_K"])
    sky, ground = view_factors(card) if radiative else (0., 0.)
    sky_out = SIGMA*sky*temperature**4
    sky_in = SIGMA*sky*row["sky_K"]**4
    ground_out = SIGMA*ground*temperature**4
    ground_in = SIGMA*ground*row["ground_K"]**4
    rad_out, rad_in = sky_out+ground_out, sky_in+ground_in
    dc = area*dc_density
    bus = dc*card["wiring_efficiency"]
    raw_ac = bus*card["inverter_efficiency"]
    exported = min(raw_ac, card["inverter_W"])
    powers = dict(zip(CHANNELS, (area*irradiance, area*absorbed, area*(irradiance-absorbed), dc,
                  area*convection, area*rad_out, area*rad_in, area*sky_out, area*sky_in,
                  area*ground_out, area*ground_in, raw_ac, exported, raw_ac-exported,
                  card["fan_W"], exported-card["fan_W"], dc-bus, bus-raw_ac,
                  area*(absorbed+dc_density+abs(convection)+rad_out+rad_in))))
    net = absorbed-dc_density-convection-rad_out+rad_in
    require(all(math.isfinite(value) for value in (*powers.values(), net)), "nonfinite independent rates")
    return net, powers


def equilibrium(card, row, radiative):
    low, high = card["temperature_domain_K"]
    f_low = rates(card, row, low, radiative)[0]
    f_high = rates(card, row, high, radiative)[0]
    require(f_low >= 0 and f_high <= 0, "independent steady root not bracketed by declared temperature domain")
    if f_low == 0:
        return low
    if f_high == 0:
        return high
    for _ in range(100):
        middle = (low+high)/2
        if middle == low or middle == high:
            return min((low, high), key=lambda value: abs(rates(card, row, value, radiative)[0]))
        value = rates(card, row, middle, radiative)[0]
        if value == 0:
            return middle
        if value > 0:
            low = middle
        else:
            high = middle
    raise AssertionError("independent root iteration budget exceeded")


def independent_simulate(card, forcing, arm, step=HEUN_STEP_S):
    """Own explicit Heun trajectory and own equilibrium bisection.

    Every signed/gross channel uses the two Heun stage states. Convection
    absolute value is integrated instantaneously for the gross denominator.
    Steady arms are massless comparisons: incoming temperature is recorded,
    then each row jumps to equilibrium with effective capacity/storage zero.
    """
    require(arm in ARMS and 0 < step <= 0.5, "supported independent arm/step required")
    radiative, transient = arm.endswith("radiative"), arm.startswith("transient")
    capacity = card["heat_capacity_J_m2K"] if transient else 0.
    area = card["aperture_m2"]
    temperature = forcing["initial_temperature_K"]
    initial, time = temperature, 0.
    low, high = card["temperature_domain_K"]
    require(low <= temperature <= high, "independent initial temperature outside domain")
    totals = {key: [] for key in CHANNELS}
    segments, temperatures, total_steps = [], [initial], 0
    for index, row in enumerate(forcing["rows"]):
        duration, before = row["duration_s"], temperature
        target = equilibrium(card, row, radiative)
        count = math.ceil(duration/step) if transient else 0
        integrated = {key: [] for key in CHANNELS}
        if transient:
            dt = duration/count
            for _ in range(count):
                first, q0 = rates(card, row, temperature, radiative)
                predictor = temperature+dt*first/capacity
                require(low <= predictor <= high, "independent Heun predictor outside domain")
                second, q1 = rates(card, row, predictor, radiative)
                temperature += dt*(first+second)/(2*capacity)
                require(low <= temperature <= high, "independent Heun state outside domain")
                for key in CHANNELS:
                    integrated[key].append(dt*(q0[key]+q1[key])/2)
        else:
            temperature = target
            _, power = rates(card, row, temperature, radiative)
            for key in CHANNELS:
                integrated[key].append(duration*power[key])
        ledger = {key: math.fsum(values) for key, values in integrated.items()}
        stored = capacity*area*(temperature-before)
        balance = ledger["absorbed_J"]-ledger["dc_J"]-ledger["convection_J"]-ledger["radiation_outgoing_J"]+ledger["radiation_incoming_J"]-stored
        require(abs(balance) <= CLOSURE_GATE*max(1., ledger["thermal_throughput_J"]), "independent thermal energy closure differs")
        for key in CHANNELS:
            totals[key].append(ledger[key])
        segments.append({"index": index, "start_s": time, "end_s": time+duration, "duration_s": duration,
                         "start_temperature_K": before, "end_temperature_K": temperature,
                         "equilibrium_temperature_K": target, "integration_steps": count,
                         **ledger, "storage_J": stored, "balance_residual_J": balance})
        time += duration
        total_steps += count
        temperatures.append(temperature)
    summary = {key: math.fsum(values) for key, values in totals.items()}
    stored = capacity*area*(temperature-initial)
    summary.update(duration_s=time, initial_temperature_K=initial, final_temperature_K=temperature,
                   min_temperature_K=min(temperatures), max_temperature_K=max(temperatures),
                   integration_steps=total_steps, effective_heat_capacity_J_m2K=capacity,
                   storage_J=stored,
                   balance_residual_J=summary["absorbed_J"]-summary["dc_J"]-summary["convection_J"]-summary["radiation_outgoing_J"]+summary["radiation_incoming_J"]-stored)
    return {"segments": segments, "summary": summary}


def check_ledger(record, card, start, end, transient, label):
    """Independent arithmetic identities at thermal and electrical boundaries."""
    gross = max(1., abs(number(record["thermal_throughput_J"])), abs(number(record["storage_J"])))
    residuals = {
        "optical": math.fsum((record["incident_J"], -record["absorbed_J"], -record["unabsorbed_J"])),
        "radiation_out": math.fsum((record["radiation_outgoing_J"], -record["sky_outgoing_J"], -record["ground_outgoing_J"])),
        "radiation_in": math.fsum((record["radiation_incoming_J"], -record["sky_incoming_J"], -record["ground_incoming_J"])),
        "electrical_loss": math.fsum((record["dc_J"], -record["wiring_loss_J"], -record["inverter_loss_J"], -record["ac_raw_J"])),
        "clipping": math.fsum((record["ac_raw_J"], -record["export_J"], -record["clipping_J"])),
        "external_fan": math.fsum((record["export_J"], -record["fan_J"], -record["net_export_J"])),
        "storage": record["storage_J"]-(card["heat_capacity_J_m2K"]*card["aperture_m2"]*(end-start) if transient else 0.),
        "thermal": math.fsum((record["absorbed_J"], -record["dc_J"], -record["convection_J"],
                               -record["radiation_outgoing_J"], record["radiation_incoming_J"], -record["storage_J"]))}
    residuals["reported_balance"] = record["balance_residual_J"]-residuals["thermal"]
    require(all(abs(value) <= CLOSURE_GATE*gross for value in residuals.values()), label+": thermal/electrical conservation differs")
    for key in CHANNELS:
        number(record[key])
        if key not in ("convection_J", "net_export_J"):
            require(record[key] >= -CLOSURE_GATE*gross, label+": negative gross outgoing/incoming channel "+key)
    return max(abs(value)/gross for value in residuals.values())


def compare_result(card, forcing, arm, step, actual):
    """Compare one retained steady/fine-RK4 arm to independently solved physics."""
    require(actual["schema"] == "en01-radiative-transient-pv/1.0.1" and actual["arm"] == arm and
            actual["step_s"] == step and actual["input_sha256"] == {"card": sha(canonical(card)), "forcing": sha(canonical(forcing))},
            "model result identity/input differs")
    check_event_metadata(actual, forcing, arm, step)
    expected = independent_simulate(card, forcing, arm)
    require(len(actual["segments"]) == len(expected["segments"]), "all forcing segments required")
    temperature_errors, energy_errors, closures = [], [], []
    transient = arm.startswith("transient")
    paired_records = [(actual["summary"], expected["summary"]), *zip(actual["segments"], expected["segments"])]
    for index, (record, reference) in enumerate(paired_records):
        label = arm+("/summary" if index == 0 else "/segment-"+str(index-1))
        temperature_fields = (("initial_temperature_K", "final_temperature_K", "min_temperature_K", "max_temperature_K")
                              if index == 0 else ("start_temperature_K", "end_temperature_K", "equilibrium_temperature_K"))
        for key in temperature_fields:
            difference = abs(number(record[key])-reference[key])
            require(difference <= TEMPERATURE_GATE_K, label+": independent temperature differs: "+key)
            temperature_errors.append(difference)
        gross = max(1., abs(reference["thermal_throughput_J"]), abs(reference["storage_J"]))
        for key in (*CHANNELS, "storage_J", "balance_residual_J"):
            difference = abs(number(record[key])-reference[key])/gross
            require(difference <= ENERGY_GATE, label+": independent gross-normalized energy differs: "+key)
            energy_errors.append(difference)
        require(abs(number(record["duration_s"])-reference["duration_s"]) <= 1e-9, label+": duration differs")
        if index:
            require(record["index"] == index-1 and abs(record["start_s"]-reference["start_s"]) <= 1e-9 and
                    abs(record["end_s"]-reference["end_s"]) <= 1e-9, label+": segment identity/clock differs")
            expected_steps = math.ceil(forcing["rows"][index-1]["duration_s"]/step) if transient else 0
            require(type(record["integration_steps"]) is int and record["integration_steps"] == expected_steps, label+": primary integration count differs")
            start, end = record["start_temperature_K"], record["end_temperature_K"]
        else:
            require(number(record["effective_heat_capacity_J_m2K"]) == (card["heat_capacity_J_m2K"] if transient else 0.), label+": effective capacity differs")
            require(record["integration_steps"] == math.fsum(segment["integration_steps"] for segment in actual["segments"]), label+": step denominator differs")
            for key in (*CHANNELS, "storage_J", "balance_residual_J"):
                require(abs(record[key]-math.fsum(segment[key] for segment in actual["segments"])) <= CLOSURE_GATE*gross, label+": segment ledger sum differs: "+key)
            start, end = record["initial_temperature_K"], record["final_temperature_K"]
        closures.append(check_ledger(record, card, start, end, transient, label))
    return {"temperature_comparisons": len(temperature_errors), "energy_comparisons": len(energy_errors),
            "maximum_temperature_difference_K": max(temperature_errors, default=0.),
            "maximum_gross_normalized_energy_difference": max(energy_errors, default=0.),
            "maximum_gross_normalized_conservation_residual": max(closures, default=0.),
            "independent_heun_step_s": HEUN_STEP_S if transient else None,
            "independent_integration_steps": expected["summary"]["integration_steps"]}


def check_event_metadata(result, forcing, arm, step):
    """Audit primary counters without copying or event-aligning its solver.

    Coincident labels can share one cut, and a boundary contact need not add an
    internal step. Counts are therefore not equated with extra internal steps.
    """
    transient = arm.startswith("transient")
    segments, summary = result["segments"], result["summary"]
    require(len(segments) == len(forcing["rows"]), "event metadata lacks forcing segments")
    for record in [summary, *segments]:
        require(type(record["integration_steps"]) is int and record["integration_steps"] >= 0 and
                type(record["internal_substeps"]) is int and record["internal_substeps"] >= record["integration_steps"],
                "primary outer/internal step counters differ")
        counts = record["event_counts"]
        require(type(counts) is dict and set(counts) == set(EVENT_KEYS) and
                all(type(value) is int and value >= 0 for value in counts.values()), "typed primary event counters required")
        if not transient:
            require(record["integration_steps"] == record["internal_substeps"] == 0 and
                    not any(counts.values()), "steady arm acquired dynamic event steps")
    for segment, row in zip(segments, forcing["rows"]):
        outer = math.ceil(row["duration_s"]/step) if transient else 0
        require(segment["integration_steps"] == outer, "primary outer grid changed")
    for key in ("integration_steps", "internal_substeps"):
        require(summary[key] == sum(segment[key] for segment in segments), "summary primary step counters do not close")
    for key in EVENT_KEYS:
        require(summary["event_counts"][key] == sum(segment["event_counts"][key] for segment in segments),
                "summary primary event counters do not close")


def check_refinement(coarse, fine):
    """Arithmetic audit of retained primary paths, without another model run."""
    temperature_errors = [abs(coarse["summary"][key]-fine["summary"][key]) for key in
                          ("initial_temperature_K", "final_temperature_K", "min_temperature_K", "max_temperature_K")]
    energy_errors = []
    pairs = [(coarse["summary"], fine["summary"]), *zip(coarse["segments"], fine["segments"])]
    for index, (a, b) in enumerate(pairs):
        if index:
            temperature_errors.extend(abs(a[key]-b[key]) for key in
                                      ("start_temperature_K", "end_temperature_K", "equilibrium_temperature_K"))
        gross = max(1., abs(a["thermal_throughput_J"]), abs(b["thermal_throughput_J"]), abs(a["storage_J"]), abs(b["storage_J"]))
        energy_errors.extend(abs(a[key]-b[key])/gross for key in (*CHANNELS, "storage_J", "balance_residual_J"))
    return max(temperature_errors), max(energy_errors)


def read_json(raw):
    require(type(raw) is bytes and len(raw) <= 16_000_000, "bounded frozen JSON bytes required")
    def unique(pairs):
        value = {}
        for key, item in pairs:
            require(key not in value, "duplicate JSON key")
            value[key] = item
        return value
    result = json.loads(raw, object_pairs_hook=unique)
    canonical(result)
    return result


def capture_status(succeeded, failed, logical_count, primary_passed):
    arithmetic = succeeded == 256 and failed == 0 and logical_count == 128
    status = ("PASS_INDEPENDENT_PV_HEAT_ENERGY_RECONSTRUCTION" if arithmetic and primary_passed else
              "INDEPENDENT_RECONSTRUCTION_PASS_PRIMARY_GATES_FAILED" if arithmetic else
              "INCOMPLETE_INDEPENDENT_RECONSTRUCTION_RETAINED")
    return {"status": status, "arithmetic_reconstruction_pass": arithmetic,
            "all_primary_numerical_gates_passed": bool(primary_passed)}


def capture_check(matrix_path, result_path, freeze_path, expected_matrix, expected_result, expected_freeze):
    raw_matrix, raw_result, raw_freeze = matrix_path.read_bytes(), result_path.read_bytes(), freeze_path.read_bytes()
    for raw, expected, label in ((raw_matrix, expected_matrix, "matrix"), (raw_result, expected_result, "result"), (raw_freeze, expected_freeze, "freeze")):
        require(type(expected) is str and re.fullmatch(r"[a-f0-9]{64}", expected) and sha(raw) == expected,
                "externally reviewed "+label+" raw binding differs")
    frozen, stage = read_json(raw_freeze), freeze_path.parent.resolve()
    mandatory = {"pv_thermal.py", "tests/test_pv_thermal.py", "study.py", "independent_check.py", "basecard.json", "matrix.json", "protocol.json", "reference.md", "README.md", "deviation.md"}
    require(type(frozen.get("files")) is dict and mandatory <= set(frozen["files"]), "source freeze lacks mandatory inputs")
    for name, expected in frozen["files"].items():
        require(type(name) is str and not Path(name).is_absolute() and ".." not in Path(name).parts, "unsupported frozen locator")
        path = (stage/name).resolve()
        require(path.is_relative_to(stage) and sha(path.read_bytes()) == expected, "frozen file changed: "+name)
    require(matrix_path.resolve() == stage/"matrix.json" and frozen["files"]["matrix.json"] == expected_matrix and
            sha(Path(__file__).read_bytes()) == frozen["files"]["independent_check.py"], "checker/matrix is not the frozen version")
    matrix, actual = read_json(raw_matrix), read_json(raw_result)
    require(actual["schema"] == "en01-radiative-transient-pv-study/1.0.1" and
            actual["study_id"] == matrix["study_id"] == "EN01-radiative-transient-pv-v1.0.1" and
            actual["source_freeze_sha256"] == expected_freeze and actual["source_files_sha256"] == frozen["files"] and
            actual["matrix_sha256"] == expected_matrix and actual["protocol_sha256"] == frozen["files"]["protocol.json"], "study source identity differs")
    require(actual["evidence_class"] == "authored_software_sensitivity" and actual["empirical_validation"] is False and
            actual["independent_measured_datasets_admitted"] == 0 and actual["annual_yield_estimate"] is None, "evidence boundary changed")
    cases = matrix["cases"]
    require(len(cases) == 32 and len({case["case_id"] for case in cases}) == 32 and
            actual["scheduled_cases"] == 32 and actual["scheduled_logical_arms"] == 128 and
            actual["scheduled_rows"] == actual["attempted_rows"] == len(actual["rows"]) == 256, "complete registered denominator differs")
    expected_slots = [(case, arm, step) for case in cases for arm in ARMS
                      for step in ((5, 2.5, 1.25) if arm.startswith("transient") else (None,))]
    checked, errors, succeeded, failed = [], [], 0, 0
    coarse_closures = []
    for row, (case, arm, step) in zip(actual["rows"], expected_slots):
        identity = f"{case['case_id']}:{arm}:"+("steady" if step is None else f"step-{step:g}s")
        require(row["slot_id"] == identity and row["case_id"] == case["case_id"] and row["profile_id"] == case["profile_id"] and
                row["arm"] == arm and row["step_s"] == step, "scheduled slot identity/order differs")
        if row["status"] == "error":
            require(type(row["error_type"]) is str and row["error_type"] and type(row["reason"]) is str, "typed failed slot cause required")
            failed += 1
            errors.append({"slot_id": identity, "type": row["error_type"], "reason": row["reason"]})
            continue
        require(row["status"] == "succeeded", "unsupported result status")
        succeeded += 1
        result = row["result"]
        require(result["source_sha256"] == frozen["files"]["pv_thermal.py"] and
                result["schema"] == "en01-radiative-transient-pv/1.0.1" and result["arm"] == arm and result["step_s"] == step and
                result["input_sha256"] == {"card": sha(canonical(case["card"])), "forcing": sha(canonical(case["forcing"]))},
                "selected model implementation/input differs")
        require(len(result["segments"]) == len(case["forcing"]["rows"]), "primary segment denominator differs")
        check_event_metadata(result, case["forcing"], arm, step)
        if step is None or step == 1.25:
            checked.append({"slot_id": identity, **compare_result(case["card"], case["forcing"], arm, step, result)})
        else:
            # Coarse paths are not rerun. Independently audit their retained
            # balances; their error against fine RK4 remains visible below.
            for record in result["segments"]:
                coarse_closures.append(check_ledger(record, case["card"], record["start_temperature_K"], record["end_temperature_K"], True, identity))
            summary = result["summary"]
            coarse_closures.append(check_ledger(summary, case["card"], summary["initial_temperature_K"], summary["final_temperature_K"], True, identity))
    require(actual["succeeded_rows"] == succeeded and actual["failed_rows"] == failed, "success/failure denominator differs")
    require(len(actual["energy_balance_checks"]) == 256 and len(actual["refinement_checks"]) == 128 and
            len(actual["paired_analysis"]["contrasts"]) == 128 and
            len(actual["paired_analysis"]["equal_irradiation_history"]) == 32 and
            len(actual["paired_analysis"]["night_mechanism"]) == 32, "retained diagnostic/contrast denominator differs")
    for entry, row in zip(actual["energy_balance_checks"], actual["rows"]):
        require(entry["slot_id"] == row["slot_id"], "primary balance-check slot differs")
        if row["status"] == "error":
            require(entry["status"] == "unavailable", "failed balance check was promoted")
        else:
            records = [row["result"]["summary"], *row["result"]["segments"]]
            maximum = max(abs(record["balance_residual_J"])/max(1., abs(record["thermal_throughput_J"]), abs(record["storage_J"])) for record in records)
            require(entry["record_count"] == len(records) and entry["support"] == CLOSURE_GATE and
                    abs(entry["maximum_gross_normalized_residual"]-maximum) <= 1e-12 and
                    entry["status"] == ("passed" if maximum <= CLOSURE_GATE else "failed"), "primary balance-check arithmetic differs")
    lookup = {(row["case_id"], row["arm"], row["step_s"]): row for row in actual["rows"]}
    expected_refinements = [(case, arm, step) for case in cases for arm in ARMS[2:] for step in (5, 2.5)]
    for entry, (case, arm, step) in zip(actual["refinement_checks"], expected_refinements):
        require(entry["case_id"] == case["case_id"] and entry["arm"] == arm and entry["coarse_step_s"] == step and
                entry["reference_step_s"] == 1.25 and entry["temperature_support_K"] == TEMPERATURE_GATE_K and
                entry["energy_gross_normalized_support"] == 1e-6, "primary refinement identity/gate differs")
        coarse, fine = lookup[case["case_id"], arm, step], lookup[case["case_id"], arm, 1.25]
        if coarse["status"] == fine["status"] == "succeeded":
            t_error, e_error = check_refinement(coarse["result"], fine["result"])
            require(abs(entry["maximum_temperature_difference_K"]-t_error) <= 1e-12 and
                    abs(entry["maximum_gross_normalized_energy_difference"]-e_error) <= 1e-12 and
                    entry["status"] == ("passed" if t_error <= TEMPERATURE_GATE_K and e_error <= 1e-6 else "failed"),
                    "retained primary refinement arithmetic differs")
        else:
            require(entry["status"] == "unavailable", "failed primary refinement was promoted")
    counts = {family: {status: len([entry for entry in actual[family] if entry["status"] == status])
                      for status in ("passed", "failed", "unavailable")}
              for family in ("energy_balance_checks", "refinement_checks")}
    primary_passed = succeeded == 256 and failed == 0 and all(
        entry["status"] == "passed" for family in counts for entry in actual[family])
    require(actual["status"] == ("complete" if primary_passed else "retained_failures_or_numerical_gate_not_satisfied"),
            "primary overall status contradicts retained gates")
    verdict = capture_status(succeeded, failed, len(checked), primary_passed)
    return {**verdict, "checker_sha256": sha(Path(__file__).read_bytes()),
            "source_freeze_sha256": expected_freeze, "matrix_sha256": expected_matrix, "first_result_sha256": expected_result,
            "frozen_files_checked": len(frozen["files"]), "scheduled_rows": 256, "retained_successful_rows": succeeded,
            "retained_failed_rows": failed, "logical_arms_independently_solved": len(checked),
            "primary_refinement_records_independently_audited": 128,
            "primary_balance_records_independently_audited": 256, "primary_gate_counts": counts,
            "retained_run_errors": errors,
            "temperature_comparisons": math.fsum(item["temperature_comparisons"] for item in checked),
            "energy_comparisons": math.fsum(item["energy_comparisons"] for item in checked),
            "maximum_temperature_difference_K": max((item["maximum_temperature_difference_K"] for item in checked), default=0.),
            "maximum_gross_normalized_energy_difference": max((item["maximum_gross_normalized_energy_difference"] for item in checked), default=0.),
            "maximum_gross_normalized_conservation_residual": max([*coarse_closures, *(item["maximum_gross_normalized_conservation_residual"] for item in checked)], default=0.),
            "temperature_absolute_gate_K": TEMPERATURE_GATE_K, "energy_gross_normalized_gate": ENERGY_GATE,
            "independent_transient_method": "Explicit Heun at fixed maximum0.25s, separately coded from primaryRK4; each forcing boundary aligned exactly.",
            "independent_steady_method": "Separate monotone net-heat bisection in declared Kelvin domain.",
            "project_implementation_imports": False, "per_logical_arm": checked,
            "correction_lineage": "Numerical v1.0.1 correction on the previously inspected v1 conditions; no additional independent confirmation. Independent Heun remains fixed0.25s and is not event-aligned with primaryRK4.",
            "scope": "Declared authored shortwave/DC/convection/two-face-longwave/storage/electrical numerical reconstruction only. No parameter calibration, empirical validation, annual yield, additional independence, physical model-error bound or paper validation reproduction."}


def analytic_convection(card, row, initial, duration):
    """Independent exact RC fixture while the electrical temperature factor >0."""
    light = row["G_W_m2"] if row["G_W_m2"] > 125 else .008*row["G_W_m2"]**2
    p = card["efficiency"]*light
    h, gamma, c = card["convection_W_m2K"], card["gamma_per_K"], card["heat_capacity_J_m2K"]
    loss = h+p*gamma
    require(loss > 0, "stable authored RC fixture required")
    target = (card["absorptance"]*row["G_W_m2"]-p+p*gamma*REFERENCE_K+h*row["air_K"])/loss
    tau = c/loss
    end = target+(initial-target)*math.exp(-duration/tau)
    integral_temperature = target*duration+(initial-target)*tau*(-math.expm1(-duration/tau))
    dc_energy = card["aperture_m2"]*p*((1-gamma*REFERENCE_K)*duration+gamma*integral_temperature)
    convection = card["aperture_m2"]*h*(integral_temperature-row["air_K"]*duration)
    return end, dc_energy, convection


def authored_card():
    return {"aperture_m2": 1., "absorptance": .9, "efficiency": .2, "gamma_per_K": -.004,
            "wiring_efficiency": .98, "inverter_efficiency": .97, "inverter_W": 185., "fan_W": 0.,
            "tilt_deg": 30., "emissivity_front": .9, "emissivity_back": .8,
            "heat_capacity_J_m2K": 4000., "convection_W_m2K": 30., "temperature_domain_K": [223.15, 393.15]}


def self_test():
    """Authored cases only; no registered card, matrix or output is opened."""
    card = authored_card()
    row = {"duration_s": 600., "G_W_m2": 1000., "air_K": 298.15, "sky_K": 278.15, "ground_K": 298.15}
    forcing = {"initial_temperature_K": 290., "rows": [row]}
    checks, worst_t, worst_energy = 0, 0., 0.
    for irradiance in (0., 100., 125., 1000.):
        test = dict(row, G_W_m2=irradiance)
        result = independent_simulate(card, {**forcing, "rows": [test]}, "transient_convection")
        exact_t, exact_dc, exact_conv = analytic_convection(card, test, forcing["initial_temperature_K"], test["duration_s"])
        difference = abs(result["summary"]["final_temperature_K"]-exact_t)
        require(difference < TEMPERATURE_GATE_K, "authored RC temperature gate exceeded")
        worst_t = max(worst_t, difference)
        gross = max(1., result["summary"]["thermal_throughput_J"])
        for key, expected in (("dc_J", exact_dc), ("convection_J", exact_conv)):
            error = abs(result["summary"][key]-expected)/gross
            require(error < ENERGY_GATE, "authored RC integrated channel gate exceeded")
            worst_energy = max(worst_energy, error)
            checks += 1
        checks += 1
    # Radiation convergence and dark-sky cooling, independent of an RK4 model.
    dark = {"initial_temperature_K": 298.15, "rows": [dict(row, G_W_m2=0.)]}
    for arm in ("transient_radiative", "steady_radiative"):
        coarse = independent_simulate(card, dark, arm, .25)
        finer = independent_simulate(card, dark, arm, .125)
        difference = abs(coarse["summary"]["final_temperature_K"]-finer["summary"]["final_temperature_K"])
        require(difference < TEMPERATURE_GATE_K and coarse["summary"]["final_temperature_K"] < row["air_K"], "authored radiative cooling/convergence differs")
        require(coarse["summary"]["convection_J"] < 0 and coarse["summary"]["radiation_outgoing_J"] > 0 and
                coarse["summary"]["radiation_incoming_J"] > 0, "signed/gross nighttime channels differ")
        worst_t = max(worst_t, difference)
        for key in CHANNELS:
            error = abs(coarse["summary"][key]-finer["summary"][key])/max(1., coarse["summary"]["thermal_throughput_J"])
            require(error < ENERGY_GATE, "authored radiation integrated-channel convergence differs")
            worst_energy = max(worst_energy, error)
            checks += 1
        checks += 2
    for tilt, expected in ((0., (.9, .8)), (90., (.85, .85))):
        factors = view_factors(dict(card, tilt_deg=tilt))
        require(all(abs(a-b) < 1e-14 for a, b in zip(factors, expected)), "authored two-face view-factor oracle differs")
        checks += 2
    for arguments, expected in (((256, 0, 128, True), (True, True)),
                                ((256, 0, 128, False), (True, False)),
                                ((255, 1, 127, False), (False, False))):
        status = capture_status(*arguments)
        require((status["arithmetic_reconstruction_pass"], status["all_primary_numerical_gates_passed"]) == expected,
                "typed primary gate failure was lost or promoted")
        checks += 1
    # Authored metadata only: two coincident event labels share one extra cut.
    metadata = {"segments": [{"integration_steps": 12, "internal_substeps": 13,
                              "event_counts": {"air_zero": 1, "ac_clipping": 1, "dc_floor": 0}}],
                "summary": {"integration_steps": 12, "internal_substeps": 13,
                            "event_counts": {"air_zero": 1, "ac_clipping": 1, "dc_floor": 0}}}
    check_event_metadata(metadata, {"rows": [{"duration_s": 60.}]}, "transient_radiative", 5)
    checks += 1
    for mutate in (lambda value: value["summary"]["event_counts"].update(air_zero=True),
                   lambda value: value["summary"].update(internal_substeps=12)):
        invalid = deepcopy(metadata)
        mutate(invalid)
        try:
            check_event_metadata(invalid, {"rows": [{"duration_s": 60.}]}, "transient_radiative", 5)
        except AssertionError:
            checks += 1
        else:
            raise AssertionError("malformed event metadata accepted")
    # Explicit quarter-second choice tested above: no adaptation on main data.
    return {"status": "PASS_AUTHORED_HEUN_FIXTURES_ONLY", "checks": checks,
            "fixed_heun_step_s": HEUN_STEP_S, "temperature_gate_K": TEMPERATURE_GATE_K,
            "energy_gate_per_gross_thermal_throughput": ENERGY_GATE,
            "largest_authored_temperature_difference_K": worst_t,
            "largest_authored_normalized_channel_difference": worst_energy,
            "registered_matrix_rows_loaded": 0, "project_implementation_imports": False,
            "scope": "Authored RC analytic, radiative refinement/nighttime and two-face-factor numerical fixtures only; no physical measurement or model-error bound."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--matrix", type=Path)
    parser.add_argument("--result", type=Path)
    parser.add_argument("--freeze", type=Path)
    parser.add_argument("--expected-matrix-sha256")
    parser.add_argument("--expected-result-sha256")
    parser.add_argument("--expected-freeze-sha256")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.self_test:
        require(not any((args.matrix, args.result, args.freeze, args.out)), "authored self-test cannot read capture inputs")
        result = self_test()
    else:
        require(all((args.matrix, args.result, args.freeze)), "explicit reviewed capture paths required")
        try:
            result = capture_check(args.matrix, args.result, args.freeze, args.expected_matrix_sha256,
                                   args.expected_result_sha256, args.expected_freeze_sha256)
        except Exception as exc:
            result = {"status": "FAIL_INDEPENDENT_PV_RECONSTRUCTION", "checker_sha256": sha(Path(__file__).read_bytes()),
                      "error_type": type(exc).__name__, "reason": str(exc), "project_implementation_imports": False,
                      "expected_matrix_sha256": args.expected_matrix_sha256,
                      "expected_result_sha256": args.expected_result_sha256, "expected_freeze_sha256": args.expected_freeze_sha256,
                      "scope": "Retained first failed check; no full numerical or physical-validation PASS."}
    if args.out:
        with args.out.open("xb") as stream:
            stream.write(canonical(result)+b"\n")
    print(canonical(result).decode())
    return 1 if (result["status"].startswith("FAIL") or
                 result.get("arithmetic_reconstruction_pass") is False or
                 result.get("all_primary_numerical_gates_passed") is False) else 0


if __name__ == "__main__":
    raise SystemExit(main())
