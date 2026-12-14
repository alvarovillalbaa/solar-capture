"""Exact-decimal UTC resource intake;no irradiance geometry or PV simulation."""
from collections import Counter
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from fractions import Fraction as Q
import hashlib
import records

FIELDS = ('Gb(i)', 'Gd(i)', 'Gr(i)', 'T2m', 'WS10m', 'H_sun')
UNITS = {'Gb(i)': {'W/m2', 'W/m^2', 'W/m²', 'W m-2'}, 'Gd(i)': {'W/m2', 'W/m^2', 'W/m²', 'W m-2'},
         'Gr(i)': {'W/m2', 'W/m^2', 'W/m²', 'W m-2'}, 'T2m': {'degree Celsius', 'deg. C', 'C', '°C'},
         'WS10m': {'m/s', 'm s-1'}, 'H_sun': {'degree', 'degrees', 'deg.', '°'}}


def need(value, reason):
    if not value:
        raise ValueError(reason)


def number(value):
    need(type(value) in (int, Decimal), 'source value is not numeric')
    need(not isinstance(value, Decimal) or value.is_finite(), 'nonfinite source number')
    return Q(value)


def metadata(doc, site, first, last):
    inputs = doc['inputs']; location = inputs['location']; meteo = inputs['meteo_data']; mount = inputs['mounting_system']['fixed']
    need(number(location['latitude']) == Q(site['latitude_exact']) and number(location['longitude']) == Q(site['longitude_exact']), 'response location mismatch')
    need(meteo['radiation_db'] == 'PVGIS-ERA5' and meteo['use_horizon'] is False, 'source database/horizon mismatch')
    need(number(meteo['year_min']) <= first <= last <= number(meteo['year_max']), 'source metadata year coverage')
    for name in ('slope', 'azimuth'):
        need(number(mount[name]['value']) == 0 and mount[name]['optimal'] is False, 'fixed horizontal geometry mismatch')
    variables = doc['meta']['outputs']['hourly']['variables']; units = {}
    for key in FIELDS:
        units[key] = variables[key]['units']; need(units[key] in UNITS[key], 'source unit mismatch: '+key)
    need(variables['time']['units'] == 'UTC', 'source timezone metadata')
    return {'latitude_exact': str(number(location['latitude'])), 'longitude_exact': str(number(location['longitude'])),
            'elevation_m_exact': str(number(location['elevation'])), 'radiation_db': meteo['radiation_db'],
            'meteo_db': meteo['meteo_db'], 'metadata_year_min': int(number(meteo['year_min'])), 'metadata_year_max': int(number(meteo['year_max'])),
            'use_horizon': False, 'fixed_slope_exact': '0', 'fixed_azimuth_exact': '0', 'variable_units': units, 'time_units': 'UTC'}


def windows(doc, site, first, last):
    rows = doc['outputs']['hourly']; begin = datetime(first, 1, 1, tzinfo=timezone.utc); end = datetime(last+1, 1, 1, tzinfo=timezone.utc)
    expected = int((end-begin).total_seconds())//3600
    need(isinstance(rows, list) and len(rows) == expected, 'complete expected calendar hours')
    fields = set(rows[0]); need(set(FIELDS)|{'time', 'Int'} <= fields and 'P' not in fields, 'raw component/weather fields or unexpected PV output')
    for i, row in enumerate(rows):
        need(set(row) == fields, 'raw hourly field-set changed')
        centre = datetime.strptime(row['time'], '%Y%m%d:%H%M').replace(tzinfo=timezone.utc)
        start = centre-timedelta(minutes=30); stop = start+timedelta(hours=1)
        need(centre.minute == 30 and start == begin+timedelta(hours=i), 'UTC timestamp,gap,duplicate or order mismatch')
        values = [number(row[key]) for key in FIELDS]
        need(min(values[:3]) >= 0 and values[4] >= 0, 'negative radiation or wind')
        need(values[2] == 0, 'nonzero reflected component on horizontal plane')
        need(-90 <= values[5] <= 90, 'sun height units/domain')
        need(type(row['Int']) is int and row['Int'] in (0, 1), 'reconstruction flag domain')
        normalized = [start.isoformat(), stop.isoformat(), row['time'], *map(str, values), row['Int']]
        yield start, stop, values, row['Int'], normalized


class Aggregate:
    def __init__(self):
        self.count = self.flags = self.sun_warning = 0; self.components = [Q(0)]*3
        self.temperature = self.wind = Q(0); self.Tmin = self.Tmax = self.Wmax = None
        self.first = self.last = None; self.digest = hashlib.sha256()

    def push(self, start, stop, values, flag, normalized):
        self.count += 1; self.flags += flag; self.sun_warning += values[0] > 0 and values[5] <= 0
        self.components = [a+b for a, b in zip(self.components, values[:3])]
        t, w = values[3:5]; self.temperature += t; self.wind += w
        self.Tmin = t if self.Tmin is None else min(self.Tmin, t)
        self.Tmax = t if self.Tmax is None else max(self.Tmax, t); self.Wmax = w if self.Wmax is None else max(self.Wmax, w)
        self.first = start.isoformat() if self.first is None else self.first; self.last = stop.isoformat()
        self.digest.update(records.encoded(normalized))

    def result(self):
        return {'hours': self.count, 'interval_seconds': 3600, 'start_utc': self.first, 'end_utc': self.last,
                'beam_horizontal_Wh_m2_exact': str(self.components[0]), 'diffuse_horizontal_Wh_m2_exact': str(self.components[1]),
                'reflected_horizontal_Wh_m2_exact': str(self.components[2]), 'global_horizontal_Wh_m2_exact': str(sum(self.components)),
                'temperature_mean_C_exact': str(self.temperature/self.count), 'temperature_min_C_exact': str(self.Tmin),
                'temperature_max_C_exact': str(self.Tmax), 'wind10m_mean_m_s_exact': str(self.wind/self.count), 'wind10m_max_m_s_exact': str(self.Wmax),
                'reconstructed_radiation_hours': self.flags, 'positive_beam_nonpositive_reported_sun_height_hours': self.sun_warning,
                'normalized_window_sha256': self.digest.hexdigest()}


def summarize(doc, site, first, last):
    echo = metadata(doc, site, first, last); years = {}; months = {}; all_rows = Aggregate()
    for record in windows(doc, site, first, last):
        start = record[0]; years.setdefault(start.year, Aggregate()).push(*record)
        months.setdefault((start.year, start.month), Aggregate()).push(*record); all_rows.push(*record)
    return {'site_id': site['id'], 'status': 'ACCEPTED_RESOURCE', 'metadata': echo, 'raw_row_fields': sorted(doc['outputs']['hourly'][0]),
            'all_hours': all_rows.result(), 'years': [{'year': y, **a.result()} for y, a in sorted(years.items())],
            'months': [{'year': y, 'month': m, **a.result()} for (y, m), a in sorted(months.items())],
            'legacy_simulation_admission': 'REFUSED_missing_solar_azimuth_and_interval_geometry_contract',
            'new_primary_measurements': 0, 'empirical_PV_validation': False, 'PV_model_executed_on_new_resource': False}


def legacy_scenario(_):
    raise ValueError('missing solar azimuth and interval geometry contract;mean beam is not DNI')
