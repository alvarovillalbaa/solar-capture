"""Irradiance features confined to a forecast's origin and prior labels."""

from collections import defaultdict
from datetime import datetime, timedelta
from fractions import Fraction as Q
from statistics import median
from typing import NamedTuple


class Origin(NamedTuple):
    label: str
    irradiance: Q
    previous: Q | None


def available(value, support):
    return value is not None and support[0] <= value <= support[1]


def origins(rows, seconds, support):
    step = timedelta(seconds=seconds)
    history = {}
    for row in rows:
        if available(row.G, support):
            stamp = datetime.fromisoformat(row.label)
            previous = stamp - step
            earlier = history.get(previous) if previous.date() == stamp.date() else None
            yield row.source_row, Origin(row.label, row.G, earlier)
            history[stamp] = row.G


def profile(rows, start, stop, support, minimum):
    bins = defaultdict(list)
    for row in rows:
        if start <= row.label[:10] < stop and available(row.G, support):
            bins[row.label[11:]].append(row.G)
    return {clock: (median(values), len(values)) for clock, values in sorted(bins.items())
            if len(values) >= minimum}


def clip(value, support):
    return min(support[1], max(support[0], value))


def raw_trend(origin, support):
    if origin.previous is None:
        return origin.irradiance
    return clip(2 * origin.irradiance - origin.previous, support)


def deviations(origin, profile, seconds):
    if origin.previous is None:
        return None
    stamp = datetime.fromisoformat(origin.label)
    step = timedelta(seconds=seconds)
    clocks = [(stamp + i * step).time().isoformat() for i in (-1, 0, 1)]
    if any(clock not in profile for clock in clocks):
        return None
    before, now, end = (profile[clock][0] for clock in clocks)
    current = origin.irradiance - now
    return end, current, current - (origin.previous - before)


def prediction(origin, features, a, b, support):
    if features is None:
        return origin.irradiance
    end, departure, change = features
    return clip(end + a * departure + b * change, support)
