"""Offline plan/terminal receipts for three exclusive direct managed curl GETs."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import shlex
import tempfile
from urllib.parse import urlencode
import record


def command(site, spec, folder):
    prefix = Path(folder)/site['id']; url = spec['endpoint']+'?'+urlencode(sorted(dict(spec['common_query'], lat=site['latitude_exact'], lon=site['longitude_exact']).items()))
    return ['curl', '-LsS', '--max-redirs', '0', '--retry', '0', '--max-time', '45', '--max-filesize', '4194304', '--proto', '=https', '--proto-redir', '=https',
            '--header', 'Accept: application/json', '--dump-header', str(prefix)+'.headers', '--output', str(prefix)+'.body', '--stderr', str(prefix)+'.stderr', url]


def headers(raw):
    status = None; result = {}
    for line in raw.decode('iso-8859-1').splitlines():
        if line.startswith('HTTP/'):
            status = int(line.split()[1]); result = {}
        elif ':' in line:
            key, value = line.split(':', 1)
            if key.lower() in ('content-type', 'content-length', 'date', 'etag', 'last-modified'):
                result[key.lower()] = value.strip()
    return status, result


def prepare(pin):
    record.checked(pin)
    if (record.HERE/'results').exists() or (record.HERE/'raw').exists():
        raise ValueError('preserve first POAacquisition')
    folder = Path(tempfile.mkdtemp(prefix='en01-poa-mean-', dir='/private/tmp')); spec = record.load(record.HERE/'requests.json')
    plan = {'version': record.VERSION, 'freeze_sha256': pin, 'temporary_folder': str(folder),
            'rows': [{'site_id': s['id'], 'command': command(s, spec, folder)} for s in spec['sites']]}
    record.write(record.HERE/'results/transfer-plan.json', plan)
    for row in plan['rows']:
        print({'site_id': row['site_id'], 'command': shlex.join(row['command']).replace('=https', "'=https'")})


def capture(pin, site_id, returncode):
    record.checked(pin); plan = record.load(record.HERE/'results/transfer-plan.json'); spec = record.load(record.HERE/'requests.json')
    index = next(i for i, s in enumerate(spec['sites']) if s['id'] == site_id); folder = Path(plan['temporary_folder']); prefix = folder/site_id
    if (record.HERE/('results/transfer-'+site_id+'.json')).exists():
        raise ValueError('preserve first site transfer')
    if any(not (record.HERE/('results/transfer-'+s['id']+'.json')).exists() for s in spec['sites'][:index]):
        raise ValueError('serialized source transfer order')
    if plan['rows'][index]['command'] != command(spec['sites'][index], spec, folder):
        raise ValueError('registered command changed')
    hp, bp, ep = (Path(str(prefix)+suffix) for suffix in ('.headers', '.body', '.stderr'))
    code, selected = headers(hp.read_bytes() if hp.exists() else b''); raw = bp.read_bytes() if bp.exists() else b''
    complete = returncode == 0 and code == 200 and len(raw) <= 4194304 and selected.get('content-type', '').split(';')[0].strip() == 'application/json'
    reason = None
    if complete:
        try:
            record.loads(raw, decimal=True)
        except ValueError as exc:
            complete = False; reason = str(exc)
    path = record.HERE/'raw'/(site_id+('.json' if complete else '.failed-body')); path.parent.mkdir(exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw[:4194304])
    obj = {'site_id': site_id, 'url': plan['rows'][index]['command'][-1], 'method': 'GET', 'http_status': code, 'curl_returncode': returncode,
           'status': 'ACQUIRED' if complete else 'RETAINED_ACQUISITION_FAILURE', 'complete_body': complete, 'headers': selected,
           'body': {'path': str(path.relative_to(record.HERE)), 'sha256': record.sha(path), 'bytes': path.stat().st_size},
           'recorded_at': datetime.now(timezone.utc).isoformat()}
    if not complete:
        obj['reason'] = reason or 'curl '+str(returncode)+',HTTP '+str(code); obj['stderr'] = ep.read_text()[:4096] if ep.exists() else ''
    record.write(record.HERE/('results/transfer-'+site_id+'.json'), obj)
    for p in (hp, bp, ep):
        if p.exists():
            p.unlink()
    print({'site': site_id, 'status': obj['status'], 'bytes': path.stat().st_size})


def finish(pin):
    record.checked(pin); plan = record.load(record.HERE/'results/transfer-plan.json')
    rows = [record.load(record.HERE/('results/transfer-'+r['site_id']+'.json')) for r in plan['rows']]
    Path(plan['temporary_folder']).rmdir()
    value = {'version': record.VERSION, 'freeze_sha256': pin, 'status': 'PASS' if all(r['status'] == 'ACQUIRED' for r in rows) else 'INCOMPLETE',
             'rows': rows, 'GET_attempts': 3, 'automatic_retries': 0, 'raw_bytes': sum(r['body']['bytes'] for r in rows), 'temporary_directory_removed': True,
             'new_primary_measurements': 0, 'empirical_PV_validation': False}
    record.write(record.HERE/'results/acquisition.json', value); print({'status': value['status'], 'acquisition_sha256': record.sha(record.HERE/'results/acquisition.json')})


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('mode', choices=('prepare', 'record', 'finish')); p.add_argument('--freeze-sha256', required=True)
    p.add_argument('--site'); p.add_argument('--returncode', type=int); a = p.parse_args()
    if a.mode == 'prepare':
        prepare(a.freeze_sha256)
    elif a.mode == 'record':
        capture(a.freeze_sha256, a.site, a.returncode)
    else:
        finish(a.freeze_sha256)
