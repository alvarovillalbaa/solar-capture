"""Uncalibrated, isothermal PV module: Barry et al. (2020), Appendix A1.

The lumped module temperature is also the cell temperature in this declared
model. Convection is the combined pure-convection coefficient of both faces;
it must not include the long-wave exchange represented explicitly here.
MPPT DC extraction persists when downstream AC is clipped. No empirical
calibration, coating feasibility, operating authority or annual yield follows.
"""

import hashlib
import json
import math
from pathlib import Path


VERSION = "1.0.1"
SCHEMA = "en01-radiative-transient-pv/" + VERSION
SIGMA = 5.670374419e-8  # NIST CODATA rounded display, W m^-2 K^-4.
T_REF_K = 298.15
ARMS = ("steady_convection", "steady_radiative",
        "transient_convection", "transient_radiative")
_SOURCE_PATH = Path(__file__)
SOURCE_SHA256 = hashlib.sha256(_SOURCE_PATH.read_bytes()).hexdigest()
_CARD_KEYS = set("aperture_m2 absorptance efficiency gamma_per_K wiring_efficiency "
                 "inverter_efficiency inverter_W fan_W tilt_deg emissivity_front "
                 "emissivity_back heat_capacity_J_m2K convection_W_m2K "
                 "temperature_domain_K".split())
_ROW_KEYS = set("duration_s G_W_m2 air_K sky_K ground_K".split())
_CHANNELS = ("incident", "absorbed", "unabsorbed", "dc", "convection",
             "sky_outgoing", "sky_incoming", "ground_outgoing", "ground_incoming",
             "radiation_outgoing", "radiation_incoming", "ac_raw", "export",
             "clipping", "fan", "net_export", "wiring_loss", "inverter_loss",
             "thermal_throughput")
_EVENT_NAMES = ("air_zero", "ac_clipping", "dc_floor")


class ModelError(ValueError):
    """Unsupported or numerically unresolved declared model input."""


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def _require(condition, message):
    if not condition:
        raise ModelError(message)


def _number(value, lower, upper, name):
    # Bounds precede isfinite: oversized Python integers must refuse cleanly.
    _require(type(value) in (int, float) and lower <= value <= upper,
             "unsupported numeric input: " + name)
    _require(math.isfinite(value), "nonfinite input: " + name)


def _beta(card, irradiance):
    light = irradiance if irradiance > 125 else 0.008 * irradiance ** 2
    return card["efficiency"] * light


def _validate(card, forcing, arm, step_s):
    _require(isinstance(card, dict) and set(card) == _CARD_KEYS,
             "exact numeric card fields required")
    bounds = {
        "aperture_m2": (0.01, 1e6), "absorptance": (0.01, 1),
        "efficiency": (0, 0.5), "gamma_per_K": (-0.01, 0),
        "wiring_efficiency": (0, 1), "inverter_efficiency": (0, 1),
        "inverter_W": (0, 1e9), "fan_W": (0, 1e6), "tilt_deg": (0, 90),
        "emissivity_front": (0, 1), "emissivity_back": (0, 1),
        "heat_capacity_J_m2K": (1, 1e7), "convection_W_m2K": (0.01, 1e4)}
    for key, (lower, upper) in bounds.items():
        _number(card[key], lower, upper, key)
    domain = card["temperature_domain_K"]
    _require(type(domain) is list and len(domain) == 2, "two temperature bounds required")
    for value in domain:
        _number(value, 213.15, 393.15, "temperature_domain_K")
    _require(domain[0] < domain[1], "ordered temperature domain required")
    _require(card["efficiency"] * (1 + card["gamma_per_K"] * (domain[0] - T_REF_K))
             <= card["absorptance"], "electrical efficiency exceeds absorbed fraction in domain")
    _require(isinstance(forcing, dict) and set(forcing) == {"initial_temperature_K", "rows"},
             "exact forcing fields required")
    _number(forcing["initial_temperature_K"], *domain, "initial_temperature_K")
    rows = forcing["rows"]
    _require(type(rows) is list and 1 <= len(rows) <= 1000, "bounded forcing rows required")
    _require(arm in ARMS, "unsupported arm")
    transient = arm.startswith("transient_")
    if transient:
        _number(step_s, 0.001, 60, "step_s")
    else:
        _require(step_s is None, "steady arm requires step_s=None")
    total_steps = 0
    for row in rows:
        _require(isinstance(row, dict) and set(row) == _ROW_KEYS, "exact forcing row fields required")
        _number(row["duration_s"], 0.001, 86400, "duration_s")
        _number(row["G_W_m2"], 0, 2000, "G_W_m2")
        for key in ("air_K", "sky_K", "ground_K"):
            _number(row[key], 100, 500, key)
        # This sufficient lower derivative bound also covers the DC floor.
        _require(card["convection_W_m2K"] + _beta(card, row["G_W_m2"])
                 * card["gamma_per_K"] > 0, "nonmonotone equilibrium domain")
        if transient:
            total_steps += math.ceil(row["duration_s"] / step_s)
    _require(math.fsum(r["duration_s"] for r in rows) <= 86400,
             "forcing duration exceeds one day")
    _require(total_steps <= 100000, "integration step budget exceeded")
    if transient:
        emissivity = (card["emissivity_front"] + card["emissivity_back"]
                      if arm.endswith("radiative") else 0)
        # Conservative upper Lipschitz bound, before all stage evaluations.
        rate = (card["convection_W_m2K"] + 4 * SIGMA * emissivity * domain[1] ** 3)
        rate /= card["heat_capacity_J_m2K"]
        _require(step_s * rate <= 1, "RK4 step exceeds supported monotone relaxation bound")


