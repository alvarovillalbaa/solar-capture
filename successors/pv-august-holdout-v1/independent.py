"""Reconstruct source admission, training certificates, recursion and scores."""

from collections import Counter
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
from fractions import Fraction as Q
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'pv-memory-transfer-v1'))
from source import linked, parent_modules
from verify import costs, fit_certificate, require, scan_band, trajectory
sys.path.pop(0)

Row = parent_modules()[0].Row


def decode(path, month):
    fields = ('Date', 'Time', 'Pm', 'Voc', 'Isc', 'Tbom', 'Gpoa', 'Gglob_hor',
              'Gdiff_hor', 'RH_AIR', 'AIR_TEMP', 'WIND_SPEED')
    header, *lines = path.read_text(encoding='ascii').splitlines()
    require(tuple(value.strip() for value in header.split(';')) == fields, 'literal August header')
    for index, line in enumerate(lines):
        row = dict(zip(fields, (value.strip() for value in line.split(';')), strict=True))
        day, mm, year = map(int, row['Date'].split('.'))
        at = datetime(year, mm, day, *map(int, row['Time'].split(':')))
        require(at.isoformat()[:7] == month, 'literal August month')
        values, reasons = {}, []
        for key in ('Tbom', 'AIR_TEMP', 'Gpoa', 'WIND_SPEED'):
            token = row[key]
            if token in ('', 'NA', 'NaN', 'nan'):
                values[key] = None
                reasons.append(f'missing:{key}')
            else:
                try:
                    values[key] = Q(Decimal(token))
                except (InvalidOperation, ValueError, OverflowError) as error:
                    raise ValueError(f'invalid thermal slot {index}/{key}') from error
        for key, reason in (('Gpoa', 'negative:irradiance'), ('WIND_SPEED', 'negative:wind')):
            value = values[key]
            if value is not None and value < 0:
                reasons.append(reason)
        yield Row(index, at.isoformat(), values['Gpoa'], values['WIND_SPEED'], values['AIR_TEMP'],
                  values['Tbom'], tuple(reasons)), at


def reconstruct(path, month, seconds, study):
    left = earlier = None
    ledger, links = [], []
    linked_ids, seeds, admitted = set(), set(), set()
    row_count = 0
    for right, now in decode(path, month):
        row_count += 1
        if not right.reasons:
            admitted.add(right.source_row)
        if earlier is None:
            reasons = ['first']
        else:
            require(now > earlier, 'strict literal time order')
            reasons = []
            if now != earlier + timedelta(seconds=seconds):
                reasons.append('interval')
            if left.reasons or right.reasons:
                reasons.append('endpoint_refused')
            if not reasons:
                links.append((left, right))
                if left.source_row not in linked_ids:
                    seeds.add(left.source_row)
                linked_ids.update((left.source_row, right.source_row))
        earlier, left = now, right
        ledger.append({'source_row': right.source_row, 'source_reasons': list(right.reasons),
                       'link_reasons': reasons})
    counts = {'literal_rows': row_count, 'inherited_refused_rows': row_count - len(admitted),
              'adjacent_pairs': row_count - 1, 'five_minute_links': len(links), 'linked_segments': len(seeds),
              'admitted_isolated_rows': len(admitted - linked_ids),
              'link_refusal_reasons': dict(Counter(why for row in ledger for why in row['link_reasons']))}
    require(ledger == study['august_row_ledger'] and counts == study['counts']['august'] and
            [b.source_row for _, b in links] == study['august_edges'], 'complete August admission ledger')
    return links, seeds


def rebuild_ticks(links, band, rho, scale, saved):
    def integer_tick(value, upper):
        whole, remainder = divmod(value.numerator, value.denominator)
        return whole + (upper and remainder > 0)

    last, ticks = None, None
    for (left, right), (low, high), row in zip(links, band, saved, strict=True):
        if left.source_row != last:
            ticks = [integer_tick(scale * left.backside, i % 2) for i in range(4)]
        base = (1 - rho) * left.air
        ticks = [integer_tick(rho * tick + scale * (base + drive), i % 2)
                 for i, (tick, drive) in enumerate(zip(ticks, (low, low, high, high), strict=True))]
        require(row == [right.source_row, *ticks], 'independent directed tick')
        last = right.source_row


