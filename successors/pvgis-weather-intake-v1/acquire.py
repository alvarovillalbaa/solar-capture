"""The only network phase:three exclusive,bounded public-source GETs."""
import argparse
from datetime import datetime, timezone
import hashlib
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
import records


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError('redirect refused;no extra GET or origin substitution')


def url_for(site, spec):
    query = dict(spec['common_query'], lat=site['latitude_exact'], lon=site['longitude_exact'])
    return spec['endpoint']+'?'+urlencode(sorted(query.items()))


def save_body(site_id, raw, suffix):
    path = records.HERE/'raw'/(site_id+suffix); path.parent.mkdir(exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)
    return {'path': str(path.relative_to(records.HERE)), 'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)}


def run(freeze):
    records.checked(freeze); spec = records.load(records.HERE/'requests.json'); target = records.HERE/'results/acquisition.json'
    if target.exists() or (records.HERE/'raw').exists():
        raise ValueError('preserve first acquisition or partial raw directory')
    rows = []; began = time.monotonic(); cap = 4194304
    for site in spec['sites']:
        url = url_for(site, spec); row = {'site_id': site['id'], 'url': url, 'method': 'GET', 'network_GET_sent': False, 'requested_at': datetime.now(timezone.utc).isoformat()}
        try:
            if time.monotonic()-began > 180:
                raise ValueError('180s acquisition phase cap')
            request = Request(url, headers={'Accept': 'application/json', 'User-Agent': 'EN01-resource-intake/1.0.0'}, method='GET')
            row['network_GET_sent'] = True
            with build_opener(NoRedirect()).open(request, timeout=45) as response:
                row['http_status'] = response.status
                row['response_url'] = response.url
                row['headers'] = {name: response.headers[name] for name in ('Content-Type', 'Content-Length', 'Date', 'ETag', 'Last-Modified') if name in response.headers}
                if urlsplit(response.url).scheme != 'https' or urlsplit(response.url).hostname != 're.jrc.ec.europa.eu':
                    raise ValueError('unexpected response origin')
                raw = response.read(cap+1)
                if len(raw) > cap:
                    row['body'] = save_body(site['id'], raw[:cap], '.oversize-prefix')
                    raise ValueError('raw response exceeds4MiB;retained bounded prefix only')
                row['body'] = save_body(site['id'], raw, '.json')
                if response.status != 200 or response.headers.get_content_type() != 'application/json':
                    raise ValueError('not HTTP200JSON')
                records.loads(raw, decimal=True)
                row.update(status='ACQUIRED', complete_body=True)
        except HTTPError as exc:
            raw = exc.read(cap+1); row['http_status'] = exc.code
            row['body'] = save_body(site['id'], raw[:cap], '.http-error-body')
            row.update(status='RETAINED_ACQUISITION_FAILURE', complete_body=False, reason='HTTP '+str(exc.code))
        except (URLError, TimeoutError, OSError, ValueError) as exc:
            row.update(status='RETAINED_ACQUISITION_FAILURE', complete_body=False, reason=type(exc).__name__+': '+str(exc))
        rows.append(row)
        print({'site': site['id'], 'status': row['status'], 'bytes': row.get('body', {}).get('bytes', 0)}, flush=True)
    result = {'version': records.VERSION, 'freeze_sha256': freeze, 'status': 'PASS' if all(r['status'] == 'ACQUIRED' for r in rows) else 'INCOMPLETE',
              'rows': rows, 'scheduled_GET_slots': len(rows), 'GET_attempts': sum(r['network_GET_sent'] for r in rows),
              'automatic_retries': 0, 'raw_bytes': sum(r.get('body', {}).get('bytes', 0) for r in rows),
              'new_primary_measurements': 0, 'empirical_PV_validation': False, 'operating_authority': 'none'}
    records.checked(freeze); records.write(target, result)
    print({'status': result['status'], 'GET_attempts': len(rows), 'raw_bytes': result['raw_bytes'], 'acquisition_sha256': records.sha(target)})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--freeze-sha256', required=True); args = parser.parse_args()
    run(args.freeze_sha256)
