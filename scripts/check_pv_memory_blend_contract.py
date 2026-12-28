"""Verify the additive blend payload against its frozen inputs and FND-01."""
import argparse

from check_pv_memory import OWNER, OUT, STAGE, UNITS, record, validate, verify_payloads


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    freeze = OUT/'pv-memory-blend-freeze.json'
    payload = OUT/'pv-memory-blend.json'
    spec, result = record.load(freeze), record.load(payload)
    revision = 'sha256:'+record.sha(freeze)
    parent = record.load(OUT/'pv-memory-study.artifact.json')
    assert parent['payload_sha256'] == record.sha(STAGE/'results/study.json')
    assert result['freeze_sha256'] == record.sha(freeze) and result['status'] == 'PASS'
    assert not validate(parent, 'artifact', root=OWNER) and not verify_payloads(parent, root=OWNER)
    sources = [revision.replace('sha256:', 'urn:sha256:', 1), 'urn:sha256:'+parent['payload_sha256']]
    obj = {'schema_version': '0.1.0', 'artifact_id': 'EN-01:pv-memory-blend:1.0.0',
           'project_id': 'EN-01', 'artifact_type': 'PVCoherentMemoryBlendTrial',
           'producer_version': revision, 'payload_schema': 'en01/pv-memory-blend/1.0.0',
           'payload_path': str(payload.relative_to(OWNER)), 'payload_sha256': record.sha(payload),
           'units': UNITS, 'evidence_class': 'derived',
           'provenance': {'created_at': spec['frozen_at'], 'producer_revision': revision,
                          'source_refs': sources, 'parent_artifact_ids': [parent['artifact_id']]},
           'limitations': ['Exploratory replay of exposed five-minute July links under two endpoint assumptions.',
                           'Nine predeclared blends at the original conditional-optimum coefficient for each side.',
                           'Physical validation, held-out prediction and the global coherent optimum remain open.']}
    assert not validate(obj, 'artifact', root=OWNER) and not verify_payloads(obj, root=OWNER)
    corrupted = {**obj, 'payload_sha256': '0'*64}
    assert verify_payloads(corrupted, root=OWNER)
    target = OUT/'pv-memory-blend.artifact.json'
    if args.check:
        assert target.read_bytes() == record.encoded(obj)
    else:
        record.write(target, obj)
    print('PASS: one additive FND-01 envelope and a payload mutation refusal')


if __name__ == '__main__':
    main()
