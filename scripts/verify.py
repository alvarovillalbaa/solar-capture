"""Verify frozen outcomes, independent annual arithmetic, CLI and FND-01 links."""

from copy import deepcopy
from decimal import Decimal
import hashlib
import io
import json
from contextlib import redirect_stdout
import sys
import unittest

from research_contracts import validate, validate_bundle, verify_payloads
from solar_capture import simulate
from solar_capture.cli import load, main
from solar_capture.fixtures import design, scenario
from solar_capture.model import encoded
from scripts.render_report import artifacts
from scripts.study import ROOT, check_freeze, run
from scripts.export_contracts import build


def verify():
    check_freeze()
    for row in load(ROOT / "docs/sources/package-provenance.json")["files"]:
        assert hashlib.sha256((ROOT / row["path"]).read_bytes()).hexdigest() == row["sha256"]
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests/unit"))
    result = unittest.TextTestRunner().run(suite)
    assert result.wasSuccessful()
    for stage in ["pilot", "main"]:
        assert run(stage, replay=True)["status"] == "PASS"
    study = load(ROOT / "results/main/study.json")
    protocol = load(ROOT / "protocols/study.json")
    counts = {}
    comparisons = {"pilot": load(ROOT / "results/pilot/study.json")["comparison"],
        "search": study["search"], "holdout": study["confirmation"], "optical-only": study["optical_only"],
        **study["stresses"], **study["parameter_sensitivity"]}
    for name, comparison in comparisons.items():
        rows = comparison["rows"]
        counts[name] = {status: sum(r["status"] == status for r in rows) for status in ["valid", "failed", "infeasible", "incomplete"]}
        assert len({(r["scenario_id"], r["design_id"]) for r in rows}) == len(rows)
        if name not in ["pilot", "missing-week"]:
            assert all(r["status"] == "valid" for r in rows), (name, counts[name])
        for r in rows:
            if r["summary"]:
                assert r["summary"]["heat_residual_W_m2"] < 1e-8
    assert all(r["status"] == "incomplete" for r in comparisons["missing-week"]["rows"])
    max_discrepancy = 0.
    chosen = next(d for d in load(ROOT / "configs/designs.json") if d["design_id"] == study["selected_id"])
    # Separate Decimal arithmetic integrates raw trace power, never net_Wh or
    # the simulator's accumulator. Check every nominal site-year for both arms.
    for site, year in protocol["development"] + protocol["holdout"]:
        for d in [design(), chosen]:
            record = simulate(scenario(site, year), d)
            total = sum(Decimal(str(r["values"]["net_W"])) * Decimal(r["duration_s"]) / Decimal(3600) for r in record["trace"])
            discrepancy = abs(float(total) - record["summary"]["annual_net_Wh"]) / max(1., abs(float(total)))
            max_discrepancy = max(max_discrepancy, discrepancy)
            assert discrepancy < protocol["integration_tolerance_fraction"]
            assert record["summary"]["absorbed_Wh"] <= record["summary"]["incident_Wh"]
    expected = build()
    envelopes = 0
    for name, value in expected.items():
        assert (ROOT / name).read_bytes() == encoded(value), name
        if name.endswith("weather-index.json"):
            continue
        kind = "artifact" if name.endswith("artifact.json") else "dataset" if name.endswith("dataset.json") else "experiment" if name.endswith("experiment.json") else "result"
        assert not validate(value, kind, root=ROOT), (name, validate(value, kind, root=ROOT))
        assert not verify_payloads(value, root=ROOT), name
        envelopes += 1
        if kind == "result":
            experiment = expected["results/contracts/experiment.json"]
            bundle = {"artifact": expected["results/contracts/weather-artifact.json"], "dataset": expected["results/contracts/dataset.json"],
                "experiment": experiment, "result": value,
                "bindings": {"protocol": {"locator": "protocols/study.json", "sha256": experiment["protocol_sha256"]},
                             "dependency_lock": {"locator": "environment.json", "sha256": experiment["dependency_lock_sha256"]}}}
            assert not validate_bundle(bundle, root=ROOT), (name, validate_bundle(bundle, root=ROOT))
            tampered = deepcopy(bundle); tampered["result"]["arm_id"] = "unregistered"
            assert validate_bundle(tampered, root=ROOT)
    artifact = deepcopy(expected["results/contracts/study-artifact.json"])
    artifact["payload_sha256"] = "0" * 64
    assert verify_payloads(artifact, root=ROOT)
    for name, data in artifacts().items():
        assert (ROOT / name).read_bytes() == data, name
    import xml.etree.ElementTree as ET
    ET.fromstring((ROOT / "reports/sensitivity.svg").read_bytes())
    for args in [["validate", "--scenario", str(ROOT / "examples/scenario.json"), "--design", str(ROOT / "examples/design.json")],
                 ["simulate", "--scenario", str(ROOT / "examples/scenario.json"), "--design", str(ROOT / "examples/design.json")], ["demo"]]:
        output = io.StringIO()
        with redirect_stdout(output):
            assert main(args) == 0
        value = json.loads(output.getvalue())
        if args[0] == "simulate":
            assert value == load(ROOT / "examples/trace.json")
    return {"status": "PASS", "unit_tests": result.testsRun, "scheduled_rows_replayed": sum(sum(v.values()) for v in counts.values()),
        "counts": counts, "annual_traces_independently_integrated": 18, "max_normalized_integration_discrepancy": max_discrepancy,
        "fnd01_envelopes": envelopes, "tamper_rejection": "PASS", "CLI": "PASS", "table_and_figure": "PASS", "empirical_validation": False,
        "fresh_installation": False, "human_review": False, "provider_calls": 0, "spend_EUR": 0, "python": sys.version.split()[0]}


if __name__ == "__main__":
    print(json.dumps(verify(), sort_keys=True))
