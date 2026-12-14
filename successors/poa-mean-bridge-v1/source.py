"""Direct POAmean boundary and exact weather join;no new solar geometry."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from fractions import Fraction as Q
import record

FIELDS = ('Gb(i)', 'Gd(i)', 'Gr(i)', 'T2m', 'WS10m', 'H_sun', 'Int')


def number(value):
    if type(value) not in (int, Decimal) or isinstance(value, Decimal) and not value.is_finite():
        raise ValueError('finite numeric source token required')
    return Q(value)


def metadata(doc, site):
    i = doc['inputs']; l = i['location']; m = i['meteo_data']; f = i['mounting_system']['fixed']; h = doc['meta']['outputs']['hourly']
    if number(l['latitude']) != Q(site['latitude_exact']) or number(l['longitude']) != Q(site['longitude_exact']):
        raise ValueError('POAlocation echo')
    if m['radiation_db'] != 'PVGIS-ERA5' or m['use_horizon'] is not False or not number(m['year_min']) <= 2021 <= 2023 <= number(m['year_max']):
        raise ValueError('POAdatabase/horizon/years')
    if number(f['slope']['value']) != 30 or number(f['azimuth']['value']) != 0 or f['slope']['optimal'] is not False or f['azimuth']['optimal'] is not False:
        raise ValueError('POAgeometry must be30degrees south')
    if h['timestamp'] != 'hourly averages':
        raise ValueError('ERA5hourly means required')
    v = h['variables']
    if 'time' in v and v['time'].get('units') != 'UTC':
        raise ValueError('contrary source timezone')
    units = {'Gb(i)': 'W/m2', 'Gd(i)': 'W/m2', 'Gr(i)': 'W/m2', 'T2m': 'degree Celsius', 'WS10m': 'm/s', 'H_sun': 'degree'}
    if any(v[k]['units'] != unit for k, unit in units.items()):
        raise ValueError('POAvariable units')
    return {'radiation_db': m['radiation_db'], 'meteo_db': m['meteo_db'], 'tilt_deg': 30, 'PVGISaspect_deg': 0,
            'legacy_surface_azimuth_deg': 180, 'time_basis': 'documented_ERA5_UTC_hourly_mean_centres', 'units': units}


def windows(raw, parent_raw, site):
    doc = record.loads(raw, decimal=True); parent = record.loads(parent_raw, decimal=True); echo = metadata(doc, site)
    rows, old = doc['outputs']['hourly'], parent['outputs']['hourly']
    if len(rows) != len(old) or len(rows) != 26280:
        raise ValueError('complete paired source hours')
    start = datetime(2021, 1, 1, tzinfo=timezone.utc)
    for row, previous in zip(rows, old, strict=True):
        stamp = (start+timedelta(minutes=30)).strftime('%Y%m%d:%H%M')
        if row['time'] != previous['time'] or row['time'] != stamp or 'P' in row or not set(FIELDS) <= set(row):
            raise ValueError('POAUTCgrid/fields')
        values = [number(row[k]) for k in FIELDS]
        if any(number(row[k]) != number(previous[k]) for k in ('T2m', 'WS10m', 'H_sun', 'Int')):
            raise ValueError('horizontal/POAweather lineage mismatch')
        if min(values[:3]) < 0 or values[4] < 0 or not -90 <= values[5] <= 90 or values[6] not in (0, 1):
            raise ValueError('POAcomponent/weather/flag domain')
        yield start, stamp, values, echo
        start += timedelta(hours=1)


def legacy_input(_):
    raise ValueError('legacy rawDNI/DHI/GHIentrypoint unchanged;no synthesized DNIor solar azimuth')
