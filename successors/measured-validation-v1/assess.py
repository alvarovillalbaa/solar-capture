"""Compute one explicit local validation request; output is stdout or a new file."""
import argparse
import json
from pathlib import Path
from pv_validation import compare_observations

HERE = Path(__file__).resolve().parent


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=HERE / "examples" / "request.json")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    request = json.loads(args.input.read_text(encoding="utf-8"))
    result = compare_observations(**request)
    if args.check:
        assert result == json.loads((HERE / "results" / "example-v1.0.1.json").read_text(encoding="utf-8"))
        print(json.dumps({"status": "PASS", "coverage_fraction": result["coverage_fraction"],
                          "numeric_disposition": result["conditional_numeric_disposition"],
                          "empirical_acceptance": result["empirical_acceptance"]}))
    elif args.output:
        with args.output.open("x", encoding="utf-8") as output:
            json.dump(result, output, indent=2, sort_keys=True, allow_nan=False)
            output.write("\n")
    else:
        print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
