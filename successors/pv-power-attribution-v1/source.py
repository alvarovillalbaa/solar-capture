"""Read the pinned electrical characterization and admitted thermal trajectories."""

import csv
from datetime import datetime
from fractions import Fraction as Q
from hashlib import file_digest
import json
from pathlib import Path
import re
from typing import NamedTuple
from xml.etree import ElementTree as ET
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
AUGUST = HERE.parent/'pv-august-holdout-v1'
INTAKE = HERE.parent/'measured-module-intake-v1'
TRANSFER = HERE.parent/'pv-memory-transfer-v1'
BOOK = INTAKE/'raw/IEC61853_1-2.xlsx'
TABLE = AUGUST/'raw/2018_08.csv'


class Sample(NamedTuple):
    date: datetime
    irradiance: Q | None
    temperature: Q | None
    power: Q | None


def need(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    with path.open('rb') as stream:
        return file_digest(stream,'sha256').hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def encoded(value):
    return (json.dumps(value,sort_keys=True,separators=(',',':'),default=str,allow_nan=False)+'\n').encode()


def thermal_parent(p):
    for name, sha in p['source_files_sha256'].items():
        need(digest(OWNER/name)==sha,f'bound source {name}')
    freeze = load(AUGUST/'freeze.json')
    protocol = load(AUGUST/'protocol.json')
    report, audit = (load(AUGUST/'results'/f'{role}.json') for role in ('study','audit'))
    receipt = load(OWNER/'docs/results/2026/11-25/pv-august-holdout-verification.json')
    need(report['status']==audit['status']==receipt['status']=='PASS' and
         report['counts']==audit['counts']==receipt['counts'] and
         report['freeze_sha256']==audit['freeze_sha256']==receipt['freeze_sha256']==digest(AUGUST/'freeze.json') and
         freeze['version']==protocol['version']==report['version'], 'same accepted August study')
    for name, sha in freeze['files_sha256'].items():
        need(digest(AUGUST/name)==sha,f'unchanged frozen August file {name}')
    for role, sha in receipt['scientific_sha256'].items():
        need(digest(AUGUST/'results'/f'{role}.json')==sha,'exact accepted August artifacts')
    transfer = load(TRANSFER/'protocol.json')
    scale = transfer['forecast_ticks_per_K']
    need(transfer['seconds_per_link']==300 and scale>0 and type(scale) is int and
         p['calendar_blocks']==protocol['calendar_blocks'] and
         all(name in report['predictions'] for name in p['thermal_cases']), 'same registered prediction roles')
    return protocol, report, scale


def card(p):
    with ZipFile(BOOK) as archive:
        sheet = ET.fromstring(archive.read(p['workbook_sheet']))
        strings = [''.join(node.itertext()) for node in ET.fromstring(archive.read('xl/sharedStrings.xml'))]
    cells = {node.attrib['r']:node for node in sheet.findall('.//{*}c')}
    k8 = cells['K8']
    need(k8.get('t')=='s' and strings[int(k8.find('{*}v').text)]=='δ [%/°C]',
         'relative Pmax temperature coefficient in percent per degree')

    def numeric(key):
        cell = cells[key]
        need('t' not in cell.attrib and cell.find('{*}f') is None,
             f'published numeric cell {key}')
        return Q(cell.find('{*}v').text)

    reference = numeric('C8')
    slope = numeric('K9')/100
    knots = sorted((numeric(f'A{j}'),numeric(f'C{j}')) for j in p['workbook_irradiance_rows'])
    need(reference==p['reference_temperature_degC'] and slope<0 and
         all(0<a<b and 0<x<y for (a,x),(b,y) in zip(knots,knots[1:])), 'reference and ordered power curve')
    return reference, slope, knots


def number(token):
    text = token.strip()
    if text in ('','NA','NaN','nan'):
        return None
    need(re.fullmatch(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?',text),'registered decimal lexeme')
    return Q(text)


def raw(p,declared):
    rows = []
    with TABLE.open(newline='',encoding='ascii') as stream:
        table = csv.DictReader(stream,delimiter=';')
        table.fieldnames = [head.strip() for head in table.fieldnames]
        need(table.fieldnames==declared['raw_header'],'same August CSV layout')
        for row in table:
            when = datetime.strptime(row['Date']+' '+row['Time'],'%d.%m.%Y %H:%M:%S')
            need(when.strftime('%Y-%m')==declared['evaluation_month'] and
                 (not rows or rows[-1].date<when),'strict recorded source order')
            rows.append(Sample(when,*(number(row[k]) for k in ('Gpoa','Tbom',p['raw_power_field']))))
    return rows
