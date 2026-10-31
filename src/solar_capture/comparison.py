"""Matched-boundary comparisons; whole-scenario failures stay in the ledger."""

from collections import defaultdict
import math
import random

from .model import CLAIM, digest, fields, number, simulate, validate_design, validate_scenario


def interval(values, seed, draws):
    """Percentile bootstrap over SITE means, never over hourly observations."""
    if len(values) < 2:
        return None
    rng = random.Random(seed)
    estimates = sorted(math.fsum(rng.choices(values, k=len(values))) / len(values) for _ in range(draws))
    return [estimates[int(.025 * (draws - 1))], estimates[int(.975 * (draws - 1))]]


def compare(scenario_set, designs, protocol):
    fields(protocol, "baseline_id max_mass_kg_m2 bootstrap_seed bootstrap_draws")
    number(protocol["max_mass_kg_m2"], 0, 100, "maximum mass")
    for k in ["bootstrap_seed", "bootstrap_draws"]:
        if type(protocol[k]) is not int:
            raise ValueError("Integer bootstrap options required")
    number(protocol["bootstrap_draws"], 100, 100000, "bootstrap draws")
    if not scenario_set or not designs:
        raise ValueError("Scenarios and designs required")
    for s in scenario_set:
        validate_scenario(s)
    for d in designs:
        validate_design(d)
    if len({s["scenario_id"] for s in scenario_set}) != len(scenario_set):
        raise ValueError("Duplicate scenario identity")
    if len({(s["site_id"], s["year"]) for s in scenario_set}) != len(scenario_set):
        raise ValueError("Duplicate site-year unit")
    if len({d["design_id"] for d in designs}) != len(designs):
        raise ValueError("Duplicate design identity")
    by_id = {d["design_id"]: d for d in designs}
    if protocol["baseline_id"] not in by_id:
        raise ValueError("Unknown baseline")
    baseline = by_id[protocol["baseline_id"]]
    rows, constraints = [], {}
    for d in designs:
        violations = [k for k in ["aperture_m2", "land_m2", "inverter_W", "inverter_efficiency", "dc_loss"] if d[k] != baseline[k]]
        if d["mass_kg_m2"] > protocol["max_mass_kg_m2"]:
            violations.append("mass_kg_m2")
        constraints[d["design_id"]] = violations
    for s in scenario_set:
        for d in designs:
            row = {"scenario_id": s["scenario_id"], "site_id": s["site_id"], "year": s["year"], "design_id": d["design_id"]}
            if constraints[d["design_id"]]:
                rows.append({**row, "status": "infeasible", "reasons": constraints[d["design_id"]], "summary": None})
                continue
            try:
                summary = simulate(s, d)["summary"]
                rows.append({**row, "status": "valid" if summary["complete_year"] else "incomplete",
                             "reasons": [] if summary["complete_year"] else ["incomplete annual weather"], "summary": summary})
            except ValueError as exc:
                rows.append({**row, "status": "failed", "reasons": [str(exc)], "summary": None})
    effects = []
    base_rows = {r["scenario_id"]: r for r in rows if r["design_id"] == baseline["design_id"]}
    for d in designs:
        groups, paired, relative = defaultdict(list), [], []
        arm_rows = [r for r in rows if r["design_id"] == d["design_id"]]
        for row in arm_rows:
            base = base_rows[row["scenario_id"]]
            if row["status"] == base["status"] == "valid":
                delta = row["summary"]["annual_kWh_m2"] - base["summary"]["annual_kWh_m2"]
                groups[row["site_id"]].append(delta); paired.append(delta)
                b = base["summary"]["annual_kWh_m2"]
                if b != 0:
                    relative.append(100 * delta / abs(b))
        means = [math.fsum(v) / len(v) for v in groups.values()]
        full = len(paired) == len(scenario_set)
        effects.append({"design_id": d["design_id"], "scheduled_count": len(scenario_set), "attempted_count": sum(r["status"] != "infeasible" for r in arm_rows),
            "valid_count": sum(r["status"] == "valid" for r in arm_rows), "paired_count": len(paired), "site_count": len(groups),
            "status": "reported" if full else "not_reported", "conditional_complete_case_mean_kWh_m2": math.fsum(paired) / len(paired) if paired else None,
            "mean_site_delta_kWh_m2": math.fsum(means) / len(means) if full else None,
            "mean_relative_percent": math.fsum(relative) / len(relative) if full and len(relative) == len(paired) else None,
            "site_bootstrap_95": interval(means, protocol["bootstrap_seed"], protocol["bootstrap_draws"]) if full else None,
            "limitations": [CLAIM, "Few invented sites; bootstrap interval is conditional on this synthetic sample, not population evidence."]})
    return {"schema_version": "0.1.0", "claim": CLAIM, "protocol_sha256": digest(protocol),
            "scenario_sha256": {s["scenario_id"]: digest(s) for s in scenario_set},
            "design_sha256": {d["design_id"]: digest(d) for d in designs}, "rows": rows, "effects": effects}
