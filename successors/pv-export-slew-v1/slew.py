"""Pointwise maximal export under adjacent ramp constraints."""

from itertools import groupby


def runs(quarters):
    """Join admitted quarters into runs without inventing values across gaps."""
    for covered, group in groupby(enumerate(quarters), key=lambda item: item[1] is not None):
        if covered:
            blocks = list(group)
            yield blocks[0][0], tuple(p for _, block in blocks for p in block)


def aggregate(tape, width):
    if width == 1:
        return tape
    return tuple(sum(tape[i:i + width]) for i in range(0, len(tape), width))


def greatest(availability, step):
    rising = [availability[0]]
    for upper in availability[1:]:
        rising.append(min(upper, rising[-1] + step))
    symmetric = rising.copy()
    for i in range(len(symmetric) - 2, -1, -1):
        symmetric[i] = min(symmetric[i], symmetric[i + 1] + step)
    return rising, symmetric
