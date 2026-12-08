"""Export blind Evidence review material, with empty human-label files."""
from __future__ import annotations
import argparse
import html
import json
import shutil
from pathlib import Path
from .common import read,write,sha,new_directory,fingerprint,contained
from ..preparation.evidence_packet import judge_handoff

def export(plan,packet,directory,out,bundle_id,judge_config_hash,evidence_ids):
    out=new_directory(out);items=[];blocks=[]
    for index,eid in enumerate(evidence_ids):
        envelope=judge_handoff(plan,packet,eid,directory)
        item_id='item-'+fingerprint({'subject':packet['subject']['output_sha256'],'evidence':eid})[:16]
        itemdir=new_directory(out/item_id)
        criterion=envelope['criterion']['source_condition']
        images=[]
        for asset in envelope['assets']:
            source=contained(directory,asset['path'])
            target=itemdir/(asset['asset_id']+'.png');shutil.copyfile(source,target)
            images.append({'asset_id':asset['asset_id'],'sample_id':asset['sample_id'],'path':target.relative_to(out).as_posix(),'sha256':sha(target)})
        data={'item_id':item_id,'criterion':criterion,'scope':envelope['criterion']['judge_scope'],
              'samples':envelope['samples'],'resolution':envelope['resolution'],'capture_gaps':envelope['capture_gaps'],
              'images':images,'human_verdict':None,'note':'No API verdict or expected label is included.'}
        write(itemdir/'evidence.json',data)
        items.append({'item_id':item_id,'case_id':packet['case_id'],'evidence_id':eid,'split':'development',
                      'evidence_sha256':sha(itemdir/'evidence.json'),'path':(itemdir/'evidence.json').relative_to(out).as_posix()})
        blocks.append('<article><h2>'+html.escape(item_id)+'</h2><p>'+html.escape(criterion)+'</p><p>'+html.escape(data['scope'])+'</p>'+''.join('<figure><figcaption>'+html.escape(x['sample_id']+' / '+x['asset_id'])+'</figcaption><img loading="lazy" src="'+x['path']+'"></figure>' for x in images)+'</article>')
    manifest={'contract_version':'blind-judge-review/1.0','bundle_id':bundle_id,'judge_config_sha256':judge_config_hash,'items':items,
              'status':'AWAITING_INDEPENDENT_HUMAN_LABELS','labels':'PASS / FAIL / UNRESOLVED with reasons; independent raters; do not infer expected labels'}
    write(out/'human_manifest.json',manifest)
    for name in ('human_labels_rater_1.jsonl','human_labels_rater_2.jsonl'):(out/name).write_text('',encoding='utf8')
    (out/'review.html').write_text('<!DOCTYPE html><meta charset="utf-8"><title>Evidence review</title><style>body{font:16px sans-serif;max-width:1400px;margin:auto}article{border-bottom:2px solid #999;padding:24px}img{max-width:100%}figure{margin:16px 0}</style><h1>独立 Evidence 人工审核</h1><p>只评价每项明确条件；证据不足标 UNRESOLVED。请独立填写标签，不参考其他评审或 API。</p>'+''.join(blocks),encoding='utf8')
    return manifest

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--plan',type=Path,required=True);p.add_argument('--packet-directory',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);p.add_argument('--bundle-id',required=True);p.add_argument('--judge-config-sha256',required=True);p.add_argument('--evidence',action='append',required=True)
    a=p.parse_args();export(read(a.plan),read(a.packet_directory/'evidence_package.json'),a.packet_directory,a.out,a.bundle_id,a.judge_config_sha256,a.evidence)
