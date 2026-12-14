"""Fit and score directional forecast bands using completed measurements."""

from fractions import Fraction
from math import ceil
from typing import NamedTuple


class History(NamedTuple):
    center_mW: int
    regime: str


class Score(NamedTuple):
    covered_bins: int
    energy_covered: bool
    midpoint_width_scaled_mW: int
    energy_width_scaled_mW_bins: int


def require(condition, message):
    if not condition:
        raise ValueError(message)


def observed_history(past, threshold):
    center = past[-1]
    if max(past) - min(past) >= threshold:
        return History(center, "variable")
    return History(center, "quiet_low" if center < threshold else "quiet_generating")


def monotone_widths(deviations, floor, probability):
    widths = []
    width = floor
    for values in deviations:
        rank = ceil(len(values) * probability)
        require(rank > 0, "fit quantile needs observed development values")
        width = max(width, sorted(values)[rank - 1])
        widths.append(width)
    return tuple(widths)


def fit(windows, spec):
    steps = spec["steps"]
    floor = spec["minimum_half_width_W"] * 1000
    probability = Fraction(spec["fit_quantile"])

    def learn(records):
        differences = zip(*(tuple(y - row.history.center_mW for y in row.target) for row in records), strict=True)
        deviations = list(differences)
        require(len(deviations) == steps, "complete development target horizon")
        return tuple(
            monotone_widths(([max(0, sign * diff) for diff in values] for values in deviations), floor, probability)
            for sign in (-1, 1)
        )

    linear = tuple(1000 * (j + 1) * spec["step_s"] for j in range(steps))
    pooled = learn(windows)
    by_regime = {state: [x for x in windows if x.history.regime == state]
                 for state in ("variable", "quiet_low", "quiet_generating")}
    return {
        "constant": {"pooled": (linear, linear)},
        "horizon": {"pooled": pooled},
        "conditioned": {state: learn(records) if records else pooled for state, records in by_regime.items()},
    }, {state: len(records) for state, records in by_regime.items()}


def template(model, history):
    return model["pooled"] if "pooled" in model else model[history.regime]


def deviation_score(history, target, widths):
    chosen_num, chosen_den = 0, 1
    for value, down, up in zip(target, *widths, strict=True):
        diff = value - history.center_mW
        side = up if diff >= 0 else down
        positive = abs(diff)
        if positive * chosen_den > chosen_num * side:
            chosen_num, chosen_den = positive, side
    return Fraction(chosen_num, chosen_den)


def calibrate(models, days, probability):
    output = {}
    rank = ceil((len(days) + 1) * probability)
    require(1 <= rank <= len(days), "finite rank on whole calibration days")
    for name, model in models.items():
        residuals = {
            day: max(deviation_score(row.history, row.target, template(model, row.history)) for row in rows)
            for day, rows in days.items()
        }
        sorted_scores = sorted(residuals.values())
        scale = sorted_scores[rank - 1]
        require(sum(s < scale for s in residuals.values()) < rank <= sum(s <= scale for s in residuals.values()),
                "independent rank certificate")
        output[name] = {"multiplier": scale, "day_rank": rank, "daily_scores": residuals}
    return output


def forecast(history, widths, multiplier, cap_mW):
    """Return exact bands using only the available origin feature object."""
    if cap_mW is not None and history.center_mW > cap_mW:
        return None
    n, d = multiplier.numerator, multiplier.denominator
    anchor = history.center_mW * d
    lower = tuple(max(0, anchor - n * w) for w in widths[0])
    upper = tuple(anchor + n * w for w in widths[1])
    if cap_mW is not None:
        upper = tuple(min(cap_mW * d, u) for u in upper)
    return lower, upper


def score(target, interval, denominator, middle):
    lo, hi = interval
    scaled = tuple(v * denominator for v in target)
    okay = sum(l <= v <= u for l, v, u in zip(lo, scaled, hi, strict=True))
    low_sum, high_sum = sum(lo), sum(hi)
    energy_ok = low_sum <= sum(scaled) <= high_sum
    require(okay < len(target) or energy_ok, "joint path coverage implies integrated energy coverage")
    return Score(okay, energy_ok, hi[middle] - lo[middle], high_sum - low_sum)
