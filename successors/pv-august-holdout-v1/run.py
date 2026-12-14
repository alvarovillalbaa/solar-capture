"""Capture or replay a frozen adjacent-month thermal forecast comparison."""

import argparse
import csv
from datetime import datetime
from fractions import Fraction as Q
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
TRANSFER = HERE.parent / 'pv-memory-transfer-v1'
INTAKE = HERE.parent / 'measured-module-intake-v1'
sys.path.insert(0, str(TRANSFER))
import forecast
import source
sys.path.pop(0)

spec = importlib.util.spec_from_file_location('_pv_august_numeric', INTAKE / 'source.py')
intake = importlib.util.module_from_spec(spec)
spec.loader.exec_module(intake)
record, _, _ = source.parent_modules()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_rows(path, protocol):
    fields = protocol['thermal_fields']
    with path.open(newline='', encoding='ascii') as stream:
        table = csv.reader(stream, delimiter=';')
        header = [cell.strip() for cell in next(table)]
        require(header == protocol['raw_header'], 'August header')
        for index, cells in enumerate(table):
            require(len(cells) == len(header), f'August field count on row {index}')
            at = datetime.strptime(' '.join(cells[:2]), '%d.%m.%Y %H:%M:%S').isoformat()
            require(at[:7] == protocol['evaluation_month'], f'August date on row {index}')
            values = {key: intake.number(cells[header.index(key)].strip()) for key in fields}
            reasons = [f'missing:{key}' for key in ('Tbom', 'AIR_TEMP', 'Gpoa', 'WIND_SPEED')
                       if values[key] is None]
            for key, label in (('Gpoa', 'irradiance'), ('WIND_SPEED', 'wind')):
                if values[key] is not None and values[key] < 0:
                    reasons.append(f'negative:{label}')
            yield record.Row(index, at, *(values[key] for key in fields), tuple(reasons))


def origin_inputs(links):
    """Keep future labels for alignment and expose only observed segment seeds."""
    last = None
    available = []
    for left, right in links:
        seed = left.backside if last != left.source_row else None
        available.append((left._replace(backside=seed),
                          record.Row(right.source_row, right.label, None, None, None, None, ())))
        last = right.source_row
    return available


def fit_all(training, parent):
    cards = {}
    for side in parent['forcing_modes']:
        samples = list(record.samples(training, side))
        for arm in ('steady', 'memory'):
            rho, optimal = forecast.fit(samples, arm, parent)
            cards[f'{side}_{arm}'] = (samples, rho, optimal['error_K'], optimal['active_rows'])
    return cards


def predict_all(cards, available, scale):
    queries = [(left.G, -left.wind) for left, _ in available]
    predictions = {}
    for name, (samples, rho, budget, active) in cards.items():
        cap, outside, drive = forecast.extend(samples, queries, rho, budget)
        predictions[name] = {'coefficient': str(rho), 'training_error_K': str(budget),
                             'active_training_rows': [list(rows) for rows in active],
                             'cap_scaled_rise_K': str(cap),
                             'queries_without_training_successor': outside,
                             'forecasts': forecast.predict(available, 'left', rho, drive, scale)}
    zeros = [(Q(0), Q(0))] * len(available)
    predictions['persistence'] = {'forecasts': forecast.predict(available, 'left', Q(1), zeros, scale)}
    return predictions


