"""South-facing PV sensitivity with matched horizontal controls."""

import argparse
import hashlib
import json
from pathlib import Path

import csv
import gzip
import importlib.util
from collections import defaultdict
from itertools import product
from math import asin, cos, degrees, fsum, pi, radians, sin, sqrt
from statistics import mean


def components(row, latitude, day, cutoff, sky, cap):
    beam, diffuse, altitude, ambient, wind = row
    upward = max(0., sin(radians(altitude)))
    # The north celestial pole has local up and north projections sin(phi)
    # and cos(phi). Its dot product with the solar vector equals sin(delta).
    declination = radians(23.45) * sin(2 * pi * (284 + day) / 365)
    south = (upward * sin(latitude) - sin(declination)) / cos(latitude)
    horizontal = sqrt(max(0., 1-upward**2))
    south = max(-horizontal, min(horizontal, south))
    direct = min(beam / upward, cap) if altitude >= cutoff else 0.
    residual = max(0., beam - direct * upward)
    circum = .25 * diffuse if sky == "circumsolar" and altitude >= 10 and direct > 0 else 0.
    if circum:
        direct += circum / upward
    return (upward, south, direct, diffuse + residual - circum, beam + diffuse, ambient, wind, residual)


def project(data, tilt, albedo):
    upward, south, direct, diffuse, ghi, ambient, wind, _ = data
    cosine = min(1., max(0., upward * cos(tilt) + south * sin(tilt)))
    sky_view = (1 + cos(tilt)) / 2
    sky_ground = diffuse * sky_view + ghi * albedo * (1 - sky_view)
    beam = direct * cosine
    if tilt == 0:
        require(abs(beam + sky_ground - ghi) < 1e-8, "lost horizontal irradiation")
    # Parent channel expects sine of altitude for its incidence modifier.
    return beam, sky_ground, degrees(asin(cosine)), ambient, wind


def experiment(plan):
    root = HERE.parent
    p, old = [json.loads((root / name).read_bytes()) for name in ("protocol.json", "result.json")]
    spec = importlib.util.spec_from_file_location("yield_model", root / "run.py")
    model = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(model)
    sites = defaultdict(list)
    with gzip.open(root / "weather.csv.gz", "rt") as stream:
        for location, *data in csv.reader(stream):
            sites[location].append(tuple(map(float, data)))
    require(len(sites) == 9 and all(len(series) == 8760 for series in sites.values()), "calendar")
    probe = (.5, sqrt(.75), 900, 200, 650, 20, 1, 0)
    b, diffuse, *_ = project(probe, pi/3, .2)
    require(abs(b - 900) < 1e-8 and abs(diffuse - 182.5) < 1e-8, "normal sun and tilted sky")
    state = p["states"]["nominal"]
    totals = {}
    for location, series in sites.items():
        latitude = radians(plan["latitude_deg"][location.split("-")[0]])
        # Nighttime zero irradiance gives exactly zero net energy on both passive cards.
        lit = [(row, i // 24 + 1) for i, row in enumerate(series) if row[0] + row[1] > 0]
        for name in plan["cards"]:
            raw = fsum(model.channel(row, p["designs"][name], state)[5] for row in series)
            original = old["site_years"]["nominal"][location][name]["net_ac"]
            require(abs(raw / 1000 - original) < 1e-6, "parent horizontal control")
        for cutoff, sky in product(plan["horizon_cutoff_deg"], plan["skies"]):
            solar = [components(row, latitude, day, cutoff, sky, plan["beam_normal_cap_W_m2"]) for row, day in lit]
            record = totals.setdefault(f"{cutoff}/{sky}", {})[location] = {
                "beam_reclassified": round(fsum(w[-1] for w in solar) / 1000, 5)}
            for angle in plan["tilt_deg"]:
                plane = [project(r, radians(angle), plan["albedo"]) for r in solar]
                arm = record[str(angle)] = {}
                for name in plan["cards"]:
                    values = [model.channel(row, p["designs"][name], state) for row in plane]
                    arm[name] = {field: round(fsum(row[i] for row in values) / 1000, 5) for i, field in
                                 [(0, "incident"), (1, "absorbed"), (3, "clipped"), (5, "net_ac")]}
    train = p["development"]
    scores = {str(t): mean(totals["3/isotropic"][s][str(t)]["glass"]["net_ac"] for s in train)
              for t in plan["tilt_deg"]}
    angle = max(scores, key=scores.get)
    transfer = {}
    for key, sites in totals.items():
        transfer[key] = {}
        for name in plan["cards"]:
            gains = {s: round(100 * (r[angle][name]["net_ac"] / r["0"][name]["net_ac"] - 1), 5)
                     for s, r in sites.items() if s not in train}
            transfer[key][name] = {"gain_pct": gains, "mean_pct": round(mean(gains.values()), 5)}
    return {"selected_tilt_deg": int(angle), "development_mean_net_ac": scores, "transfer": transfer,
            "annual_kWh_m2": totals, "parent_controls": 18}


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
