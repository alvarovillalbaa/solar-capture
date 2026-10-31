"""Generate portable FND-01 envelopes from retained study outputs."""

import hashlib
from pathlib import Path

from solar_capture.cli import load
from solar_capture.model import CLAIM, encoded
from scripts.study import ROOT, check_freeze

LIMITS = [CLAIM, "No measured optical feasibility, electrical output or climate validation.",
          "Few invented site clusters; synthetic bootstrap is not population uncertainty."]


def sha(name):
    return hashlib.sha256((ROOT / name).read_bytes()).hexdigest()


def build():
    freeze = check_freeze(); protocol = load(ROOT / "protocols/study.json")
    study = load(ROOT / "results/main/study.json")
    docs = {}
    def content_sha(name):
        return hashlib.sha256(encoded(docs[name])).hexdigest() if name in docs else sha(name)
    def ref(name, identity, scope="payload"):
        return {"artifact_id": identity, "sha256": content_sha(name), "hash_scope": scope, "locator": name}
    index = []
    for partition, key in [("development", "search"), ("holdout", "confirmation")]:
        for name, digest in study[key]["scenario_sha256"].items():
            index.append({"scenario_id": name, "sha256": digest, "split": partition,
                          "generator_revision": freeze["code_revision"], "rows": 8760})
    docs["results/contracts/weather-index.json"] = index
    index_path = "results/contracts/weather-index.json"
    def artifact(name, identity, artifact_type, units):
        return {"schema_version": "0.1.0", "artifact_id": identity, "project_id": "EN-01",
            "artifact_type": artifact_type, "producer_version": "0.1.0", "payload_path": name,
            "payload_sha256": content_sha(name), "payload_schema": artifact_type + "-v1", "evidence_class": "synthetic_fixture",
            "units": units, "provenance": {"source_refs": ["docs/sources/EN-01-solar-capture.md", "data/manifests/weather.json"],
                "created_at": freeze["frozen_at_utc"], "producer_revision": freeze["code_revision"], "parent_artifact_ids": []},
            "limitations": LIMITS}
    docs["results/contracts/weather-artifact.json"] = artifact(index_path, "en01-weather-index", "synthetic-weather-recipe-index", {"rows": "count"})
    docs["results/contracts/study-artifact.json"] = artifact("results/main/study.json", "en01-study", "synthetic-design-comparison", {"annual_kWh_m2": "kWh/m2"})
    docs["results/contracts/trace-artifact.json"] = artifact("examples/trace.json", "en01-example-trace", "solar-trace", {"net_W": "W", "net_Wh": "Wh"})
    docs["results/contracts/dataset.json"] = {"schema_version": "0.1.0", "dataset_id": "en01-weather-recipes", "project_id": "EN-01",
        "payload": ref(index_path, "en01-weather-index"), "source_url": "urn:en01:invented:generator-v1", "source_version": "0.1.0",
        "accessed_on": "2026-10-31", "evidence_class": "synthetic_fixture",
        "rights": {"status": "permission_confirmed", "basis": "Authored synthetic numeric fixtures; no third-party or personal records.",
            "allowed_uses": ["local reproduction", "sensitivity study"], "redistribution": "requires_review"},
        "sensitivity": "synthetic_only", "row_count": len(index),
        "splits": [{"name": part, "record_ids": [r["scenario_id"] for r in index if r["split"] == part]} for part in ["development", "holdout"]],
        "split_policy": {"grouping_key": "site-year", "time_policy": "Complete generated calendar years; development 2021/22; holdout 2023 plus all maritime years.",
            "deduplication_policy": "Unique scenario IDs, site-years and generated hashes; shared site dependence retained.",
            "holdout_access_policy": "Outcomes generated after code/protocol freeze; deterministic recipe is public, not secret."},
        "parent_dataset_ids": [], "limitations": LIMITS + ["Payload is a 9-row generation-recipe index; regenerate 78840 hourly records, none are measurements."]}
    budget = {"max_model_calls": 0, "max_tool_calls": 0, "max_input_tokens": 0, "max_output_tokens": 0,
              "max_wall_time_ms": 3600000, "max_spend": {"amount": 0, "currency": "EUR"}}
    experiment = {"schema_version": "0.1.0", "experiment_id": "en01-sensitivity-main-v1", "project_id": "EN-01",
        "study_stage": "confirmatory", "protocol_id": protocol["protocol_id"], "protocol_sha256": sha("protocols/study.json"),
        "code_revision": freeze["code_revision"], "dependency_lock_sha256": sha("environment.json"),
        "input_artifacts": [ref(index_path, "en01-weather-index"), ref("configs/designs.json", "en01-designs")],
        "input_manifests": [ref("results/contracts/weather-artifact.json", "en01-weather-index-manifest", "manifest"),
                            ref("results/contracts/dataset.json", "en01-weather-recipes-manifest", "manifest")],
        "arms": [{"arm_id": d["design_id"], "kind": "classical", "configuration_ref": "configs/designs.json",
                  "configuration_sha256": sha("configs/designs.json"), "budget": budget} for d in load(ROOT / "configs/designs.json")],
        "scenario_ids": list(study["confirmation"]["scenario_sha256"]), "seed_policy": "Generator v1: year*100 + fixed site index; bootstrap seed 2601031.",
        "repetitions_per_scenario": 1, "independent_unit": "Generated site-year; 3 invented site clusters, zero empirical units.",
        "split_policy": "Four development, five whole-year holdout; one entire synthetic climate held out.",
        "metrics": [{"metric_id": "paired-net-yield", "definition": "Annual net AC yield per aperture minus matched baseline.",
            "unit": "kWh/m2", "direction": "descriptive", "denominator": "Every scheduled holdout scenario; incomplete pairs suppress primary effect.",
            "aggregation": "Equal-weight site means of paired year deltas."}], "primary_metric_id": "paired-net-yield",
        "failure_policy": protocol["failure_policy"], "analysis_plan": protocol["multiplicity"], "stopping_rule": protocol["stopping"], "limitations": LIMITS}
    docs["results/contracts/experiment.json"] = experiment
    for effect in study["confirmation"]["effects"]:
        n, attempted, valid = effect["scheduled_count"], effect["attempted_count"], effect["valid_count"]
        result = {"schema_version": "0.1.0", "result_id": "en01-" + effect["design_id"], "project_id": "EN-01",
            "experiment_id": experiment["experiment_id"], "arm_id": effect["design_id"], "metric_id": "paired-net-yield", "evidence_class": "synthetic_fixture",
            "scheduled_count": n, "unattempted_count": n - attempted, "unattempted_reasons": [] if n == attempted else [{"reason": "infeasible design", "count": n - attempted}],
            "attempted_count": attempted, "valid_count": valid, "failed_count": attempted - valid,
            "independent_unit_count": effect["site_count"],
            "estimate": {"status": "reported" if effect["status"] == "reported" else "not_estimated", "value": effect["mean_site_delta_kWh_m2"],
                "unit": "kWh/m2", "method": "Paired synthetic site means; descriptive unless the single development-selected arm."},
            "failures": [] if attempted == valid else [{"type": "failed or incomplete scenario", "count": attempted - valid}],
            "analysis_artifact": ref("results/main/study.json", "en01-study"), "limitations": LIMITS}
        if effect["site_bootstrap_95"] is not None:
            lo, hi = effect["site_bootstrap_95"]
            result["interval"] = {"lower": lo, "upper": hi, "level": .95, "method": "2000-draw percentile bootstrap of 3 synthetic site means; conditional bookkeeping only."}
        docs[f"results/contracts/{effect['design_id']}-result.json"] = result
    return docs


def export():
    (ROOT / "results/contracts").mkdir(parents=True, exist_ok=True)
    for name, value in build().items():
        (ROOT / name).write_bytes(encoded(value))
    print("Exported FND-01 recipe, artifact, experiment and result records")


if __name__ == "__main__":
    export()