def _weights(card, radiative):
    if not radiative:
        return 0.0, 0.0
    front_sky = (1 + math.cos(math.radians(card["tilt_deg"]))) / 2
    back_sky = 1 - front_sky
    return (card["emissivity_front"] * front_sky + card["emissivity_back"] * back_sky,
            card["emissivity_front"] * back_sky + card["emissivity_back"] * front_sky)


def _powers(temperature, card, row, weights):
    """Instantaneous W for whole aperture; convection is signed outward."""
    _number(temperature, *card["temperature_domain_K"], "integrator temperature")
    area, irradiance = card["aperture_m2"], row["G_W_m2"]
    incident = area * irradiance
    absorbed = card["absorptance"] * incident
    dc = area * max(0, _beta(card, irradiance)
                    * (1 + card["gamma_per_K"] * (temperature - T_REF_K)))
    _require(dc <= absorbed + 1e-10, "DC exceeds absorbed shortwave power")
    convection = area * card["convection_W_m2K"] * (temperature - row["air_K"])
    ks, kg = weights
    sky_out = area * SIGMA * ks * temperature ** 4
    sky_in = area * SIGMA * ks * row["sky_K"] ** 4
    ground_out = area * SIGMA * kg * temperature ** 4
    ground_in = area * SIGMA * kg * row["ground_K"] ** 4
    outgoing = math.fsum((sky_out, ground_out))
    incoming = math.fsum((sky_in, ground_in))
    ac_raw = dc * card["wiring_efficiency"] * card["inverter_efficiency"]
    exported = min(ac_raw, card["inverter_W"])
    fan = card["fan_W"]  # Constant external electrical load; main card declares zero.
    powers = dict(zip(_CHANNELS, (
        incident, absorbed, incident - absorbed, dc, convection,
        sky_out, sky_in, ground_out, ground_in, outgoing, incoming,
        ac_raw, exported, ac_raw - exported, fan, exported - fan,
        dc * (1 - card["wiring_efficiency"]),
        dc * card["wiring_efficiency"] * (1 - card["inverter_efficiency"]),
        math.fsum((absorbed, dc, abs(convection), outgoing, incoming)))))
    return powers


def _net_heat(powers):
    return math.fsum((powers["absorbed"], -powers["dc"], -powers["convection"],
                      -powers["radiation_outgoing"], powers["radiation_incoming"]))


def _equilibrium(card, row, weights):
    lower, upper = card["temperature_domain_K"]
    low_heat = _net_heat(_powers(lower, card, row, weights))
    high_heat = _net_heat(_powers(upper, card, row, weights))
    _require(low_heat >= 0 and high_heat <= 0, "equilibrium outside temperature domain")
    if low_heat == 0:
        return lower
    if high_heat == 0:
        return upper
    for _ in range(100):
        middle = (lower + upper) / 2
        if middle == lower or middle == upper:
            break
        heat = _net_heat(_powers(middle, card, row, weights))
        if heat == 0:
            return middle
        if heat > 0:
            lower = middle
        else:
            upper = middle
    return min((lower, upper), key=lambda t: abs(_net_heat(_powers(t, card, row, weights))))


