"""Exclusive capture and deterministic replay of the seven shape fits."""
import argparse
import json

import record


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=['capture','replay'])
    cli.add_argument('phase',choices=['study','audit'])
    cli.add_argument('--freeze-sha256',required=True)
    cli.add_argument('--study-sha256')
    cli.add_argument('--audit-sha256')
    args=cli.parse_args()
    protocol=record.checked(args.freeze_sha256)
    directory=record.HERE/'results'
    target=directory/(args.phase+'.json')
    csv_path=directory/'witnesses.csv'
    if args.phase=='audit':
        study=directory/'study.json'
        record.need(record.sha(study)==args.study_sha256,'external study identity')
    if args.mode=='capture':
        record.write(directory/('first-'+args.phase+'-attempt.json'),{'freeze_sha256':args.freeze_sha256,
            'study_sha256':args.study_sha256,'preserve_on_failure':True})
    if args.phase=='study':
        from study import run
        result,raw=run(args.freeze_sha256,protocol)
        record.need(len(raw)<=1048576,'1 MiB row table cap')
        if args.mode=='capture':
            with csv_path.open('xb') as stream:
                stream.write(raw)
        else:
            record.need(csv_path.read_bytes()==raw,'exact assignment replay')
        expected=args.study_sha256
    else:
        from audit import check
        result=check(record.load(study),csv_path.read_bytes(),args.freeze_sha256,args.study_sha256,protocol)
        expected=args.audit_sha256
    if args.mode=='capture':
        record.write(target,result)
    else:
        record.need(record.sha(target)==expected and target.read_bytes()==record.encoded(result),'exact report replay')
    print(json.dumps({'status':'PASS','sha256':record.sha(target),'phase':args.phase},sort_keys=True))


if __name__=='__main__':
    main()
