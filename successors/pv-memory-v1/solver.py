"""Exact active affine bounds and monotone response construction."""
from collections import defaultdict
from fractions import Fraction as Q
from itertools import combinations
from typing import NamedTuple


class Line(NamedTuple):
    intercept: Q
    slope: Q
    rows: tuple[int, ...]

    def at(self, x):
        return self.intercept + x*self.slope


ZERO = Line(Q(0), Q(0), ())


class Envelope:
    def __init__(self, samples, ordered, normalized):
        self.samples = samples
        self.grouped = defaultdict(list)
        self.lines = []
        for i, sample in enumerate(samples):
            self.grouped[sample.point].append(i)
            slope = -(sample.previous+sample.current) if normalized else -sample.previous
            self.lines.append(Line(sample.current, slope, (sample.index,)))
        self.ordered = ordered
        self.points = sorted(self.grouped)
        self.ranks = {y: i+1 for i, y in enumerate(sorted({y for _, y in self.points}))}

    def oracle(self, x):
        values = [line.at(x) for line in self.lines]
        j = min(range(len(values)), key=values.__getitem__)
        line = self.lines[j]
        active = Line(-line.intercept, -line.slope, line.rows) if values[j] < 0 else ZERO
        error = active.at(x)
        maxima = [None] * (len(self.ranks)+1)
        by_row = [None] * len(values)
        for point in self.points:
            group = self.grouped[point]
            k = max(group, key=values.__getitem__)
            lowest = min(group, key=values.__getitem__)
            rank = self.ranks[point[1]]
            if self.ordered:
                j = rank
                while j:
                    other = maxima[j]
                    if other is not None and values[other] > values[k]:
                        k = other
                    j -= j & -j
                j = rank
                while j < len(maxima):
                    other = maxima[j]
                    if other is None or values[k] > values[other]:
                        maxima[j] = k
                    j += j & -j
            pair = (values[k]-values[lowest])/2
            if pair > error:
                a, b = self.lines[k], self.lines[lowest]
                active = Line((a.intercept-b.intercept)/2, (a.slope-b.slope)/2, a.rows+b.rows)
                error = pair
            for i in group:
                by_row[i] = values[k]
        return error, active, [max(Q(0), d-error) for d in by_row]


def finite_minimum(lines, upper):
    def bound(x):
        return max(line.at(x) for line in lines)

    candidates = {Q(0), upper}
    for a, b in combinations(lines, 2):
        if a.slope != b.slope:
            x = (b.intercept-a.intercept)/(a.slope-b.slope)
            if 0 < x < upper:
                candidates.add(x)
    return min((bound(x), x) for x in candidates)


def optimize(envelope, upper, iteration_limit):
    lines = [ZERO]
    for i in range(iteration_limit):
        bound, x = finite_minimum(lines, upper)
        actual, line, assignment = envelope.oracle(x)
        assert actual >= bound
        if bound == actual:
            active = [candidate for candidate in lines if candidate.at(x) == bound]
            slopes = sorted(active, key=lambda candidate: candidate.slope)
            support = [slopes[-1]] if x == 0 else [slopes[0]] if x == upper else [slopes[0], slopes[-1]]
            return {'parameter': x, 'error_K': actual, 'attained': x < upper, 'active_rows': [a.rows for a in support],
                    'iterations': i+1, 'scaled_rise_K': assignment}
        assert line not in lines
        lines.append(line)
    raise ArithmeticError('registered affine-line limit')


def steady(envelope):
    actual, line, assignment = envelope.oracle(Q(0))
    return {'error_K': actual, 'active_rows': [line.rows], 'scaled_rise_K': assignment}
