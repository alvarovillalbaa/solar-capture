"""Retain the first fit and replay the exact scientific bytes."""
import argparse
import json

import record


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode', choices=['capture', 'replay'])
    cli.add_argument('phase', choices=['study', 'audit'])
    cli.add_argument('--freeze-sha256', required=True)
    cli.add_argument('--study-sha256')
    cli.add_argument('--audit-sha256')
    a = cli.parse_args()
    p = record.checked(a.freeze_sha256)
    directory = record.HERE/'results'
    path = directory/(a.phase+'.json')
    study_path = directory/'study.json'
    if a.phase == 'audit':
        assert record.sha(study_path) == a.study_sha256
    if a.mode == 'capture':
        record.write(directory/('first-'+a.phase+'-attempt.json'),
                     {'freeze_sha256': a.freeze_sha256, 'study_sha256': a.study_sha256, 'exclusive_attempt': True})
    if a.phase == 'study':
        import study
        value = study.run(a.freeze_sha256, p)
        expected = a.study_sha256
    else:
        import audit
        value = audit.run(a.freeze_sha256, a.study_sha256, record.load(study_path), p)
        expected = a.audit_sha256
    if a.mode == 'capture':
        record.write(path, value)
    else:
        assert record.sha(path) == expected and path.read_bytes() == record.encoded(value)
    print(json.dumps({'status': 'PASS', 'counts': value['counts'], 'sha256': record.sha(path)}, sort_keys=True))


if __name__ == '__main__':
    main()
