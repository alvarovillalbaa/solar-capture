"""One exclusive direct-managed-curl recovery and hash-only source composition."""
import argparse
from datetime import datetime, timezone
import importlib.util
from pathlib import Path
import shlex
import tempfile
import common

spec = importlib.util.spec_from_file_location('_first_transport_helpers', common.HERE.parent/'pvgis-curl-transport-v1.0.1/transport.py')
helpers = importlib.util.module_from_spec(spec); spec.loader.exec_module(helpers)


def prepare(pin):
    common.checked(pin)
    if (common.HERE/'results').exists() or (common.HERE/'raw').exists():
        raise ValueError('preserve first recovery')
    requests = common.load(common.CORE/'requests.json'); folder = Path(tempfile.mkdtemp(prefix='en01-pvgis-v102-', dir='/private/tmp'))
    command = helpers.command(requests['sites'][0], requests, folder); command[0] = 'curl'
    common.write(common.HERE/'results/plan.json', {'version': common.VERSION, 'freeze_sha256': pin, 'temporary_folder': str(folder),
                 'command': command, 'registered_new_GETs': 1, 'prior_GET_attempts_preserved': 3})
    print(shlex.join(command).replace('=https', "'=https'"))


def record(pin, returncode):
    common.checked(pin); plan = common.load(common.HERE/'results/plan.json')
    if (common.HERE/'results/acquisition.json').exists():
        raise ValueError('preserve recovery receipt')
    folder = Path(plan['temporary_folder']); prefix = folder/'madrid'
    hdr, body, err = (Path(str(prefix)+suffix) for suffix in ('.headers', '.body', '.stderr'))
    code, selected = helpers.headers(hdr.read_bytes() if hdr.exists() else b''); raw = body.read_bytes() if body.exists() else b''
    complete = returncode == 0 and code == 200 and len(raw) <= 4194304 and selected.get('content-type', '').split(';')[0].strip() == 'application/json'
    if complete:
        common.records.loads(raw, decimal=True)
    raw_path = common.HERE/'raw'/('madrid.json' if complete else 'madrid.failed-body'); raw_path.parent.mkdir(exist_ok=True)
    with raw_path.open('xb') as stream:
        stream.write(raw[:4194304])
    old = common.load(common.CORE/'results/acquisition.json'); rows = []
    recovery = {'site_id': 'madrid', 'url': plan['command'][-1], 'method': 'GET', 'network_GET_sent': True,
                'http_status': code, 'curl_returncode': returncode, 'status': 'ACQUIRED' if complete else 'RETAINED_ACQUISITION_FAILURE',
                'complete_body': complete, 'headers': selected, 'body': {'path': str(raw_path.relative_to(common.OWNER)), 'sha256': common.sha(raw_path), 'bytes': raw_path.stat().st_size},
                'provenance': 'new_registered_recovery;original_failed_slot_retained', 'recorded_at': datetime.now(timezone.utc).isoformat()}
    if not complete:
        recovery['stderr'] = err.read_text()[:4096] if err.exists() else ''
    rows.append(recovery)
    for source in old['rows'][1:]:
        inherited = dict(source); inherited['body'] = dict(source['body'], path=str((common.CORE/source['body']['path']).relative_to(common.OWNER)))
        inherited['provenance'] = 'inherited_exact_first_acquisition;not_refetched'; rows.append(inherited)
    result = {'version': common.VERSION, 'freeze_sha256': pin, 'status': 'PASS' if all(r['status'] == 'ACQUIRED' for r in rows) else 'INCOMPLETE',
              'rows': rows, 'new_GET_attempts': 1, 'cumulative_task_GET_attempts': 4, 'automatic_retries': 0,
              'inherited_acquired_sources': 2, 'parent_acquisition_sha256': common.sha(common.CORE/'results/acquisition.json'),
              'raw_bytes_unique': sum(r['body']['bytes'] for r in rows), 'temporary_directory_removed': True,
              'new_primary_measurements': 0, 'empirical_PV_validation': False}
    for path in (hdr, body, err):
        if path.exists():
            path.unlink()
    folder.rmdir(); common.write(common.HERE/'results/acquisition.json', result)
    print({'status': result['status'], 'new_GET_attempts': 1, 'cumulative_task_GET_attempts': 4, 'bytes': len(raw), 'acquisition_sha256': common.sha(common.HERE/'results/acquisition.json')})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('mode', choices=('prepare', 'record')); parser.add_argument('--freeze-sha256', required=True)
    parser.add_argument('--returncode', type=int); args = parser.parse_args()
    if args.mode == 'prepare':
        prepare(args.freeze_sha256)
    else:
        record(args.freeze_sha256, args.returncode)
