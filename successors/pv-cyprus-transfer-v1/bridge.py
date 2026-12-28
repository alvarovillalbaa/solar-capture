"""Compose a stable linear update under a fixed weather input."""

from fractions import Fraction as Q


def compose(rho, interval_steps):
    if not 0 <= rho < 1 or interval_steps < 1:
        raise ValueError("stable fit and positive interval multiplier")
    accumulated = sum(rho**k for k in range(interval_steps))
    coefficient = rho**interval_steps
    if (1 - rho) * accumulated != 1 - coefficient:
        raise ValueError("stationary thermal response must be preserved")
    return coefficient, accumulated


def direct(state, air, rho, increment):
    return rho * state + (1 - rho) * air + increment


def faiman(solar, wind, air):
    return air + solar / (Q(25) + Q("6.84") * wind)


def check_steps(coefficient, increments, links, steps, recursive, one_step, ticks):
    """Reproduce each midpoint using the original update, repeated explicitly."""
    rho = float(coefficient)
    prior = None
    for drive, (left, right), carried, refreshed in zip(increments, links, recursive, one_step, strict=True):
        if prior != left.source_row:
            state = float(left.backside)
        measured = float(left.backside)
        ambient = float(left.air)
        rise = (float(drive[0]) + float(drive[1])) / 2
        for _ in range(steps):
            state += (1 - rho) * (ambient - state) + rise
            measured += (1 - rho) * (ambient - measured) + rise
        if abs(state - carried / ticks) >= 1e-9 or abs(measured - refreshed / ticks) >= 1e-9:
            raise ValueError("independent repeated-step forecast mismatch")
        prior = right.source_row
