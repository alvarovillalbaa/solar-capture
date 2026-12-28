"""One-sided margins for archived future point power readings."""

from collections import defaultdict
from fractions import Fraction as Q
from hashlib import sha256
from math import ceil
from typing import NamedTuple


class Link(NamedTuple):
    row: int
    day: str
    profile: Q
    origin_dc: Q
    ramp_scale: Q
    observed: Q


def inputs(link, arm):
    center = link.origin_dc if arm == "measured_dc_day" else link.profile
    scale = link.ramp_scale if arm == "profile_ramp_day" else Q(1)
    return center, scale


def fit(links, arm, target):
    scores = defaultdict(list)
    for link in links:
        center, scale = inputs(link, arm)
        unit = str(link.row) if arm == "profile_point" else link.day
        scores[unit].append(max(Q(0), center - link.observed) / scale)
    maxima = {key: max(values) for key, values in scores.items()}
    n = len(maxima)
    rank = ceil((n + 1) * target)
    return {"units": n, "rank": rank, "quantile_W": sorted(maxima.values())[rank - 1] if rank <= n else None,
            "unit_maxima_W": maxima}


def lower(link, arm, quantile):
    if quantile is None:
        return Q(0)
    center, scale = inputs(link, arm)
    return max(Q(0), center - quantile * scale)


def metrics(links, arm, quantile):
    groups = defaultdict(list)
    tape = sha256()
    for link in links:
        value = lower(link, arm, quantile)
        groups[link.day].append((value, max(Q(0), value - link.observed)))
        tape.update(f"{link.row}|{value}\n".encode())
    days = {}
    for day, series in groups.items():
        days[day] = {"links": len(series), "misses": sum(miss > 0 for _, miss in series),
                     "zero_floors": sum(not value for value, _ in series),
                     "sum_lower_W": sum(value for value, _ in series),
                     "sum_shortfall_W": sum(miss for _, miss in series),
                     "maximum_shortfall_W": max(miss for _, miss in series)}
    count = len(links)
    return {"days": len(days), "links": count, "covered_days": sum(row["misses"] == 0 for row in days.values()),
            "covered_links": count - sum(row["misses"] for row in days.values()),
            "zero_floors": sum(row["zero_floors"] for row in days.values()),
            "mean_lower_W": sum(row["sum_lower_W"] for row in days.values()) / count,
            "mean_shortfall_W": sum(row["sum_shortfall_W"] for row in days.values()) / count,
            "maximum_shortfall_W": max(row["maximum_shortfall_W"] for row in days.values()),
            "lower_tape_sha256": tape.hexdigest(), "by_day": days}
