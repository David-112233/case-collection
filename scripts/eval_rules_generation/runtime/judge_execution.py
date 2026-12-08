"""Bounded parallel execution of independent frozen Evidence requests."""
from concurrent.futures import ThreadPoolExecutor
from .api_judge import BudgetedClient,judge,apply_judge

def execute(plan,packet,rows,packet_dir,out,config,max_evidence=None,client=None):
    protocol=config.get('judge_protocol',config.get('transport_protocol'))
    if protocol not in (None,'compact-batched-judge/1.0','light-judge/1.0','light-judge/1.1','light-judge/1.2','light-judge/1.2.1','light-judge/1.2.2'):
        raise ValueError('Unknown Judge protocol')
    if protocol in ('compact-batched-judge/1.0','light-judge/1.0','light-judge/1.1','light-judge/1.2','light-judge/1.2.1','light-judge/1.2.2'):
        from .compact_judge import execute as compact_execute
        return compact_execute(plan,packet,rows,packet_dir,out,{**config,'judge_protocol':protocol},max_evidence,client)
    workers=config.get('parallel_evidence_workers',1)
    if type(workers) is not int or not 1<=workers<=8:raise ValueError('Judge workers must be an integer from 1 to 8')
    if len({r['evidence_id'] for r in rows})!=len(rows):raise ValueError('Duplicate Evidence execution IDs')
    selected=[]
    for index,row in enumerate(rows):
        if not row.get('judge_required'):continue
        if max_evidence is not None and len(selected)>=max_evidence:break
        if len(selected)*config['max_attempts']>=config['max_calls_per_run']:break
        selected.append((index,row))
    client=BudgetedClient(config) if config['enabled'] else None
    def one(item):
        index,row=item
        result=judge(plan,packet,row['evidence_id'],packet_dir,out/row['evidence_id'],config,call=client)
        return index,apply_judge(row,result)
    result_rows=list(rows)
    # Browser collection has already finished. Only independent API requests
    # run in parallel; aggregation and causal binding remain deterministic.
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for index,row in pool.map(one,selected):result_rows[index]=row
    return result_rows,{'evidence_requests':len(selected),'api_calls':client.calls if client else 0,'parallel_evidence_workers':workers}
