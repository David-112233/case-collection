"""Offline independent-label audit; never creates human labels or acceptance."""
from __future__ import annotations
import argparse
import collections
import json
from pathlib import Path
from .common import read, write, sha

LABELS=('PASS','FAIL','UNRESOLVED')

def compare(left,right):
    if len(left)!=len(right) or not left:raise ValueError('paired nonempty labels required')
    if any(x not in LABELS for x in left+right):raise ValueError('unknown label')
    matrix={a:{b:0 for b in LABELS} for a in LABELS}
    for a,b in zip(left,right):matrix[a][b]+=1
    n=len(left);observed=sum(a==b for a,b in zip(left,right))/n
    lm=collections.Counter(left);rm=collections.Counter(right)
    chance=sum(lm[k]*rm[k] for k in LABELS)/n**2
    decisive=[(a,b) for a,b in zip(left,right) if a!='UNRESOLVED' and b!='UNRESOLVED']
    return {'n':n,'agreement':observed,'cohen_kappa_nominal':(observed-chance)/(1-chance) if chance<1 else None,
        'kappa_note':'undefined if both marginals have only the same class',
        'confusion_matrix':matrix,'left_unresolved_rate':lm['UNRESOLVED']/n,'right_unresolved_rate':rm['UNRESOLVED']/n,
        'decisive_pairs':len(decisive),'decisive_agreement':sum(a==b for a,b in decisive)/len(decisive) if decisive else None}

def analyze(manifest, human_rows, api_rows):
    items={x['item_id']:x for x in manifest['items']}
    if len(items)!=len(manifest['items']):raise ValueError('duplicate validation item')
    raters={x['rater_id'] for x in human_rows}
    if len(raters)<2:raise ValueError('two independent human raters required; labels cannot be inferred')
    human={}
    for row in human_rows:
        key=(row['rater_id'],row['item_id'])
        if key in human or row['item_id'] not in items or row.get('label_source')!='human':raise ValueError('invalid human label identity/provenance')
        item=items[row['item_id']]
        if row.get('bundle_id')!=manifest['bundle_id'] or row.get('evidence_sha256')!=item['evidence_sha256']:
            raise ValueError('human label belongs to another evidence/version')
        if row['verdict'] not in LABELS:raise ValueError('missing human verdict')
        human[key]=row['verdict']
    api={}
    for row in api_rows:
        if row['item_id'] in api or row['item_id'] not in items:raise ValueError('API label identity mismatch')
        if row.get('bundle_id')!=manifest['bundle_id'] or row.get('judge_config_sha256')!=manifest['judge_config_sha256']:
            raise ValueError('API label protocol mismatch')
        if row.get('evidence_sha256')!=items[row['item_id']]['evidence_sha256']:raise ValueError('API evidence version mismatch')
        api[row['item_id']]=row['verdict']
    ordered=sorted(raters);summary=[]
    splits={x['split'] for x in items.values()}
    for split in sorted(splits):
        ids=sorted(k for k,v in items.items() if v['split']==split)
        if any((r,k) not in human for r in ordered for k in ids) or any(k not in api for k in ids):
            raise ValueError('incomplete labels; do not silently drop hard examples')
        human_pairs=[]
        for i,a in enumerate(ordered):
            for b in ordered[i+1:]:
                human_pairs.append({'raters':[a,b],**compare([human[(a,k)] for k in ids],[human[(b,k)] for k in ids])})
        api_pairs=[{'rater':r,**compare([human[(r,k)] for k in ids],[api[k] for k in ids])} for r in ordered]
        summary.append({'split':split,'human_human':human_pairs,'human_api':api_pairs,
                        'case_ids':sorted({items[k]['case_id'] for k in ids})})
    bycase=collections.defaultdict(set)
    for item in items.values():bycase[item['case_id']].add(item['split'])
    leakage=[case for case,groups in bycase.items() if len(groups)>1]
    return {'contract_version':'judge-agreement-summary/1.0','bundle_id':manifest['bundle_id'],
        'judge_config_sha256':manifest['judge_config_sha256'],'status':'MEASURED_NOT_ACCEPTED',
        'metrics':summary,'case_split_leakage':leakage,
        'generalization_status':'NOT_VALIDATED' if leakage or 'holdout' not in splits else 'AWAITING_PREDECLARED_ACCEPTANCE',
        'acceptance':'requires independently confirmed protocol/thresholds and human review; this function does not accept itself'}

def jsonl(path):
    return [json.loads(line) for line in Path(path).read_text(encoding='utf8').splitlines() if line.strip()]

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--manifest',type=Path,required=True);p.add_argument('--human-labels',type=Path,required=True)
    p.add_argument('--api-labels',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();result=analyze(read(a.manifest),jsonl(a.human_labels),jsonl(a.api_labels))
    if a.out.exists():raise ValueError('do not overwrite agreement result')
    result['sources']={str(x):sha(x) for x in (a.manifest,a.human_labels,a.api_labels)}
    write(a.out,result)
