"""Separate source,mean-primal and global polynomial-dual certificate audit."""
import argparse
import mean_records as record
import mean_audit as domain
def main():
    parser=argparse.ArgumentParser();parser.add_argument('mode',choices=['capture','replay']);parser.add_argument('--freeze-sha256',required=True);parser.add_argument('--study-sha256',required=True);parser.add_argument('--audit-sha256');a=parser.parse_args();p=record.checked(a.freeze_sha256);target=record.HERE/'results/audit.json'
    try:
        assert record.sha(record.HERE/'results/study.json')==a.study_sha256
        if a.mode=='replay':assert record.sha(target)==a.audit_sha256
        raw,proofs=record.read_roots(record.HERE/'results/roots.json.gz');assert record.encoded(proofs)==raw
        report=record.load(record.HERE/'results/study.json');counts=domain.verify(report,proofs,p,a.freeze_sha256)
        result={'status':'PASS','version':record.VERSION,'freeze_sha256':a.freeze_sha256,'study_sha256':a.study_sha256,'counts':counts,'summary':report['counts'],
            'new_primary_model_optimizer_or_source_imported':False,'frozen_source_manifest_written_theory_and_integer_aggregator_shared':True,'formal_proof_checker':False,'physical_validation':False,'operating_authority':'none'}
        record.checked(a.freeze_sha256)
        if a.mode=='capture':record.write(target,result)
        else:assert target.read_bytes()==record.encoded(result),'exact audit replay'
        print({'status':'PASS','sha256':record.sha(target),'counts':counts})
    except Exception as e:
        fail=record.HERE/('results/first-failure-audit-'+a.mode+'.json')
        if not fail.exists():record.write(fail,{'status':'FAIL','type':type(e).__name__,'reason':str(e)})
        raise
if __name__=='__main__':main()
