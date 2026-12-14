"""Extract one sparse laboratory table and interpolate without filling blank cells."""

from bisect import bisect_left
from fractions import Fraction as Q
from typing import NamedTuple
from xml.etree import ElementTree as ET
from zipfile import ZipFile


class Grid(NamedTuple):
    irradiance: tuple
    temperatures: tuple
    cells: dict


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_grid(path, sheet, layout, blanks):
    with ZipFile(path) as book:
        tree = ET.fromstring(book.read(sheet))
        strings = [''.join(n.itertext()) for n in ET.fromstring(book.read('xl/sharedStrings.xml'))]
    named = {node.get('r'): node for node in tree.findall('.//{*}c')}

    def value(address):
        node = named[address]
        data = node.find('{*}v')
        require(data is not None and node.find('{*}f') is None, f'published literal at {address}')
        if node.get('t') == 's':
            require(address in blanks and strings[int(data.text)] == '', f'published blank at {address}')
            return None
        require(node.get('t') is None and address not in blanks, f'published measured number at {address}')
        return Q(data.text)

    reference = layout['temperature_row']
    cols = layout['power_columns']
    temperatures = tuple(value(f'{col}{reference}') for col in cols)
    rows = layout['irradiance_rows']
    irradiance = {value(f"{layout['irradiance_column']}{row}"): row for row in rows}
    require(len(irradiance) == len(rows) and tuple(sorted(set(temperatures))) == temperatures,
            'unique published measurement axes')
    cells = {}
    for g, row in irradiance.items():
        for t, column in zip(temperatures, cols, strict=True):
            address = f'{column}{row}'
            power = value(address)
            require(power is None or power > 0, 'positive measured power')
            cells[g, t] = (address, power)
    require({address for address, power in cells.values() if power is None} == set(blanks),
            'all published blanks retained')
    return Grid(tuple(sorted(irradiance)), temperatures, cells)


def weights(knots, x):
    index = bisect_left(knots, x)
    require(knots[0] <= x <= knots[-1], 'query inside the published axes')
    if knots[index] == x:
        return [(x, Q(1))]
    lo, hi = knots[index - 1:index + 1]
    part = Q(x - lo, hi - lo)
    return [(lo, 1 - part), (hi, part)]


def interpolate(grid, irradiance, temperature):
    addresses = [(g, t, a*b) for g, a in weights(grid.irradiance, irradiance)
                 for t, b in weights(grid.temperatures, temperature)]
    missing = [grid.cells[g, t][0] for g, t, _ in addresses if grid.cells[g, t][1] is None]
    if missing:
        return sorted(missing), None
    contributions = [(g, grid.cells[g, t][1]*w) for g, t, w in addresses]
    watts = sum(moment for _, moment in contributions)
    ratio = irradiance * sum(weighted_power/g for g, weighted_power in contributions)
    return [], (watts, ratio)