class _Accumulator:
    """Constant-memory compensated accumulation of quadrature increments."""

    def __init__(self):
        self.values = {key: [0.0, 0.0] for key in _CHANNELS}

    def add(self, key, value):
        total, correction = self.values[key]
        result = total + value
        correction += ((total - result) + value if abs(total) >= abs(value)
                       else (value - result) + total)
        self.values[key] = [result, correction]

    def energies(self):
        return {key + "_J": math.fsum(value) for key, value in self.values.items()}


def _ledger(energies, storage):
    return {**energies, "storage_J": storage,
            "balance_residual_J": math.fsum((energies["absorbed_J"], -energies["dc_J"],
                -energies["convection_J"], -energies["radiation_outgoing_J"],
                energies["radiation_incoming_J"], -storage))}


def _rk4(temperature, dt, card, row, weights, equilibrium):
    """One shared set of temperature stages for state and every quadrature."""
    capacity = card["heat_capacity_J_m2K"] * card["aperture_m2"]
    p1 = _powers(temperature, card, row, weights)
    k1 = _net_heat(p1) / capacity
    p2 = _powers(temperature + dt * k1 / 2, card, row, weights)
    k2 = _net_heat(p2) / capacity
    p3 = _powers(temperature + dt * k2 / 2, card, row, weights)
    k3 = _net_heat(p3) / capacity
    p4 = _powers(temperature + dt * k3, card, row, weights)
    k4 = _net_heat(p4) / capacity
    updated = temperature + dt * math.fsum((k1, 2*k2, 2*k3, k4)) / 6
    _number(updated, *card["temperature_domain_K"], "step endpoint temperature")
    _require(min(temperature, equilibrium) - 1e-10 <= updated
             <= max(temperature, equilibrium) + 1e-10, "RK4 relaxation overshoot")
    return updated, (p1, p2, p3, p4)


def _thresholds(card, row):
    """Kinks of absolute convection, clipped AC and the supported DC floor."""
    events = [("air_zero", row["air_K"])]
    beta, gamma = _beta(card, row["G_W_m2"]), card["gamma_per_K"]
    if beta > 0 and gamma != 0:
        events.append(("dc_floor", T_REF_K - 1 / gamma))
        scale = (card["aperture_m2"] * beta * card["wiring_efficiency"]
                 * card["inverter_efficiency"])
        if scale > 0:
            events.append(("ac_clipping", T_REF_K + (card["inverter_W"] / scale - 1) / gamma))
    lower, upper = card["temperature_domain_K"]
    return [(name, value) for name, value in events if lower <= value <= upper]


def _crossed(start, end, threshold):
    # An exact starting threshold is not a crossing; an ending one is.
    return start < threshold <= end or end <= threshold < start


def _event_step(temperature, dt, card, row, weights, equilibrium, events, handled):
    """Return the earliest crossing's post-crossing RK4 endpoint, never snap T.

    Time bisection uses temperature only. Its chosen endpoint's complete RK4
    stages are then used for every energy channel. A threshold is consumed for
    this monotone held-forcing interval, preventing floating-point zero-time
    recrossings. Coincident representable crossings can carry several labels.
    """
    updated, stages = _rk4(temperature, dt, card, row, weights, equilibrium)
    candidates = [(name, target) for name, target in events
                  if name not in handled and _crossed(temperature, updated, target)]
    if not candidates:
        return dt, updated, stages, ()
    direction = 1 if updated > temperature else -1
    _, target = min(candidates, key=lambda event: direction * event[1])
    if updated != target:
        lower, upper = 0.0, dt
        for _ in range(80):
            middle = (lower + upper) / 2
            if middle == lower or middle == upper:
                break
            trial, trial_stages = _rk4(temperature, middle, card, row, weights, equilibrium)
            if _crossed(temperature, trial, target):
                upper, updated, stages = middle, trial, trial_stages
                if trial == target:
                    break
            else:
                lower = middle
        dt = upper
    _require(dt > 0 and _crossed(temperature, updated, target),
             "unrepresentable positive event interval")
    crossed = tuple(name for name, value in events
                    if name not in handled and _crossed(temperature, updated, value))
    return dt, updated, stages, crossed


