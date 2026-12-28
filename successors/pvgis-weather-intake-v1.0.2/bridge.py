"""Explicit publisher-schema view;raw weather values are never overwritten."""
from copy import deepcopy
from decimal import Decimal
import common
import intake


def projected(doc):
    if doc['inputs']['meteo_data']['radiation_db'] != 'PVGIS-ERA5' or doc['meta']['outputs']['hourly']['timestamp'] != 'hourly averages':
        raise ValueError('projection only supports pinned ERA5 hourly means')
    view = dict(doc, meta=deepcopy(doc['meta']), outputs={'hourly': []})
    variables = view['meta']['outputs']['hourly']['variables']
    supplied_time = 'time' in variables
    if supplied_time and variables['time'].get('units') != 'UTC':
        raise ValueError('contrary source timezone')
    variables['time'] = {'units': 'UTC'}
    for row in doc['outputs']['hourly']:
        flag = row['Int']
        if type(flag) not in (int, Decimal) or flag not in (0, 1):
            raise ValueError('Int must be an exact finite numeric0or1')
        view['outputs']['hourly'].append(dict(row, Int=int(flag)))
    return view, supplied_time


def summarize(raw, site, first, last):
    doc = common.records.loads(raw, decimal=True); view, supplied = projected(doc)
    result = intake.summarize(view, site, first, last)
    result['metadata']['time_units_basis'] = 'response_metadata_UTC' if supplied else 'official_JRC_hourly_documentation_not_response_field'
    result['metadata']['Int_numeric_serialization'] = 'exact_numeric_0_or_1;integral_decimal_permitted'
    result['raw_source_sha256'] = __import__('hashlib').sha256(raw).hexdigest()
    result['source_projection_version'] = common.VERSION
    return result
