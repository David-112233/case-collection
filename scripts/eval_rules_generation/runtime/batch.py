"""Program-only batch entry; each job/retry creates a fresh isolated run."""
from __future__ import annotations
import argparse
from pathlib import Path
from .common import read,write,new_directory,now,error_record
from .evaluate import run

def evaluate_batch(jobs_path,out):
    out=new_directory(out);jobs=read(jobs_path)['jobs'];results=[]
    if not isinstance(jobs,list):raise ValueError('batch jobs must be a list')
    write(out/'batch_results.json',{'started_from':str(jobs_path),'updated_at':now(),'results':results})
    for index,job in enumerate(jobs):
        subject={};directory=out/f'{index+1:04d}';stage='job_validation'
        try:
            if not isinstance(job,dict) or not job.get('subject_manifest') or not job.get('release'):
                raise ValueError('batch jobs require explicit subject and release')
            stage='subject_manifest'
            subject=read(job['subject_manifest'])
            if not isinstance(subject,dict):raise ValueError('subject manifest must be an object')
            case_id,output_hash=subject['case_id'],subject['output_sha256']
            if not isinstance(case_id,str) or not case_id or not isinstance(output_hash,str):
                raise ValueError('subject identity fields missing')
            # Preserve readable names without interpreting manifest text as paths.
            label=''.join(c if c.isalnum() or c in '-_' else '_' for c in case_id)[:80]
            if len(output_hash)!=64 or any(c not in '0123456789abcdef' for c in output_hash):
                raise ValueError('subject output hash must be SHA-256')
            directory=out/f'{index+1:04d}-{label}-{output_hash[:12]}'
            stage='evaluate'
            result=run(Path(job['release']),directory,subject_manifest=Path(job['subject_manifest']))
            entry={'job':index+1,'case_id':case_id,'output_sha256':output_hash,
                   'out':str(directory),'publication_status':result['publication_status'],'formal_score':result['formal_score'],
                   'retry_of':job.get('retry_of')}
        except Exception as exc:
            # A failed job cannot become model FAIL or prevent independent jobs.
            # KeyboardInterrupt/SystemExit intentionally propagate.
            identity=subject if isinstance(subject,dict) else {}
            entry={'job':index+1,'case_id':identity.get('case_id'),'output_sha256':identity.get('output_sha256'),
                   'out':str(directory),'publication_status':'UNRESOLVED','formal_score':None,
                   'retry_of':job.get('retry_of') if isinstance(job,dict) else None,
                   'error':{'stage':stage,**error_record(exc)}}
            write(directory/'batch_job_error.json',entry)
        results.append(entry)
        write(out/'batch_results.json',{'started_from':str(jobs_path),'updated_at':now(),'results':results})
    return results

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--jobs',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();evaluate_batch(a.jobs,a.out)
