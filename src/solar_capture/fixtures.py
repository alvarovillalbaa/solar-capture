"""Invented annual weather generator v1; not a meteorological data product."""

from copy import deepcopy
from datetime import datetime, timedelta, timezone
import math
import random

from .model import UNITS

PROVENANCE = {"source": "urn:en01:invented:generator-v1", "version": "0.1.0",
              "evidence_class": "synthetic_fixture", "rights": "Invented numeric inputs; no third-party or personal data."}
SITES = {"dry": {"latitude_deg": 30., "longitude_deg": 0., "cloud": .9, "air": 24., "season": 11.},
         "temperate": {"latitude_deg": 45., "longitude_deg": 0., "cloud": .65, "air": 13., "season": 12.},
         "maritime": {"latitude_deg": 55., "longitude_deg": 0., "cloud": .5, "air": 9., "season": 8.}}


def scenario(site="dry", year=2021, *, days=None):
    params = SITES[site]
    lat = math.radians(params["latitude_deg"])
    start = datetime(year, 1, 1, tzinfo=timezone.utc)
    stop = datetime(year + 1, 1, 1, tzinfo=timezone.utc) if days is None else start + timedelta(days=days)
    rows, rng = [], random.Random(year * 100 + list(SITES).index(site))
    t = start
    while t < stop:
        day = t.timetuple().tm_yday
        seasonal = math.cos(2 * math.pi * (day - 172) / 365.25)
        dec = math.radians(23.44 * math.sin(2 * math.pi * (day - 81) / 365.25))
        hour = math.radians(15 * (t.hour + .5 - 12))
        up = math.sin(lat) * math.sin(dec) + math.cos(lat) * math.cos(dec) * math.cos(hour)
        east = -math.cos(dec) * math.sin(hour)
        north = math.cos(lat) * math.sin(dec) - math.sin(lat) * math.cos(dec) * math.cos(hour)
        zenith = math.degrees(math.acos(max(-1, min(1, up))))
        azimuth = math.degrees(math.atan2(east, north)) % 360
        cloud = max(.05, min(1, params["cloud"] + rng.uniform(-.22, .12)))
        dni = 1000 * cloud * (.5 + .5 * up) if up > 0 else 0.
        dhi = (55 + 180 * (1 - cloud)) * max(0, up)
        w = {"dni": dni, "dhi": dhi, "ghi": dni * max(0, up) + dhi,
             "air_C": params["air"] + params["season"] * seasonal + 4 * up + rng.uniform(-2, 2),
             "wind_m_s": rng.uniform(.5, 5), "zenith_deg": zenith, "azimuth_deg": azimuth}
        rows.append({"start": t.isoformat().replace("+00:00", "Z"), "duration_s": 3600,
            "weather": w, "quality": "synthetic", "available": True,
            "shading": 0., "soiling": .02, "albedo": .2})
        t += timedelta(hours=1)
    return {"scenario_id": f"{site}-{year}" + (f"-{days}d" if days else ""), "site_id": site, "year": year,
            "latitude_deg": params["latitude_deg"], "longitude_deg": params["longitude_deg"],
            "interval_semantics": "window_average", "units": deepcopy(UNITS), "provenance": deepcopy(PROVENANCE), "rows": rows}


def design():
    return {"design_id": "baseline", "aperture_m2": 10., "land_m2": 30., "nominal_W": 2000.,
        "efficiency": .2, "absorptance": .9, "tilt_deg": 30., "azimuth_deg": 180., "iam_b0": .05,
        "diffuse_factor": .95, "h0_W_m2K": 20., "hwind_W_m2K_per_m_s": 6.,
        "cooling_W_m2K": 0., "fan_W": 0., "gamma_per_K": -.004,
        "inverter_W": 1600., "inverter_efficiency": .96, "dc_loss": .03,
        "mass_kg_m2": 12., "thermal_feedback": True,
        "optical_domain": "broadband_angular_pre_reflection", "provenance": deepcopy(PROVENANCE)}


def candidates():
    result = [design()]
    for tilt in [15., 30., 45.]:
        for optical in [False, True]:
            for cooling in [False, True]:
                if tilt == 30 and not optical and not cooling:
                    continue
                d = design()
                d.update(design_id=f"tilt{int(tilt)}-opt{int(optical)}-cool{int(cooling)}", tilt_deg=tilt)
                if optical:
                    d.update(iam_b0=.02, absorptance=.94, efficiency=.208, nominal_W=2080., mass_kg_m2=12.2)
                if cooling:
                    d.update(cooling_W_m2K=12., fan_W=15., mass_kg_m2=d["mass_kg_m2"] + .5)
                result.append(d)
    return result


def stress(s, name):
    s = deepcopy(s); s["scenario_id"] += "-" + name
    for i, row in enumerate(s["rows"]):
        w = row["weather"]
        if name == "hot-still":
            w["air_C"] += 10; w["wind_m_s"] *= .25
        elif name == "cold-windy":
            w["air_C"] -= 10; w["wind_m_s"] *= 2
        elif name == "soiled-shaded":
            row["soiling"] = .2; row["shading"] = .35
        elif name == "high-albedo":
            row["albedo"] = .8
        elif name == "low-albedo":
            row["albedo"] = .02
        elif name == "irradiance-extreme":
            for key in ["dni", "dhi", "ghi"]:
                w[key] *= 1.5
        elif name == "outage":
            row["available"] = i % 72 >= 12
        elif name == "missing-week":
            if 240 <= i < 408:
                row["weather"] = None; row["quality"] = "missing"
        else:
            raise ValueError("Unknown stress")
    return s
