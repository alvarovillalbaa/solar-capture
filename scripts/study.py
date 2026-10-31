"""Frozen EN-01 study runner. First outputs are exclusive writes; replay is read-only."""

from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import time

from solar_capture import compare
from solar_capture.comparison import interval
from solar_capture.cli import load
from solar_capture.fixtures import design, scenario, stress
from solar_capture.model import CLAIM, digest, encoded

ROOT = Path(__file__).resolve().parents[1]


def check_freeze():
    freeze = load(ROOT / "protocols/freeze.json")
    for name, sha in freeze["files"].items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != sha:
            raise ValueError("Frozen input changed: " + name)
    return freeze


def evaluate(stage):
    p = load(ROOT / "protocols/study.json")
    ds = load(ROOT / "configs/designs.json")
    options = p["comparison"]
    if stage == "pilot":
        ss = [scenario(site, 2020, days=7) for site in p["sites"]]
        # Pilot checks short-window physics; annual effects intentionally absent.
        comparison = compare(ss, ds, options)
        return {"claim": CLAIM, "comparison": comparison, "selected_id": None}
    check_freeze()
    dev = [scenario(site, year) for site, year in p["development"]]
    search = compare(dev, ds, options)
    admissible = [r for r in search["effects"] if r["status"] == "reported" and r["design_id"] != options["baseline_id"]]
    if not admissible:
        raise ValueError("No complete feasible development arm")
    selected = sorted(admissible, key=lambda x: (-x["mean_site_delta_kWh_m2"], x["design_id"]))[0]["design_id"]
    chosen = next(d for d in ds if d["design_id"] == selected)
    holdout = [scenario(site, year) for site, year in p["holdout"]]
    # Retain every registered held-out arm for descriptive factorial diagnostics.
    confirmation = compare(holdout, ds, options)
    primary = next(x for x in confirmation["effects"] if x["design_id"] == selected)
    fixed = []
    for d in [design(), chosen]:
        d = deepcopy(d); d["thermal_feedback"] = False; fixed.append(d)
    optical_only = compare(holdout, fixed, options)
    counterfactual = next(x for x in optical_only["effects"] if x["design_id"] == selected)
    interaction = primary["mean_site_delta_kWh_m2"] - counterfactual["mean_site_delta_kWh_m2"]
    def deltas(comparison):
        rows = {(r["scenario_id"], r["design_id"]): r["summary"] for r in comparison["rows"]}
        return {s["scenario_id"]: rows[s["scenario_id"], selected]["annual_kWh_m2"] - rows[s["scenario_id"], "baseline"]["annual_kWh_m2"] for s in holdout}
    coupled_deltas, optical_deltas = deltas(confirmation), deltas(optical_only)
    interactions = {}
    for s in holdout:
        interactions.setdefault(s["site_id"], []).append(coupled_deltas[s["scenario_id"]] - optical_deltas[s["scenario_id"]])
    interaction_means = [math.fsum(v) / len(v) for v in interactions.values()]
    stresses = {}
    for name in p["stresses"]:
        altered = [stress(s, name) for s in holdout]
        stresses[name] = compare(altered, [design(), chosen], options)
    sensitivity = {}
    for name, h_scale, loss, b_shift, alpha_shift in p["parameter_corners"]:
        arms = []
        for d in [design(), chosen]:
            d = deepcopy(d)
            d.update(h0_W_m2K=d["h0_W_m2K"] * h_scale, dc_loss=loss,
                     iam_b0=max(0, d["iam_b0"] + b_shift), absorptance=d["absorptance"] + alpha_shift)
            arms.append(d)
        sensitivity[name] = compare(holdout, arms, options)
    lower = primary["site_bootstrap_95"][0] if primary["site_bootstrap_95"] else None
    # No synthetic effect can establish material feasibility or empirical superiority.
    return {"claim": CLAIM, "selected_id": selected, "search": search, "confirmation": confirmation,
        "optical_only": optical_only, "stresses": stresses, "parameter_sensitivity": sensitivity,
        "hypotheses": {"H1": {"model_mean_percent": primary["mean_relative_percent"], "practical_threshold_percent": 3.,
                                  "empirical_conclusion": "unresolved: no measured weather, output or optical feasibility"},
                       "H2": {"model_interaction_kWh_m2": interaction,
                               "site_bootstrap_95_kWh_m2": interval(interaction_means, options["bootstrap_seed"], options["bootstrap_draws"]),
                               "interpretation": "deterministic thermal sensitivity; site bootstrap is conditional, no calibrated parameter probability law"},
                       "H3": {"synthetic_site_lower_95_kWh_m2": lower,
                               "empirical_conclusion": "unresolved: invented sites cannot establish climate transfer"}},
        "multiplicity": "One development-selected primary; all other holdout comparisons and stresses descriptive.",
        "independence": "9 invented site-years, 3 site clusters; 5 holdout site-years, no empirical independent sample."}


def run(stage, replay=False):
    destination = ROOT / "results" / stage
    if not replay and destination.exists():
        raise ValueError("First outputs already exist; use replay or a new version")
    if not replay and stage == "main":
        freeze = check_freeze()
        for name in ["protocols/freeze.json", *freeze["files"]]:
            result = subprocess.run(["git", "diff", "HEAD", "--", name], cwd=ROOT, capture_output=True, check=True)
            tracked = subprocess.run(["git", "ls-files", "--error-unmatch", name], cwd=ROOT, capture_output=True)
            if result.stdout or tracked.returncode:
                raise ValueError("Commit freeze and code before analysis")
    start = time.perf_counter()
    value = evaluate(stage)
    if replay:
        if value != load(destination / "study.json"):
            raise ValueError("Study replay differs from retained first outcomes")
        return {"status": "PASS", "stage": stage, "replayed_sha256": digest(value)}
    destination.mkdir(parents=True)
    with (destination / "study.json").open("xb") as output:
        output.write(encoded(value))
    resources = {"stage": stage, "wall_seconds": time.perf_counter() - start,
        "cpu_process_seconds": time.process_time(), "model_calls": 0, "spend_EUR": 0,
        "hardware_energy": "not measured", "human_review_minutes": 0, "claim": CLAIM}
    (destination / "resources.json").write_bytes(encoded(resources))
    return {"status": "retained", "stage": stage, "study_sha256": digest(value), "resources": resources}


if __name__ == "__main__":
    command = sys.argv[1]
    if command == "replay":
        for stage in ["pilot", "main"]:
            print(json.dumps(run(stage, replay=True)))
    else:
        print(json.dumps(run(command)))
