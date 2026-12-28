"""Verify exact gains, row admission and scores with separate geometry."""

from collections import Counter, defaultdict
import csv
from datetime import datetime
from fractions import Fraction as Q
from itertools import product
from xml.dom import minidom
from zipfile import ZipFile


def need(condition, detail):
    if not condition:
        raise ValueError(detail)


def matrix(book, prior, power):
    with ZipFile(book) as zipped:
        sheet = minidom.parseString(zipped.read(power["workbook_sheet"]))
    tokens = {
        cell.getAttribute("r"): Q(cell.getElementsByTagName("v")[0].firstChild.nodeValue)
        for cell in sheet.getElementsByTagName("c")
        if not cell.getAttribute("t") and cell.getElementsByTagName("v")
    }
    spec = prior["matrix_cells"]
    cols = spec["power_columns"]
    ts = {c: tokens[c + str(spec["temperature_row"])] for c in cols}
    gs = {r: tokens[spec["irradiance_column"] + str(r)] for r in spec["irradiance_rows"]}
    table = {(g, t): tokens.get(c + str(r)) for r, g in gs.items() for c, t in ts.items()}
    need(sum(v is None for v in table.values()) == len(prior["published_blank_cells"]),
         "matching missing measurement count")
    return table, sorted(gs.values()), sorted(ts.values()), tokens["C8"], tokens["K9"] / 100


def local_weights(nodes, x):
    if x in nodes:
        return {x: Q(1)}
    for left, right in zip(nodes, nodes[1:]):
        if left < x < right:
            return {left: (right - x) / (right - left), right: (x - left) / (right - left)}
    raise ValueError("outside exact measured grid")


def oriented_area(a, b, point):
    return (b[0] - a[0]) * (point[1] - a[1]) - (point[0] - a[0]) * (b[1] - a[1])


def forecast(grid, g, t):
    values, gs, ts, t0, gamma = grid
    wg, wt = local_weights(gs, g), local_weights(ts, t)
    loc = list(product(wg, wt))
    available = [p for p in loc if values[p] is not None]
    if len(available) == len(loc):
        coeff = [wg[x] * wt[y] for x, y in available]
        role = "rectangular"
    elif len(loc) == 4 and len(available) == 3:
        a, b, c = available
        total = oriented_area(a, b, c)
        coeff = [oriented_area(u, v, (g, t)) / total for u, v in ((b, c), (c, a), (a, b))]
        if min(coeff) < 0:
            return "outside_local_hull", None
        need(sum(coeff) == 1, "barycentric partition")
        role = "triangle_added"
    else:
        return "outside_local_hull", None
    reference = (1 + gamma * (t - t0)) * sum(values[x, t0] * w for x, w in wg.items())
    pairs = list(zip(available, coeff, strict=True))
    watts = sum(values[p] * w for p, w in pairs)
    scaled = sum(g * values[p] * w / p[0] for p, w in pairs)
    return role, [reference, watts, scaled]


def samples(path, grid, month):
    _, gs, ts, _, _ = grid
    with path.open(newline="", encoding="ascii") as file:
        reader = csv.reader(file, delimiter=";")
        header = [x.strip() for x in next(reader)]
        date, time, power, irradiance, temperature = (header.index(k) for k in ("Date", "Time", "Pm", "Gpoa", "Tbom"))
        for i, raw in enumerate(reader, 2):
            year, mon, day = reversed(raw[date].split("."))
            instant = datetime.fromisoformat(f"{year}-{mon}-{day}T{raw[time]}")
            need(instant.strftime("%Y-%m") == month and len(raw) == len(header), "original dated sample row")
            y, g, t = [(None if raw[k].strip().lower() in {"", "na", "nan"} else Q(raw[k]))
                       for k in (power, irradiance, temperature)]
            predicts = None
            if None in (y, g, t):
                role = "missing_reading"
            elif y < 0:
                role = "negative_power"
            elif not gs[0] <= g <= gs[-1]:
                role = "outside_irradiance"
            elif not ts[0] <= t <= ts[-1]:
                role = "outside_temperature"
            else:
                role, predicts = forecast(grid, g, t)
            yield i, int(day), y, role, predicts


def verify_gain(group, variable, gain):
    total = strict = at_or_below = Q(0)
    actual_knot = False
    for _, _, y, role, p in group:
        if role != "rectangular":
            continue
        total += p[variable]
        cross = gain * p[variable]
        actual_knot |= y == cross
        if y < cross:
            strict += p[variable]
        if y <= cross:
            at_or_below += p[variable]
    need(actual_knot and strict * 2 < total <= at_or_below * 2, "July lower weighted median")


def verify_group(group, roles, models, gains, saved):
    checked = 0
    for role in roles:
        rows = [(day, y, p) for _, day, y, kind, p in group if kind == role]
        comparison = saved[role]
        need(len(rows) == comparison["points"], "matched cohort")
        if not rows:
            continue
        for arm, multipliers in (("raw", [Q(1)] * len(gains)), ("july_gain", gains)):
            for j, model in enumerate(models):
                mae = bias = worst = Q(0)
                days, counts = defaultdict(Q), Counter()
                for day, y, p in rows:
                    error = p[j] * multipliers[j] - y
                    diff = abs(error) - abs(p[0] * multipliers[0] - y)
                    bias += error
                    absolute = abs(error)
                    mae += absolute
                    worst = max(worst, absolute)
                    days[day] += diff
                    counts["wins" if diff < 0 else "losses" if diff > 0 else "ties"] += 1
                stored = comparison[arm][model]
                need(Q(stored["MAE_W"]) * len(rows) == mae and Q(stored["bias_W"]) * len(rows) == bias
                     and Q(stored["maximum_abs_W"]) == worst, "literal point error ledger")
                need(all(stored[k] == counts[k] for k in ("wins", "losses", "ties"))
                     and stored["better_days"] == sum(x < 0 for x in days.values())
                     and stored["worse_days"] == sum(x > 0 for x in days.values())
                     and stored["tied_days"] == sum(x == 0 for x in days.values()), "matched day and point comparisons")
                checked += len(rows)
    return checked


def audit(plan, prior, owner, book, power, marker, saved):
    need(all(saved[k] == v for k, v in marker.items()), "original study metadata")
    models = plan["models"]
    gains = [Q(saved["gains"][m]) for m in models]
    grid = matrix(book, prior, power)
    residuals = addresses = 0
    need(saved["runs"].keys() == plan["months"].keys(), "complete month roster")
    for month, filename in plan["months"].items():
        group = list(samples(owner / filename, grid, month))
        month_data = saved["runs"][month]
        need([[i, role] for i, _, _, role, _ in group] == month_data["ledger"]
             and Counter(v[3] for v in group) == month_data["counts"], "exact complete source positions and support calls")
        if month == plan["fit_month"]:
            need(saved["gain_calibration_rows"] == sum(v[3] == "rectangular" for v in group), "July only")
            for j, gain in enumerate(gains):
                verify_gain(group, j, gain)
        residuals += verify_group(group, ("rectangular", "triangle_added"), models, gains, month_data["comparison"])
        addresses += len(group)
    return {"status": "PASS", "full_source_addresses": addresses, "gain_conditions": len(gains), "residual_checks": residuals}
