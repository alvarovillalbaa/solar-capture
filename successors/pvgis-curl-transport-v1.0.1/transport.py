"""Offline command plan/receipts for three direct managed curl transfers."""
import argparse
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import shlex
import sys
import tempfile

HERE = Path(__file__).resolve().parent; CORE = HERE.parent/'pvgis-weather-intake-v1'
sys.path.insert(0, str(CORE)); import records; import acquire
CORE_FREEZE = 'e5e7d6540e9fde6869bf650b04d2fd569bfbb30020bfb65b92194efd209a9e9a'
VERSION = 'en01/pvgis-curl-transport/1.0.1'


def checked(pin):
    if records.sha(HERE/'freeze.json') != pin:
        raise ValueError('external transport freeze pin')
    records.checked(CORE_FREEZE)
    for name, digest in records.load(HERE/'freeze.json')['files_sha256'].items():
        if records.sha(HERE/name) != digest:
            raise ValueError('transport source changed')


def command(site, spec, folder):
    url = acquire.url_for(site, spec); prefix = Path(folder)/site['id']
    return ['/usr/bin/curl', '-LsS', '--max-redirs', '0', '--retry', '0', '--max-time', '45', '--max-filesize', '4194304',
            '--proto', '=https', '--proto-redir', '=https', '--header', 'Accept: application/json',
            '--dump-header', str(prefix)+'.headers', '--output', str(prefix)+'.body', '--stderr', str(prefix)+'.stderr', url]


def headers(raw):
    code = None; values = {}
    for line in raw.decode('iso-8859-1').splitlines():
        if line.startswith('HTTP/'):
            code = int(line.split()[1]); values = {}
        elif ':' in line:
            k, v = line.split(':', 1)
            if k.lower() in ('content-type', 'content-length', 'date', 'etag', 'last-modified'):
                values[k.lower()] = v.strip()
    return code, values


def prepare(pin):
    checked(pin)
    if (HERE/'results').exists() or (CORE/'raw').exists() or (CORE/'results/acquisition.json').exists():
        raise ValueError('preserve transport/core first acquisition')
    folder = Path(tempfile.mkdtemp(prefix='en01-pvgis-v101-', dir='/private/tmp'))
    spec = records.load(CORE/'requests.json')
    plan = {'version': VERSION, 'transport_freeze_sha256': pin, 'core_freeze_sha256': CORE_FREEZE,
            'temporary_folder': str(folder), 'rows': [{'site_id': site['id'], 'command': command(site, spec, folder)} for site in spec['sites']]}
    records.write(HERE/'results/plan.json', plan)
    for row in plan['rows']:
        print({'site_id': row['site_id'], 'command': shlex.join(row['command'])})


def record(pin, site_id, returncode):
    checked(pin); plan = records.load(HERE/'results/plan.json'); spec = records.load(CORE/'requests.json')
    index = next(i for i, site in enumerate(spec['sites']) if site['id'] == site_id)
    for previous in spec['sites'][:index]:
        if not (HERE/('results/'+previous['id']+'.json')).exists():
            raise ValueError('serialized transfer recording order')
    target = HERE/('results/'+site_id+'.json')
    if target.exists():
        raise ValueError('preserve first transfer receipt')
    prefix = Path(plan['temporary_folder'])/site_id; body = Path(str(prefix)+'.body'); hdr = Path(str(prefix)+'.headers'); err = Path(str(prefix)+'.stderr')
    code, selected = headers(hdr.read_bytes() if hdr.exists() else b'')
    raw = body.read_bytes() if body.exists() else b''; complete = returncode == 0 and code == 200 and len(raw) <= 4194304 and selected.get('content-type', '').split(';')[0].strip() == 'application/json'
    reason = None
    if complete:
        try:
            records.loads(raw, decimal=True)
        except ValueError as exc:
            complete = False; reason = str(exc)
    site = spec['sites'][index]; source = acquire.url_for(site, spec)
    if plan['rows'][index]['command'] != command(site, spec, Path(plan['temporary_folder'])):
        raise ValueError('transport command changed')
    payload = acquire.save_body(site_id, raw[:4194304], '.json' if complete else '.curl-failure-body')
    row = {'site_id': site_id, 'url': source, 'method': 'GET', 'network_GET_sent': True, 'requested_at': datetime.now(timezone.utc).isoformat(),
           'http_status': code, 'response_url': source, 'headers': {'Content-Type': selected.get('content-type', ''), **{k.title(): v for k, v in selected.items() if k != 'content-type'}},
           'body': payload, 'status': 'ACQUIRED' if complete else 'RETAINED_ACQUISITION_FAILURE', 'complete_body': complete,
           'transport': VERSION, 'curl_returncode': returncode}
    if not complete:
        row['reason'] = reason or 'curl returncode '+str(returncode)+',HTTP '+str(code)
        row['stderr'] = err.read_text()[:4096] if err.exists() else ''
    records.write(target, row)
    for path in (body, hdr, err):
        if path.exists():
            path.unlink()
    print({'site': site_id, 'status': row['status'], 'bytes': len(raw), 'source_sha256': payload['sha256']})


def finish(pin):
    checked(pin); plan = records.load(HERE/'results/plan.json'); rows = [records.load(HERE/('results/'+r['site_id']+'.json')) for r in plan['rows']]
    Path(plan['temporary_folder']).rmdir()
    result = {'version': records.VERSION, 'freeze_sha256': CORE_FREEZE, 'status': 'PASS' if all(r['status'] == 'ACQUIRED' for r in rows) else 'INCOMPLETE',
              'rows': rows, 'scheduled_GET_slots': 3, 'GET_attempts': 3, 'automatic_retries': 0,
              'raw_bytes': sum(r['body']['bytes'] for r in rows), 'new_primary_measurements': 0, 'empirical_PV_validation': False,
              'operating_authority': 'none', 'transport': {'version': VERSION, 'freeze_sha256': pin,
                  'core_client_not_executed': True, 'temporary_directory_removed': True, 'direct_managed_curl_transfers': 3}}
    records.write(CORE/'results/acquisition.json', result)
    print({'status': result['status'], 'GET_attempts': 3, 'raw_bytes': result['raw_bytes'], 'acquisition_sha256': records.sha(CORE/'results/acquisition.json')})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('mode', choices=('prepare', 'record', 'finish')); parser.add_argument('--transport-sha256', required=True)
    parser.add_argument('--site'); parser.add_argument('--returncode', type=int); args = parser.parse_args()
    if args.mode == 'prepare':
        prepare(args.transport_sha256)
    elif args.mode == 'record':
        record(args.transport_sha256, args.site, args.returncode)
    else:
        finish(args.transport_sha256)
