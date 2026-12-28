"""Post-study diagnostic for the width of the calibrated power envelopes."""

from fractions import Fraction
from statistics import median

from run import HERE, encoded, groups, load, read_projection


def diagnose():
    plan = load(HERE / "protocol.json")
    result = load(HERE / "results/study.json")
    daily, _ = read_projection(plan)
    days = groups(plan, daily)
    fitted = Fraction(result["june_fit"]["factor"])
    observed_june_delta = max(
        window.fine_delta_mW
        for day, _, _, windows in days if day[:7] == plan["calibration_month"] for window in windows
    )
    held_out = [(coarse, window) for day, _, coarse, windows in days if day[:7] in plan["held_out_months"]
                for window in windows if window.active]
    rating = plan["published_inverter_power_W"] * 1000
    widths = {}
    for label, multiplier in (("baseline", Fraction(1)), ("twice", Fraction(2)), ("june_fitted", fitted)):
        spans = []
        upper_exceeds = 0
        for coarse, window in held_out:
            headroom = coarse * multiplier / 2
            a, b = window.bins[0], window.bins[-1]
            upper = min(a, b) + headroom
            lower = max(0, max(a, b) - headroom)
            spans.append(upper - lower)
            upper_exceeds += upper > rating
        widths[label] = {"median_midpoint_width_W": median(spans) / 1000,
                         "midpoint_uppers_above_inverter_rating": upper_exceeds}
    return {
        "status": "PASS",
        "role": "post-study sensitivity using the uncapped nonnegative cones",
        "active_holdout_windows": len(held_out), "conditional_cones": widths,
        "absolute_coarse_independent_june_max_W_per_s": Fraction(observed_june_delta, 10_000),
        "heldout_windows_above_absolute_june_max": sum(
            w.fine_delta_mW > observed_june_delta for _, w in held_out
        ),
    }


if __name__ == "__main__":
    print(encoded(diagnose()).decode(), end="")
