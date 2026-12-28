"""Export EN-01's accepted link tape for offline EN-03 receipt verification."""

from hashlib import sha256
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / "pv-storage-buffer-v1"
FREEZE = "089b4dc6f87396ccf2129b8e9c712b5c7b03a9480fbca0bfe508e1addc3f2057"
STUDY = "61453a5d7c4f7bf8175604058a130d70d870d8ed4fbe84ecaad2c75d83d010ea"


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def export():
    freeze_path = PARENT / "freeze.json"
    result_path = PARENT / "results/study.json"
    require(digest(freeze_path) == FREEZE and digest(result_path) == STUDY, "accepted EN-01 pins")
    freeze = json.loads(freeze_path.read_bytes())
    for name in ("run.py", "observations.py", "energy.py", "check.py", "protocol.json"):
        require(digest(PARENT / name) == freeze["files_sha256"][name], f"frozen {name}")
    sys.path.insert(0, str(PARENT))
    from observations import inputs, read, runs
    from run import encoded

    plan = json.loads((PARENT / "protocol.json").read_bytes())
    accepted = json.loads(result_path.read_bytes())
    require(plan["version"] == accepted["version"] == freeze["version"], "producer version")
    tape_hash = accepted["source"]["matched_source_tape_sha256"]
    binding = inputs(plan)
    links = read(plan, binding)
    require(links == read(plan, binding, independent=True)
            and sha256(encoded(links)).hexdigest() == tape_hash, "unchanged dual-decoded link tape")
    ledger = []
    for group, prior in zip(runs(links), accepted["runs"], strict=True):
        first, last = group[0], group[-1]
        require((first.edge, last.edge, first.left_label, last.right_label, len(group))
                == (prior["first_scored_edge"], prior["last_scored_edge"],
                    prior["left_source_label"], prior["right_source_label"], prior["links"]),
                "exact accepted run roster")
        capacities = {
            name: {case: item["capacity_Wh"] for case, item in prior["arms"][name]["buffers"].items()}
            for name in plan["arms"]
        }
        ledger.append({
            "left_source_label": first.left_label, "right_source_label": last.right_label,
            "ramp_1x_W_per_s": prior["modeled_ramp_1x_W_per_s"],
            "lossless_knot_capacity_Wh": capacities,
            "links": [(row.edge, row.left, row.right, *row.forecasts) for row in group],
        })
    return encoded({
        "version": "en01/pv-firming-input/1.0.0", "parent_version": plan["version"],
        "parent_study_sha256": STUDY, "matched_source_tape_sha256": tape_hash,
        "units": {"power": "W DC per module", "energy": "Wh DC per module", "time": "s", "ramp": "W/s"},
        "arms": plan["arms"], "step_s": plan["seconds_per_link"],
        "ramp_floor_W_per_s": plan["ramp_floor_W_per_s"], "ramp_factors": plan["ramp_factors"],
        "counts": {"runs": len(ledger), "links": len(links)},
        "runs": ledger,
    })


if __name__ == "__main__":
    data = export()
    with Path(sys.argv[1]).open("xb") as stream:
        stream.write(data)
    print(sha256(data).hexdigest())
