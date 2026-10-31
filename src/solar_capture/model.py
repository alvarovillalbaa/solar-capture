"""Isotropic transposition, broadband optics and a coupled steady heat balance."""

from datetime import datetime, timedelta, timezone
import hashlib
import json
import math

UNITS = {"irradiance": "W/m2", "temperature": "degC", "wind": "m/s",
         "angle": "deg", "duration": "s", "power": "W", "energy": "Wh"}
CLAIM = "Simulation-only sensitivity; invented parameters are not empirical PV validation."


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def digest(value):
    return hashlib.sha256(encoded(value)).hexdigest()


def fields(value, names):
    if not isinstance(value, dict) or set(value) != set(names.split()):
        raise ValueError("Expected fields: " + names)


def number(value, lower, upper, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not lower <= value <= upper:
        raise ValueError("Invalid " + name)


def text(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Nonempty text required")


def timestamp(value):
    text(value)
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.utcoffset() != timedelta(0):
        raise ValueError("Explicit UTC required")
    return dt


def provenance(value):
    fields(value, "source version evidence_class rights")
    for item in value.values():
        text(item)
    if value["evidence_class"] not in ["synthetic_fixture", "simulation", "measured", "reference_model"]:
        raise ValueError("Unknown evidence class")


def validate_scenario(s):
    fields(s, "scenario_id site_id year latitude_deg longitude_deg interval_semantics units provenance rows")
    text(s["scenario_id"]); text(s["site_id"])
    number(s["year"], 1900, 2200, "year")
    if not isinstance(s["year"], int):
        raise ValueError("Integer year required")
    number(s["latitude_deg"], -89, 89, "latitude")
    number(s["longitude_deg"], -180, 180, "longitude")
    if s["units"] != UNITS or s["interval_semantics"] != "window_average":
        raise ValueError("Explicit supported units and interval averages required")
    provenance(s["provenance"])
    if not isinstance(s["rows"], list) or not s["rows"]:
        raise ValueError("Nonempty rows required")
    previous = None
    for row in s["rows"]:
        fields(row, "start duration_s weather quality available shading soiling albedo")
        start = timestamp(row["start"])
        number(row["duration_s"], 1, 86400, "duration")
        end = start + timedelta(seconds=row["duration_s"])
        if start.year != s["year"] or end > datetime(s["year"] + 1, 1, 1, tzinfo=timezone.utc):
            raise ValueError("Interval outside declared year")
        if previous is not None and start < previous:
            raise ValueError("Overlapping or unordered intervals")
        previous = end
        if type(row["available"]) is not bool:
            raise ValueError("Boolean availability required")
        for name in ["shading", "soiling", "albedo"]:
            number(row[name], 0, 1, name)
        if row["quality"] not in ["synthetic", "observed", "imputed", "missing"]:
            raise ValueError("Unknown quality flag")
        w = row["weather"]
        if w is None:
            if row["quality"] != "missing":
                raise ValueError("Null weather must retain missing flag")
            continue
        if row["quality"] == "missing":
            raise ValueError("Missing weather must be null")
        fields(w, "dni dhi ghi air_C wind_m_s zenith_deg azimuth_deg")
        for name in ["dni", "dhi", "ghi"]:
            number(w[name], 0, 2000, name)
        number(w["air_C"], -60, 65, "air temperature")
        number(w["wind_m_s"], 0, 60, "wind")
        number(w["zenith_deg"], 0, 180, "zenith")
        number(w["azimuth_deg"], 0, 360, "azimuth")
        expected = w["dni"] * max(0, math.cos(math.radians(w["zenith_deg"]))) + w["dhi"]
        if abs(expected - w["ghi"]) > 1e-6 * max(1, expected):
            raise ValueError("GHI/DNI/DHI closure failed")
        if w["zenith_deg"] >= 90 and w["dni"] != 0:
            raise ValueError("Nighttime DNI must be zero")
    return s


def validate_design(d):
    fields(d, "design_id aperture_m2 land_m2 nominal_W efficiency absorptance tilt_deg azimuth_deg iam_b0 diffuse_factor h0_W_m2K hwind_W_m2K_per_m_s cooling_W_m2K fan_W gamma_per_K inverter_W inverter_efficiency dc_loss mass_kg_m2 thermal_feedback optical_domain provenance")
    text(d["design_id"]); provenance(d["provenance"])
    for name, lo, hi in [("aperture_m2", .01, 1e6), ("land_m2", .01, 1e7),
                         ("nominal_W", .01, 1e9), ("efficiency", .01, .5),
                         ("absorptance", .5, 1), ("tilt_deg", 0, 90), ("azimuth_deg", 0, 360),
                         ("iam_b0", 0, .2), ("diffuse_factor", 0, 1), ("h0_W_m2K", 10, 100),
                         ("hwind_W_m2K_per_m_s", 0, 20), ("cooling_W_m2K", 0, 100),
                         ("fan_W", 0, 1e6), ("gamma_per_K", -.01, 0), ("inverter_W", .01, 1e9),
                         ("inverter_efficiency", .01, 1), ("dc_loss", 0, 1), ("mass_kg_m2", 0, 100)]:
        number(d[name], lo, hi, name)
    if abs(d["nominal_W"] - 1000 * d["aperture_m2"] * d["efficiency"]) > 1e-8:
        raise ValueError("STC nominal rating inconsistent with aperture and efficiency")
    if d["land_m2"] < d["aperture_m2"] or d["efficiency"] >= d["absorptance"]:
        raise ValueError("Invalid installation/optical boundary")
    if type(d["thermal_feedback"]) is not bool or d["optical_domain"] != "broadband_angular_pre_reflection":
        raise ValueError("Only uncorrected broadband angular input supported")
    # With 2000 W/m2 and the declared temperature coefficient the algebraic
    # heat-balance denominator must remain positive even before irradiance checks.
    if d["h0_W_m2K"] + 2000 * d["efficiency"] * d["gamma_per_K"] <= 0:
        raise ValueError("Unstable thermal parameter domain")
    return d


def irradiance(w, row, d):
    z, t, delta = map(math.radians, [w["zenith_deg"], d["tilt_deg"], w["azimuth_deg"] - d["azimuth_deg"]])
    cosine = max(0, math.cos(z) * math.cos(t) + math.sin(z) * math.sin(t) * math.cos(delta))
    beam = w["dni"] * cosine
    diffuse = w["dhi"] * (1 + math.cos(t)) / 2
    ground = w["ghi"] * row["albedo"] * (1 - math.cos(t)) / 2
    iam = max(0, 1 - d["iam_b0"] * (1 / max(cosine, 1e-12) - 1))
    attenuation = (1 - row["shading"]) * (1 - row["soiling"])
    effective = (beam * iam + (diffuse + ground) * d["diffuse_factor"]) * attenuation
    return beam + diffuse + ground, effective


def power_at_temperature(effective, temperature, d):
    # Sandia's documented legacy two-branch PVWatts point-value equations.
    light = effective if effective > 125 else .008 * effective ** 2
    return max(0, d["nominal_W"] * light / 1000 * (1 + d["gamma_per_K"] * (temperature - 25)))


def simulate(scenario, design):
    """Return trace plus summary; never impute missing weather or mutate inputs."""
    s, d = validate_scenario(scenario), validate_design(design)
    trace, energies, aux, clipped, incident_energy, absorbed_energy = [], [], [], [], [], []
    missing_s = imputed_s = unavailable_s = 0
    previous = datetime(s["year"], 1, 1, tzinfo=timezone.utc)
    gaps_s = 0
    max_temp, peak, residual = None, 0., 0.
    for row in s["rows"]:
        start = timestamp(row["start"])
        gaps_s += (start - previous).total_seconds()
        previous = start + timedelta(seconds=row["duration_s"])
        base = {"start": row["start"], "duration_s": row["duration_s"], "quality": row["quality"], "available": row["available"]}
        if row["weather"] is None:
            missing_s += row["duration_s"]
            trace.append({**base, "values": None})
            continue
        if row["quality"] == "imputed":
            imputed_s += row["duration_s"]
        w = row["weather"]
        incident, effective = irradiance(w, row, d)
        if incident > 2000:
            raise ValueError("POA irradiance outside screening domain")
        absorbed = effective * d["absorptance"]
        h = d["h0_W_m2K"] + d["hwind_W_m2K_per_m_s"] * w["wind_m_s"] + d["cooling_W_m2K"]
        if d["thermal_feedback"]:
            pref = power_at_temperature(effective, 25, d) / d["aperture_m2"]
            temperature = (h * w["air_C"] + absorbed - pref * (1 - 25 * d["gamma_per_K"])) / (h + pref * d["gamma_per_K"])
        else:
            temperature = 25.  # registered optical-only counterfactual
        if not -60 <= temperature <= 120:
            raise ValueError("Cell temperature outside screening domain")
        dc = power_at_temperature(effective, temperature, d)
        if dc > absorbed * d["aperture_m2"] + 1e-8:
            raise ValueError("Electrical output exceeds absorbed optical power")
        balance = absorbed - dc / d["aperture_m2"] - h * (temperature - w["air_C"])
        if d["thermal_feedback"]:
            residual = max(residual, abs(balance))
        dc_bus = dc * (1 - d["dc_loss"])
        potential = dc_bus * d["inverter_efficiency"]
        ac = min(d["inverter_W"], potential) if row["available"] else 0.
        fan = d["fan_W"] if effective > 0 else 0.
        net = ac - fan
        if not row["available"]:
            unavailable_s += row["duration_s"]
        hours = row["duration_s"] / 3600
        energies.append(net * hours); aux.append(fan * hours)
        clipped.append(max(0, potential - d["inverter_W"]) * hours if row["available"] else 0.)
        incident_energy.append(incident * hours * d["aperture_m2"])
        absorbed_energy.append(absorbed * hours * d["aperture_m2"])
        peak = max(peak, ac); max_temp = temperature if max_temp is None else max(max_temp, temperature)
        trace.append({**base, "values": {"incident_W_m2": incident, "effective_W_m2": effective,
            "absorbed_W_m2": absorbed, "cell_C": temperature, "dc_W": dc, "ac_W": ac,
            "parasitic_W": fan, "net_W": net, "clipping_W": max(0, potential - d["inverter_W"]) if row["available"] else 0.,
            "net_Wh": net * hours}})
    gaps_s += (datetime(s["year"] + 1, 1, 1, tzinfo=timezone.utc) - previous).total_seconds()
    total = math.fsum(energies)
    complete = gaps_s == 0 and missing_s == 0
    summary = {"scenario_id": s["scenario_id"], "site_id": s["site_id"], "year": s["year"],
        "design_id": d["design_id"], "claim": CLAIM, "weather_evidence": s["provenance"]["evidence_class"],
        "parameter_evidence": d["provenance"]["evidence_class"], "complete_year": complete,
        "known_net_Wh": total, "annual_net_Wh": total if complete else None,
        "annual_kWh_m2": total / 1000 / d["aperture_m2"] if complete else None,
        "annual_kWh_kWp": total / d["nominal_W"] if complete else None,
        "nominal_W": d["nominal_W"], "peak_ac_W": peak, "max_cell_C": max_temp,
        "auxiliary_Wh": math.fsum(aux), "clipping_Wh": math.fsum(clipped),
        "incident_Wh": math.fsum(incident_energy), "absorbed_Wh": math.fsum(absorbed_energy),
        "missing_s": missing_s, "uncovered_s": gaps_s, "imputed_s": imputed_s,
        "unavailable_s": unavailable_s, "mass_kg_m2": d["mass_kg_m2"], "heat_residual_W_m2": residual}
    return {"schema_version": "0.1.0", "claim": CLAIM, "scenario_sha256": digest(s),
            "design_sha256": digest(d), "summary": summary, "trace": trace}