def simulate(card, forcing, arm, step_s=None):
    """Pure one-day bounded model; raise ModelError rather than clip temperatures.

    Each forcing row is constant on its entire interval. RK4 integrates all
    channels using the same four temperature states. Each original outer step
    is split at supported energy-channel kinks; integration_steps counts those
    original steps, while internal_substeps counts actual quadrature intervals.
    Event counts describe numerical crossings, not extra physical observations.
    Steady arms declare zero
    effective heat capacity and an instantaneous, massless equilibrium change.
    Segment start temperature retains the incoming state, not that massless jump.
    """
    _require(hashlib.sha256(_SOURCE_PATH.read_bytes()).hexdigest() == SOURCE_SHA256,
             "loaded implementation source drift")
    _validate(card, forcing, arm, step_s)
    weights = _weights(card, arm.endswith("radiative"))
    equilibria = [_equilibrium(card, row, weights) for row in forcing["rows"]]
    transient = arm.startswith("transient_")
    capacity = card["heat_capacity_J_m2K"] * card["aperture_m2"]
    initial = temperature = forcing["initial_temperature_K"]
    segments, time_s = [], 0.0
    for index, (row, equilibrium) in enumerate(zip(forcing["rows"], equilibria)):
        start = temperature
        accumulator = _Accumulator()
        duration = row["duration_s"]
        event_counts = {name: 0 for name in _EVENT_NAMES}
        internal_substeps = 0
        if transient:
            events = _thresholds(card, row)
            handled = {name for name, target in events if temperature == target}
            count = math.ceil(duration / step_s)
            for i in range(count):
                dt = min(step_s, duration - i * step_s)
                _require(dt > 0, "unrepresentable final integration interval")
                remaining = dt
                for _ in range(len(_EVENT_NAMES) + 1):
                    used, updated, stages, crossed = _event_step(
                        temperature, remaining, card, row, weights, equilibrium, events, handled)
                    p1, p2, p3, p4 = stages
                    for key in _CHANNELS:
                        accumulator.add(key, used * math.fsum((p1[key], 2*p2[key], 2*p3[key], p4[key])) / 6)
                    temperature = updated
                    internal_substeps += 1
                    for name in crossed:
                        event_counts[name] += 1
                        handled.add(name)
                    if used == remaining:
                        remaining = 0.0
                        break
                    remainder = remaining - used
                    _require(0 < remainder < remaining, "unrepresentable event-time remainder")
                    remaining = remainder
                _require(remaining == 0, "event subdivision budget exceeded")
            storage = capacity * (temperature - start)
        else:
            count = 0
            temperature = equilibrium
            for key, power in _powers(temperature, card, row, weights).items():
                accumulator.add(key, duration * power)
            storage = 0.0
        segments.append({"index": index, "start_s": time_s, "end_s": time_s + duration,
            "duration_s": duration, "start_temperature_K": start,
            "end_temperature_K": temperature, "equilibrium_temperature_K": equilibrium,
            "integration_steps": count, "internal_substeps": internal_substeps,
            "event_counts": event_counts, **_ledger(accumulator.energies(), storage)})
        time_s += duration
    energies = {key + "_J": math.fsum(s[key + "_J"] for s in segments) for key in _CHANNELS}
    temperatures = [initial] + [s["end_temperature_K"] for s in segments]
    summary = {"duration_s": math.fsum(r["duration_s"] for r in forcing["rows"]),
        "initial_temperature_K": initial, "final_temperature_K": temperature,
        "min_temperature_K": min(temperatures), "max_temperature_K": max(temperatures),
        "integration_steps": sum(s["integration_steps"] for s in segments),
        "internal_substeps": sum(s["internal_substeps"] for s in segments),
        "event_counts": {name: sum(s["event_counts"][name] for s in segments)
                         for name in _EVENT_NAMES},
        "effective_heat_capacity_J_m2K": card["heat_capacity_J_m2K"] if transient else 0.0,
        **_ledger(energies, math.fsum(s["storage_J"] for s in segments))}
    return {"schema": SCHEMA, "arm": arm, "step_s": step_s,
            "input_sha256": {"card": digest(card), "forcing": digest(forcing)},
            "source_sha256": SOURCE_SHA256, "summary": summary, "segments": segments}
