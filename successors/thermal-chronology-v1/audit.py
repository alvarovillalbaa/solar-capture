"""Independent Decimal histories and comparison, bounded capture/replay."""
import argparse
from decimal import localcontext
import chron_records as record
import chron_audit as domain


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['capture', 'replay'])
    parser.add_argument('--freeze-sha256', required=True)
    parser.add_argument('--study-sha256', required=True)
    parser.add_argument('--audit-sha256')
    args = parser.parse_args()
    protocol = record.checked(args.freeze_sha256)
    target = record.HERE/'results/audit.json'
    try:
        assert record.sha(record.HERE/'results/study.json') == args.study_sha256
        if args.mode == 'replay':
            assert record.sha(target) == args.audit_sha256
        with localcontext() as context:
            context.prec = 45
            rebuilt = domain.reconstruct(protocol)
            compared = domain.verify(record.load(record.HERE/'results/study.json'), rebuilt, protocol, args.freeze_sha256)
        result = {'status': 'PASS', 'version': record.VERSION, 'freeze_sha256': args.freeze_sha256,
            'study_sha256': args.study_sha256, 'comparison': compared, 'reconstructed': rebuilt,
            'primary_physics_imported': False, 'shared_IO_manifests_written_equations_and_parameters': True,
            'formal_error_enclosure': False, 'physical_validation': False, 'operating_authority': 'none'}
        record.checked(args.freeze_sha256)
        if args.mode == 'capture':
            record.write(target, result)
        else:
            assert target.read_bytes() == record.encoded(result), 'exact independent replay'
        print({'status': 'PASS', 'sha256': record.sha(target), 'comparison': compared})
    except Exception as error:
        failure = record.HERE/('results/first-failure-audit-'+args.mode+'.json')
        if not failure.exists():
            record.write(failure, {'status': 'FAIL', 'type': type(error).__name__, 'reason': str(error)})
        raise


if __name__ == '__main__':
    main()
