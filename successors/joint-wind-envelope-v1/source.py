"""Exact numeric-token interpretation and UTC/resource lineage checks."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from fractions import Fraction as F
import record


def number(x):
    if type(x) not in (int, Decimal) or isinstance(x, Decimal) and not x.is_finite():
        raise ValueError('finite source number required')
    return F(x)


def windows(site, path, horizontal):
    doc, prior = record.decode(path.read_bytes(), True), record.decode(horizontal.read_bytes(), True)
    inp = doc['inputs']
    loc, meteo, fixed = inp['location'], inp['meteo_data'], inp['mounting_system']['fixed']
    if number(loc['latitude']) != F(site['latitude_exact']) or number(loc['longitude']) != F(site['longitude_exact']):
        raise ValueError('source location differs')
    if meteo['radiation_db'] != 'PVGIS-ERA5' or meteo['use_horizon'] is not False or not number(meteo['year_min']) <= 2021 <= 2023 <= number(meteo['year_max']):
        raise ValueError('source database/horizon/year scope differs')
    if number(fixed['slope']['value']) != 30 or number(fixed['azimuth']['value']) != 0 or fixed['slope']['optimal'] is not False or fixed['azimuth']['optimal'] is not False:
        raise ValueError('direct POA geometry differs')
    meta = doc['meta']['outputs']['hourly']
    if meta['timestamp'] != 'hourly averages':
        raise ValueError('source means required')
    if 'time' in meta['variables'] and meta['variables']['time'].get('units') != 'UTC':
        raise ValueError('contrary source time unit')
    for name, unit in {'Gb(i)': 'W/m2', 'Gd(i)': 'W/m2', 'Gr(i)': 'W/m2', 'T2m': 'degree Celsius', 'WS10m': 'm/s'}.items():
        if meta['variables'][name]['units'] != unit:
            raise ValueError('source unit differs')
    rows, old = doc['outputs']['hourly'], prior['outputs']['hourly']
    if len(rows) != len(old) or len(rows) != 26280:
        raise ValueError('complete source chronology required')
    start = datetime(2021, 1, 1, tzinfo=timezone.utc)
    for row, previous in zip(rows, old, strict=True):
        stamp = (start + timedelta(minutes=30)).strftime('%Y%m%d:%H%M')
        if row['time'] != previous['time'] or row['time'] != stamp or 'P' in row:
            raise ValueError('source clock/field scope differs')
        for name in ['T2m', 'WS10m', 'H_sun', 'Int']:
            if number(row[name]) != number(previous[name]):
                raise ValueError('source weather lineage differs')
        components = [number(row[name]) for name in ['Gb(i)', 'Gd(i)', 'Gr(i)']]
        wind, air, flag = number(row['WS10m']), number(row['T2m']), number(row['Int'])
        if min(components) < 0 or wind < 0 or flag not in (0, 1):
            raise ValueError('source input domain differs')
        yield {'site_id': site['id'], 'source_midpoint_UTC': stamp, 'year': start.year, 'month': start.month,
            'incident_POA_mean': sum(components), 'wind10m_mean': wind, 'ambient_mean_C': air, 'source_Int_flag': int(flag)}
        start += timedelta(hours=1)