def summarize(links, predictions, scale, blocks):
    errors = {}
    days = [int(end.label[8:10]) for _, end in links]
    for name, card in predictions.items():
        parts = []
        for (_, measured), (index, *ticks) in zip(links, card['forecasts'], strict=True):
            require(index == measured.source_row and len(ticks) == 4, 'matched score row')
            parts.append(abs(Q(sum(ticks), 4 * scale) - measured.backside))
        errors[name] = parts

    def report(indices):
        result = {}
        for name, series in errors.items():
            values = [series[index] for index in indices]
            result[name] = {'MAE_K': str(sum(values) / len(values)), 'maximum_K': str(max(values))}
        begin, end = (errors[f'{side}_memory'] for side in ('left', 'right'))
        return {'links': len(indices), 'scores': result, 'matched_memory': {
            'ending_better': sum(end[i] < begin[i] for i in indices),
            'beginning_better': sum(begin[i] < end[i] for i in indices),
            'equal': sum(begin[i] == end[i] for i in indices)}}

    pooled = report(range(len(links)))
    scores = pooled['scores']
    gains = {metric: Q(scores['left_memory'][metric]) - Q(scores['right_memory'][metric])
             for metric in ('MAE_K', 'maximum_K')}
    return {'pooled': pooled, 'primary_gain_K': {key: str(value) for key, value in gains.items()},
            'both_primary_errors_lower': all(value > 0 for value in gains.values()),
            'blocks': [{'days': limits, **report([i for i, day in enumerate(days) if limits[0] <= day <= limits[1]])}
                       for limits in blocks]}


def run(protocol, parent, pin, raw):
    _, training = source.linked(parent)
    require(training[0][0].label[:7] == training[-1][1].label[:7] == protocol['training_month'],
            'entire calibration precedes August')
    cards = fit_all(training, parent)
    rows = list(read_rows(raw, protocol))
    require(rows and all(a.label < b.label for a, b in zip(rows, rows[1:])), 'ascending August rows')
    ledger, links = record.matrix(rows, parent['seconds_per_link'])
    ledger = json.loads(json.dumps(ledger))
    scale = parent['forecast_ticks_per_K']
    predictions = predict_all(cards, origin_inputs(links), scale)
    return {'status': 'PASS', 'version': protocol['version'], 'freeze_sha256': pin,
            'counts': {'july_training_links': len(training), 'august': record.counts(rows, ledger, links)},
            'training_edges': [b.source_row for _, b in training], 'august_row_ledger': ledger,
            'august_edges': [b.source_row for _, b in links], 'predictions': predictions,
            'scores': summarize(links, predictions, scale, protocol['calendar_blocks'])}


def retain(path, value, capture):
    encoded = (json.dumps(value, sort_keys=True, separators=(',', ':')) + '\n').encode()
    if capture:
        with path.open('xb') as stream:
            stream.write(encoded)
    else:
        require(path.read_bytes() == encoded, f'exact replay {path.name}')


def main():
    from independent import audit

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('capture', 'replay'))
    parser.add_argument('--freeze-sha256', required=True)
    args = parser.parse_args()
    frozen, pin = HERE / 'freeze.json', args.freeze_sha256
    require(source.digest(frozen) == pin, 'externally pinned freeze')
    freeze, protocol, receipt = [source.load(HERE / name) for name in
                                 ('freeze.json', 'protocol.json', 'acquisition.json')]
    require(freeze['before_first_calculation'] and freeze['version'] == protocol['version'],
            'registered protocol')
    for name, digest in freeze['files_sha256'].items():
        require(source.digest(HERE / name) == digest, f'changed frozen file {name}')
    raw = HERE / receipt['path']
    require(source.digest(raw) == receipt['sha256'] and raw.stat().st_size == receipt['bytes'],
            'unchanged downloaded August bytes')
    require(source.digest(INTAKE / 'source.py') == protocol['intake_reader_sha256'], 'intake numeric grammar')
    parent = source.checked(protocol['parent_freeze_sha256'])
    capture, result = args.mode == 'capture', HERE / 'results'
    if capture:
        result.mkdir()
        retain(result / 'first-attempt.json', {'freeze_sha256': pin, 'exclusive': True}, capture)
    study = run(protocol, parent, pin, raw)
    retain(result / 'study.json', study, capture)
    retain(result / 'audit.json', audit(protocol, parent, raw, study), capture)
    print(json.dumps({'status': 'PASS', 'counts': study['counts'],
                      'scientific_sha256': {name: source.digest(result / f'{name}.json')
                                            for name in ('study', 'audit')}}, sort_keys=True))


if __name__ == '__main__':
    main()
