"""Versioned exact coefficient-spelling admission; original solver unchanged."""
import argparse
import copy
from fractions import Fraction as Q
import importlib.util
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
STAGE = HERE.parent
sys.path.insert(0, str(STAGE))
import record

PRIMARY_FREEZE = '19966d4a23e7cc06a103206d32945632a53e0762e798966bb9b05fb45bbeeaa3'
STUDY = '53d4ea0198fe6af0ad0eab6cfbcca756ff2af93752a8bdd0c0991429620c9446'
VERSION = 'en01/constant-faiman-reader/1.0.1'


def canonical_protocol(protocol):
    """Normalize only frozen seed-card numeric metadata to exact rational strings."""
    result = copy.deepcopy(protocol)
    for card in result['seed_cards']:
        assert len(card) == 2 and all(isinstance(v, str) for v in card)
    result['seed_cards'] = [[str(Q(v)) for v in card] for card in result['seed_cards']]
    return result


def checked(pin):
    assert record.sha(HERE/'freeze.json') == pin
    for name, digest in record.load(HERE/'freeze.json')['files_sha256'].items():
        path = HERE/name
        assert not Path(name).is_absolute() and '..' not in Path(name).parts and not path.is_symlink() and path.resolve().is_relative_to(HERE)
        assert record.sha(path) == digest
    for name, digest in record.load(HERE/'source-binding.json')['original_stage_files_sha256'].items():
        path = STAGE/name
        assert not Path(name).is_absolute() and '..' not in Path(name).parts and not path.is_symlink() and path.resolve().is_relative_to(STAGE)
        assert record.sha(path) == digest
    assert record.sha(STAGE/'results/study.json') == STUDY
    return record.checked(PRIMARY_FREEZE)


def original_auditor():
    name = '_constant_faiman_original_auditor'
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, STAGE/'audit.py')
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


def verify(obj, raw, pin):
    original = checked(pin)
    normalized = canonical_protocol(original)
    for before, after in zip(original['seed_cards'], normalized['seed_cards']):
        assert list(map(Q, before)) == list(map(Q, after))
    proof = original_auditor().verify(obj, raw, normalized, PRIMARY_FREEZE)
    return {'status': 'PASS', 'version': VERSION, 'reader_freeze_sha256': pin,
            'primary_freeze_sha256': PRIMARY_FREEZE, 'study_sha256': STUDY,
            'normalization': 'only_frozen_seed_card_decimal_strings_to_equal_canonical_Fraction_strings',
            'original_protocol_mutated': False, 'original_solver_or_matrix_changed': False,
            'first_literal_spelling_audit_refusal_retained': True,
            'underlying_complete_audit': proof, 'physical_validation': False}


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['capture', 'replay'])
    cli.add_argument('--freeze-sha256', required=True)
    cli.add_argument('--study-sha256', required=True)
    cli.add_argument('--audit-sha256')
    args = cli.parse_args()
    assert args.study_sha256 == STUDY
    result = verify(record.load(STAGE/'results/study.json'), (STAGE/'results/rows.csv').read_bytes(), args.freeze_sha256)
    target = HERE/'results/audit.json'
    if args.mode == 'capture':
        record.write(target, result)
    else:
        assert args.audit_sha256 and record.sha(target) == args.audit_sha256
        assert target.read_bytes() == record.encoded(result)
    print(record.encoded(result).decode(), end='')


if __name__ == '__main__':
    main()
