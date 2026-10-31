"""JSON CLI; invalid inputs exit 2, unknown quantities remain null."""

import argparse
import json
from pathlib import Path
import sys

from . import compare, simulate, validate_design, validate_scenario
from .fixtures import design, scenario


def load(path):
    def unique(pairs):
        result = {}
        for k, v in pairs:
            if k in result:
                raise ValueError("Duplicate JSON key: " + k)
            result[k] = v
        return result
    def finite(s):
        raise ValueError("Nonfinite JSON number: " + s)
    return json.loads(Path(path).read_text(), object_pairs_hook=unique, parse_constant=finite)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("demo")
    for name in ["validate", "simulate"]:
        p = sub.add_parser(name); p.add_argument("--scenario", required=True); p.add_argument("--design", required=True)
    p = sub.add_parser("compare")
    for name in ["scenarios", "designs", "protocol"]:
        p.add_argument("--" + name, required=True)
    for name in ["experiment", "reproduce"]:
        p = sub.add_parser(name); p.add_argument("--name", choices=["pilot", "main"], required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "demo":
            value = simulate(scenario(days=1), design())
        elif args.command == "validate":
            validate_scenario(load(args.scenario)); validate_design(load(args.design)); value = {"valid": True}
        elif args.command == "simulate":
            value = simulate(load(args.scenario), load(args.design))
        elif args.command == "compare":
            value = compare(load(args.scenarios), load(args.designs), load(args.protocol))
        else:
            # Repository workflow is deliberately separate from the portable API.
            from scripts.study import run
            value = run(args.name, replay=args.command == "reproduce")
        print(json.dumps(value, sort_keys=True, allow_nan=False))
        return 0
    except (OSError, ValueError, KeyError, TypeError, ImportError) as error:
        print(json.dumps({"valid": False, "error": str(error)}))
        return 2
