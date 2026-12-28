"""Annual PV comparison on a shared horizontal aperture."""

import argparse
import hashlib
import json
from pathlib import Path

import csv
import gzip
import math
from collections import defaultdict
from statistics import mean


def channel(weather, card, state):
    beam, diffuse, altitude, ambient, wind = weather
    slope, sky, alpha, efficiency, cooling, parasitic = card
    available, limit = state
    cosine = math.sin(math.radians(altitude))
    angular = max(0, 1 - slope * (1 / cosine - 1)) if cosine > 0 else 0
    effective = (angular * beam + sky * diffuse) * available
    absorbed = effective * alpha
    conductance = 20 + 4 * wind + cooling
    rated = efficiency * effective * min(1, effective / 125)
    coefficient = -0.004
    delta = (absorbed - rated * (1 + coefficient * (ambient - 25))) / (conductance + rated * coefficient)
    cell = ambient + delta
    dc = rated * (1 + coefficient * (cell - 25))
    preclip = dc * .98 * .96
    clipped = max(0, preclip - 1000 * limit)
    fan = parasitic if effective > 0 else 0
    ac = preclip - clipped - fan
    # Reconstruct gross irradiance from every sink, including reflected
    # energy, heat, electrical losses, clipping and parasitic consumption.
    gross = beam + diffuse
    sinks = math.fsum([gross - absorbed, conductance * (cell - ambient),
                      dc * .02, dc * .98 * .04, clipped, fan, ac])
    require(abs(gross - sinks) < 1e-8 and 0 <= dc <= absorbed <= gross + 1e-9, "power balance")
    return (gross, absorbed, dc, clipped, fan, ac, cell)


def experiment(p):
    years = defaultdict(list)
    with gzip.open(HERE / "weather.csv.gz", "rt") as stream:
        for location, *weather in csv.reader(stream):
            years[location].append(tuple(map(float, weather)))
    require(set(years) == {f"{s}-{y}" for s in p["sha256"] for y in range(2021, 2024)}
            and all(len(series) == 8760 for series in years.values()), "calendar")
    cards = p["designs"]
    reference = cards["glass"]
    require(channel((0, 0, 0, 12, 0), reference, (1, 1))[-2:] == (0, 12), "night")
    # Independent fixed point check in place of the affine temperature solve.
    cell = 25
    for _ in range(25):
        cell = 25 + (900 - 200 * (1 - .004 * (cell - 25))) / 20
    require(abs(cell - channel((1000, 0, 90, 25, 0), reference, (1, 1))[-1]) < 1e-10,
            "non-clipped normal incidence")
    results = {}
    keys = ["incident", "absorbed", "dc", "clip", "fan", "net_ac"]
    for state, constraints in p["states"].items():
        rows = results[state] = {}
        for site, weather in years.items():
            arms = rows[site] = {}
            for name, card in cards.items():
                *ledger, temperature = zip(*(channel(w, card, constraints) for w in weather))
                record = {k: round(math.fsum(v) / 1000, 6) for k, v in zip(keys, ledger)}
                arms[name] = record | {"peak_C": round(max(temperature), 3),
                                       "kWh_per_kWp": round(record["net_ac"] / card[3], 3)}
            for record in arms.values():
                record["gain_pct"] = round(100 * (record["net_ac"] / arms["glass"]["net_ac"] - 1), 5)
    train = p["development"]
    test = sorted(set(years) - set(train))
    scores = {a: mean(results["nominal"][s][a]["net_ac"] for s in train) for a in cards}
    best = max(cards, key=scores.get)
    transfer = {}
    for state, rows in results.items():
        gains = [rows[s][best]["gain_pct"] for s in test]
        transfer[state] = {"min_pct": min(gains), "mean_pct": round(mean(gains), 5),
                           "max_pct": max(gains), "cleared_3_pct": sum(g >= 3 for g in gains),
                           "shared_winners": sum(max(rows[s], key=lambda a: rows[s][a]["absorbed"])
                                                 == max(rows[s], key=lambda a: rows[s][a]["net_ac"]) for s in test)}
    return {"selected": best, "transfer_cases": test, "transfer": transfer,
            "unit": "kWh/m2 per year unless specified", "site_years": results}


HERE = Path(__file__).resolve().parent


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def digest(name):
    return hashlib.sha256((HERE / name).read_bytes()).hexdigest()


def encode(value):
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def create(name, data):
    with (HERE / name).open("xb") as stream:
        stream.write(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    for action in ("seal", "capture", "verify"):
        mode.add_argument("--" + action, action="store_true")
    args = parser.parse_args()
    protocol = json.loads((HERE / "protocol.json").read_bytes())
    files = ("protocol.json", "run.py", *protocol.get("files", []))
    hashes = {f: digest(f) for f in files}
    if args.seal:
        create("freeze.json", encode(hashes))
        return
    require(encode(hashes) == (HERE / "freeze.json").read_bytes(), "changed study inputs")
    mark = {"study": protocol["study"], "freeze_sha256": digest("freeze.json")}
    if args.capture:
        create("first-attempt.json", encode(mark))
    require((HERE / "first-attempt.json").read_bytes() == encode(mark), "wrong attempt")
    result = encode(mark | experiment(protocol))
    if args.capture:
        create("result.json", result)
    require(result == (HERE / "result.json").read_bytes(), "replay mismatch")
    print(mark["study"], "PASS", digest("result.json"))


if __name__ == "__main__":
    main()