def check_scores(links, predictions, scale, report, limits):
    measured = {right.source_row: right.backside for _, right in links
                if limits is None or limits[0] <= datetime.fromisoformat(right.label).day <= limits[1]}
    errors = {}
    for name, card in predictions.items():
        errors[name] = {i: abs(sum((Q(v, scale) for v in ticks), Q(0)) / 4 - measured[i])
                        for i, *ticks in card['forecasts'] if i in measured}
        require(set(errors[name]) == measured.keys(), 'all observed scores')
        scores = report['scores'][name]
        require(Q(scores['MAE_K']) * len(measured) == sum(errors[name].values()) and
                Q(scores['maximum_K']) == max(errors[name].values()), 'exact reported absolute errors')
    begin, end = errors['left_memory'], errors['right_memory']
    matched = Counter('ending_better' if end[i] < begin[i] else
                      'beginning_better' if begin[i] < end[i] else 'equal' for i in measured)
    require(report['links'] == len(measured) and report['matched_memory'] ==
            {key: matched[key] for key in ('ending_better', 'beginning_better', 'equal')}, 'matched scores')
    return len(measured)


def audit(protocol, parent, path, study):
    _, training = linked(parent, independent=True)
    require(len(training) == study['counts']['july_training_links'] and
            [b.source_row for _, b in training] == study['training_edges'] and
            all(a.label[:7] == b.label[:7] == protocol['training_month'] for a, b in training),
            'strict July calibration')
    links, seeds = reconstruct(path, protocol['evaluation_month'], parent['seconds_per_link'], study)
    predictions = study['predictions']
    require(set(predictions) == {'left_steady', 'right_steady', 'left_memory', 'right_memory', 'persistence'},
            'all specified arms exactly once')
    points = [(left.G, -left.wind) for left, _ in links]
    scale = parent['forecast_ticks_per_K']
    strips = supports = 0
    for name, card in predictions.items():
        if name == 'persistence':
            rho, band = Q(1), [(Q(0), Q(0))] * len(links)
        else:
            side, arm = name.split('_')
            rho, budget, n_support = fit_certificate(training, side, arm, card, parent)
            calibration = [costs(pair, side, rho) for pair in training]
            cap, outside, bands = scan_band(calibration, [point for point, _ in calibration] + points, budget)
            require(cap == Q(card['cap_scaled_rise_K']) and outside == card['queries_without_training_successor'],
                    'ordered extension cap and support')
            for (_, target), (low, high) in zip(calibration, bands[:len(training)], strict=True):
                require(0 <= low <= high <= cap and target - budget <= low <= high <= target + budget,
                        'all July training strips feasible at the certified optimum')
            strips += len(training)
            supports += n_support
            band = bands[len(training):]
            require(all(0 <= low <= high <= cap for low, high in band), 'August ordered extension')
        saved = card['forecasts']
        rebuild_ticks(links, band, rho, scale, saved)
        require(trajectory(links, 'left', rho, band, saved, scale) == len(seeds),
                'exact unrounded trajectories and shared segment starts')
    report = study['scores']
    count = check_scores(links, predictions, scale, report['pooled'], None)
    scored = 0
    for limits, block in zip(protocol['calendar_blocks'], report['blocks'], strict=True):
        require(limits == block['days'], 'fixed score blocks')
        scored += check_scores(links, predictions, scale, block, limits)
    scores = report['pooled']['scores']
    gains = {metric: Q(scores['left_memory'][metric]) - Q(scores['right_memory'][metric])
             for metric in ('MAE_K', 'maximum_K')}
    require(scored == count and report['primary_gain_K'] == {m: str(v) for m, v in gains.items()} and
            report['both_primary_errors_lower'] == all(v > 0 for v in gains.values()),
            'primary comparison and exhaustive score blocks')
    return {'status': 'PASS', 'freeze_sha256': study['freeze_sha256'], 'counts': study['counts'],
            'august_thermal_slots_reopened': 4 * study['counts']['august']['literal_rows'],
            'july_supporting_lines': supports, 'july_training_strips': strips,
            'five_minute_initial_observations': len(seeds),
            'directed_ticks_reproduced': len(links) * len(predictions) * 4,
            'exact_trajectory_endpoints_enclosed': len(links) * len(predictions) * 2,
            'scored_forecasts': len(links) * len(predictions)}
