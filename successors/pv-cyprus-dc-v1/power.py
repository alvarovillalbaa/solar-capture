"""Exact scalar calibration and point-power attribution."""

from fractions import Fraction as Q


def response(irradiance, temperature, gamma):
    if irradiance < 0:
        raise ValueError("nonnegative irradiance")
    g = Q(irradiance) / 1000 if irradiance > 125 else Q("0.008") * irradiance**2 / 1000
    factor = 1 + gamma * (temperature - 25)
    if factor < 0:
        raise ValueError("nonnegative response in registered physical support")
    return g * factor


def fit_scale(training, gamma):
    samples = [(response(g, t, gamma), y) for g, t, y in training]
    amount = sum(x * x for x, _ in samples)
    if amount <= 0:
        raise ValueError("positive training support")
    factor = max(Q(0), sum(x * y for x, y in samples) / amount)
    gradient = sum(x * (factor * x - y) for x, y in samples)
    if gradient < 0 or (factor and gradient != 0):
        raise ValueError("exact nonnegative least-squares stationarity")
    return factor


def attribution(scale, gamma, g0, g1, model_t, measured_t, measured_dc):
    a = scale * response(g0, model_t, gamma)
    b = scale * response(g1, model_t, gamma)
    c = scale * response(g1, measured_t, gamma)
    components = (a - b, b - c, c - measured_dc)
    if sum(components) != a - measured_dc:
        raise ValueError("signed power components must close")
    return components
