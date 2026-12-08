"""Unclipped experimental Evidence sums, legacy baseline and reviewable reports.

The caller supplies effective post-dependency condition rows and the original
legacy aggregate. This module never changes the production scoring formula.
"""
from __future__ import annotations

import copy
import csv
import json
import math
from pathlib import Path

from ..common import fingerprint, write
from .severity import LEVELS

VERSION='experimental-score-report/1.1'
WEIGHTS={'visual':0.4,'dynamic':0.4,'static':0.2}


def _number(value):return type(value) in (int,float) and math.isfinite(value)


def unresolved_counts(records,evidence_ids):
    """Count named Evidence once; keep every original gap record separately."""
    known=set(evidence_ids);ids=set();unattributed=0
    for record in records:
        eid=record.get('evidence_id') if isinstance(record,dict) else None
        if eid in known:ids.add(eid)
        else:unattributed+=1
    return {'evidence_ids':sorted(ids),'evidence_count':len(ids),
            'gap_record_count':len(records),'unattributed_gap_record_count':unattributed}


def _leaf_unknowns(row):
    if 'unresolved_details' in row:
        gaps=copy.deepcopy(row['unresolved_details'])
        if row.get('verdict')=='UNRESOLVED' and not gaps:gaps.append({'reason':row.get('reason','Mandatory Evidence remains unresolved.')})
        return gaps
    gaps=copy.deepcopy(row.get('independent_unresolved',[]))
    def visit(value):
        if value.get('verdict')=='UNRESOLVED':gaps.append({'reason':value.get('reason'),'atom_id':value.get('atom_id'),
            'candidate_id':value.get('candidate_id'),'branch_id':value.get('branch_id')})
        gaps.extend(copy.deepcopy(value.get('independent_unresolved',[])))
        for field in ('members','branch_results'):
            for child in value.get(field,[]):visit(child)
    for atom in row.get('atoms',[]):visit(atom)
    if row.get('unresolved_atoms'):gaps.append({'unresolved_atoms':row['unresolved_atoms']})
    if row.get('verdict')=='UNRESOLVED' and not gaps:gaps.append({'reason':row.get('reason','Mandatory Evidence remains unresolved.')})
    return gaps


def _direct_facts(rows):
    facts={}
    def visit(value,eid):
        if value.get('verdict')=='FAIL' and not value.get('model_dependency_failure'):
            for fid in value.get('fact_ids',[]):facts[fid]=eid
        for field in ('members','branch_results'):
            for child in value.get(field,[]):visit(child,eid)
    for row in rows:
        if row['verdict']=='FAIL':
            for atom in row.get('atoms',[]):visit(atom,row['evidence_id'])
    return facts


def _gates(gates,rows,attribution=None):
    ids=[g.get('gate_id') for g in gates]
    if any(not isinstance(g,str) or not g for g in ids) or len(ids)!=len(set(ids)):raise ValueError('Gate identities must be explicit and unique.')
    claimed=(attribution or {}).get('fact_owners',{})
    failed_requirements={r['requirement_id'] for r in rows if r['verdict']=='FAIL'}
    direct=_direct_facts(rows);seen=set(direct);independent=[];details=[];gaps=[];fatal=False
    ordinary_failed={g['gate_id'] for g in gates if g.get('verdict')=='FAIL' and not g.get('fatal')}
    if not gates:gaps.append({'reason':'No Gate inventory supplied; absence is not Gate PASS.'})
    for gate in gates:
        gid=gate['gate_id'];verdict=gate.get('verdict');duplicates=[];remaining=[]
        if verdict not in {'PASS','FAIL'} or gate.get('unresolved'):
            gaps.append({'gate_id':gid,'reason':gate.get('unresolved') or gate.get('reason') or 'Gate remains unresolved.'})
        if verdict=='FAIL':
            facts=gate.get('facts',[])
            if not facts or any(not f.get('fact_id') or not f.get('evidence_refs') for f in facts):
                gaps.append({'gate_id':gid,'reason':'Gate FAIL lacks concrete fact IDs and evidence references.'})
            else:
                for fact in facts:
                    fid=fact['fact_id']
                    owner=claimed.get(fid)
                    if fid in seen or owner in failed_requirements or owner in ordinary_failed and owner!=gid:
                        duplicates.append({'fact_id':fid,'owner':direct.get(fid,claimed.get(fid,'earlier_gate'))})
                    else:remaining.append(fid)
                seen.update(remaining)
                if gate.get('fatal'):
                    fatal=True
                elif remaining:independent.append(gid)
        details.append({'gate_id':gid,'verdict':verdict,'fatal':bool(gate.get('fatal')),
                        'duplicate_facts':duplicates,'independent_fact_ids':remaining,
                        'penalty':2 if gid in independent else 0})
    declared=(attribution or {}).get('independent_gate_ids')
    if declared is not None and (len(declared)!=len(set(declared)) or set(declared)!=set(independent)):
        gaps.append({'reason':'Supplied Gate attribution disagrees with concrete recorded facts.'})
    return {'independent_gate_ids':independent,'penalty':2*len(independent),'details':details,
            'unresolved':gaps,'fatal_input':fatal,'cross_requirement_causal_deduplication':False}


def build_run_report(rows,severity_results,gates,subject,dimensions,visual_score,*,legacy_result=None,gate_attribution=None):
    """dimensions is the complete expected ``Evidence ID -> static/dynamic`` map.

    ``rows`` must be effective condition rows after DEC-029 binding, preferably
    flattened from legacy_result.requirements[].conditions. No root-cause
    deduplication is applied to their already established cross-Requirement FAILs.
    """
    row_ids=[r.get('evidence_id') for r in rows]
    if len(row_ids)!=len(set(row_ids)) or any(not isinstance(e,str) or not e for e in row_ids):raise ValueError('Duplicate or missing Evidence identity.')
    if not isinstance(dimensions,dict) or any(v not in {'static','dynamic'} for v in dimensions.values()):raise ValueError('Use an explicit Evidence-to-dimension inventory.')
    if set(row_ids)!=set(dimensions):raise ValueError('Effective Evidence rows differ from the full expected dimension inventory.')
    if any(r.get('verdict') not in {'PASS','FAIL','UNRESOLVED'} or not r.get('requirement_id') for r in rows):raise ValueError('Invalid effective condition verdict/Requirement identity.')
    severity_bundle=severity_results if isinstance(severity_results,dict) else None
    severity=severity_bundle['results'] if severity_bundle is not None else severity_results
    if not isinstance(severity,list):raise ValueError('Severity results must be a list or grade_failed_evidence result.')
    by_severity={s.get('evidence_id'):s for s in severity}
    if len(by_severity)!=len(severity):raise ValueError('An Evidence cannot receive multiple severity deductions.')
    failures={r['evidence_id'] for r in rows if r['verdict']=='FAIL'}
    if set(by_severity)-failures:raise ValueError('Severity supplied for a non-FAIL or unknown Evidence.')
    input_errors=[]
    if severity_bundle and severity_bundle.get('input_rows_sha256')!=fingerprint(rows):input_errors.append('Severity rows do not match the effective condition inputs.')
    entries=[];mandatory_unknown=[];severity_unknown=[]
    requirements={}
    for row in rows:
        eid=row['evidence_id'];dimension=dimensions[eid];verdict=row['verdict'];grade=by_severity.get(eid)
        unknowns=_leaf_unknowns(row)
        if row.get('mandatory',True) and unknowns:mandatory_unknown.append({'evidence_id':eid,'details':unknowns})
        deduction=None
        if verdict=='FAIL':
            valid=(grade is not None and grade.get('status')=='SCORED' and _number(grade.get('deduction'))
                   and grade.get('level') in LEVELS and LEVELS[grade['level']]==grade['deduction']
                   and isinstance(grade.get('reason'),str) and bool(grade['reason'].strip())
                   and bool(grade.get('evidence_refs')) and grade.get('requirement_id',row['requirement_id'])==row['requirement_id'])
            if valid:deduction=grade['deduction']
            else:severity_unknown.append({'evidence_id':eid,'reason':grade.get('reason') if grade else 'No validated severity returned.'})
        entry={'evidence_id':eid,'requirement_id':row['requirement_id'],'dimension':dimension,'mandatory':row.get('mandatory',True),
               'verdict':verdict,'deduction':deduction,'severity':copy.deepcopy(grade),'independent_unresolved':unknowns,
               'evidence_refs':copy.deepcopy(row.get('evidence_refs',[]))}
        entries.append(entry)
        req=requirements.setdefault(row['requirement_id'],{'requirement_id':row['requirement_id'],'dimension':dimension,
            'failed_evidence_ids':[],'confirmed_deduction_sum':0,'ungraded_failed_evidence_ids':[]})
        if req['dimension']!=dimension:raise ValueError('Requirement appears in multiple dimensions.')
        if verdict=='FAIL':
            req['failed_evidence_ids'].append(eid)
            if deduction is None:req['ungraded_failed_evidence_ids'].append(eid)
            else:req['confirmed_deduction_sum']+=deduction
    scores={}
    for dimension in ('static','dynamic'):
        values=[e for e in entries if e['dimension']==dimension]
        deduction=sum(e['deduction'] for e in values if e['deduction'] is not None)
        uncertain=any(e['mandatory'] and e['independent_unresolved'] or e['verdict']=='FAIL' and e['deduction'] is None for e in values)
        complete=bool(values) and not uncertain and not input_errors
        scores[dimension]={'applicable':bool(values),'evidence_count':len(values),
            'verdict_counts':{v:sum(e['verdict']==v for e in values) for v in ('PASS','FAIL','UNRESOLVED')},
            'confirmed_deduction_sum':deduction,'diagnostic_score':10-deduction if values else None,
            'complete':complete,'score':10-deduction if complete else None}
    visual=copy.deepcopy(visual_score) if isinstance(visual_score,dict) else {'score':visual_score,'source':'caller_supplied'}
    value=visual.get('score')
    visual_complete=_number(value) and 0<=value<=10 and visual.get('status') not in {'UNRESOLVED','NOT_TESTED','PARTIAL'}
    if not visual_complete:visual['score']=None
    visual['complete']=visual_complete;scores['visual']=visual
    gates_summary=_gates(gates,rows,gate_attribution or (legacy_result or {}).get('attribution'))
    if legacy_result is not None:
        input_errors.extend(copy.deepcopy(legacy_result.get('validation_errors',[])))
        # Legacy independent uncertainty is retained; its score formula is not rerun.
        for gap in legacy_result.get('unresolved',[]):
            if gap not in mandatory_unknown:mandatory_unknown.append(copy.deepcopy(gap))
    # User-authorized experiment: normalize only truly absent dimensions.
    # An applicable dimension with unknown Evidence remains present and unknown.
    included = ['visual']+[k for k in ('dynamic','static') if scores[k]['applicable']]
    weight_sum = sum(WEIGHTS[k] for k in included)
    weights = {k:WEIGHTS[k]/weight_sum for k in included}
    diagnostic=(sum(weights[k]*(scores[k]['score'] if k=='visual' else scores[k]['diagnostic_score']) for k in included)-gates_summary['penalty']
                if bool(rows) and visual_complete and not gates_summary['fatal_input'] else None)
    complete=(bool(rows) and all(scores[k]['complete'] for k in included) and not mandatory_unknown and not severity_unknown
              and not gates_summary['unresolved'] and not input_errors and not gates_summary['fatal_input'])
    scores['combined']={'weights':weights,'base_weights':WEIGHTS,'absent_dimension_policy':'Normalize the weights of present dimensions; unresolved is not absent.',
                        'gate_penalty':gates_summary['penalty'],'complete':complete,
                        'score':diagnostic if complete else None,'diagnostic_score':diagnostic}
    return {'contract_version':VERSION,'status':'COMPLETE_EXPERIMENTAL' if complete else 'PARTIAL_EXPERIMENTAL',
        'subject':copy.deepcopy(subject),'scores':scores,'requirements':list(requirements.values()),'evidence':entries,
        'gates':gates_summary,'mandatory_unresolved':mandatory_unknown,
        'mandatory_unresolved_counts':unresolved_counts(mandatory_unknown,dimensions),
        'severity_unresolved':severity_unknown,'input_errors':input_errors,
        'legacy_baseline':copy.deepcopy(legacy_result),'formula':'D1/D2=10-sum(failed Evidence severities); ExperimentalFinal=normalized_present_weights(visual=0.4,D2=0.4,D1=0.2)-2*independent_gates; no clipping',
        'same_requirement_policy':'Sum all distinct failed Evidence deductions; each Evidence once.',
        'research_acceptance':'NOT_ESTABLISHED_BY_EXPERIMENTAL_SCORE',
        'boundary':'Separate experimental result; legacy official scoring and existing verdict artifacts remain unchanged.',
        'provenance':{'effective_rows_sha256':fingerprint(rows),'severity_sha256':fingerprint(severity_results),
                      'gate_results_sha256':fingerprint(gates),'dimensions_sha256':fingerprint(dimensions)}}


def _display(value):return '未完成' if value is None else str(value)


def write_run_report(report,out):
    directory=Path(out);directory.mkdir(parents=True,exist_ok=True)
    paths=[directory/'experiment_result.json',directory/'experiment_report.md']
    if any(p.exists() for p in paths):raise ValueError('Do not overwrite an existing experimental report.')
    write(paths[0],report)
    subject=report['subject'];scores=report['scores'];legacy=report.get('legacy_baseline') or {}
    gaps=report.get('mandatory_unresolved_counts') or unresolved_counts(report['mandatory_unresolved'],[e['evidence_id'] for e in report['evidence']])
    lines=[f"# 实验评分：{subject.get('case_id','unknown')} / {subject.get('model_id','unknown')}",
        '',f"状态：{report['status']}。本报告与原正式评分分开保存。",'',
        '| 指标 | 完整分 | 当前已确认扣分下的诊断值 |','|---|---:|---:|']
    for name,label in [('visual','视觉'),('dynamic','动态'),('static','静态'),('combined','综合')]:
        value=scores[name];lines.append(f"| {label} | {_display(value.get('score'))} | {_display(value.get('diagnostic_score',value.get('score')))} |")
    lines+=['',report['formula'],'',
        f"旧公式基线：正式分 {_display(legacy.get('formal_score'))}；旧公式诊断分 {_display(legacy.get('diagnostics',{}).get('final_score'))}。",'',
        f"独立门禁扣分：{report['gates']['penalty']}。mandatory 未决 Evidence（去重）：{gaps['evidence_count']}；原始未决记录：{gaps['gap_record_count']}（其中未关联 Evidence：{gaps['unattributed_gap_record_count']}）；FAIL 尚未完成分档：{len(report['severity_unresolved'])}。",'',
        '| Requirement | 已失败 Evidence | 已确认累计扣分 | 未完成分档 |','|---|---|---:|---|']
    for req in report['requirements']:
        if req['failed_evidence_ids']:
            lines.append('| '+req['requirement_id']+' | '+', '.join(req['failed_evidence_ids'])+' | '+str(req['confirmed_deduction_sum'])+' | '+', '.join(req['ungraded_failed_evidence_ids'])+' |')
    lines+=['','| Evidence | 状态 | 扣分 | 影响说明 |','|---|---|---:|---|']
    for evidence in report['evidence']:
        if evidence['verdict']=='PASS' and not evidence['independent_unresolved']:continue
        grade=evidence['severity'] or {};reason=str(grade.get('reason') or evidence['independent_unresolved'] or '').replace('|','\\|').replace('\n',' ')
        lines.append(f"| {evidence['evidence_id']} | {evidence['verdict']} | {_display(evidence['deduction'])} | {reason} |")
    lines+=['','未决不扣分，也不视作通过。诊断值不替代完整实验分。允许负分，不做截零、封顶或跨 Requirement 根因去重。',
            '完整引用、门禁事实归因、原公式结果和未决详情保存在同目录 JSON 中。','']
    paths[1].write_text('\n'.join(lines),encoding='utf-8')
    return {'json':str(paths[0]),'markdown':str(paths[1])}


def write_experiment_summary(reports,out):
    directory=Path(out);directory.mkdir(parents=True,exist_ok=True)
    paths={name:directory/name for name in ('experiment_summary.json','experiment_summary.csv','score_boxplots.png','score_boxplots.svg')}
    if any(p.exists() for p in paths.values()):raise ValueError('Do not overwrite an existing experimental summary.')
    rows=[];plotted={key:{} for key in ('visual','dynamic','static','combined')}
    for index,report in enumerate(reports,1):
        subject=report['subject'];scores=report['scores'];legacy=report.get('legacy_baseline') or {};model=str(subject.get('model_id','unknown'))
        gaps=report.get('mandatory_unresolved_counts') or unresolved_counts(report['mandatory_unresolved'],[e['evidence_id'] for e in report['evidence']])
        row={'run_index':index,'case_id':subject.get('case_id'),'model_id':model,'output_sha256':subject.get('output_sha256'),
            'status':report['status'],'mandatory_unresolved_count':gaps['evidence_count'],
            'mandatory_unresolved_evidence_count':gaps['evidence_count'],
            'mandatory_unresolved_gap_record_count':gaps['gap_record_count'],
            'mandatory_unresolved_unattributed_record_count':gaps['unattributed_gap_record_count'],
            'severity_unresolved_count':len(report['severity_unresolved']),'independent_gate_penalty':report['gates']['penalty'],
            'legacy_formal_score':legacy.get('formal_score'),'legacy_diagnostic_score':legacy.get('diagnostics',{}).get('final_score')}
        for key in plotted:
            row[key+'_score']=scores[key].get('score');row[key+'_diagnostic_score']=scores[key].get('diagnostic_score',scores[key].get('score'))
            if scores[key].get('complete') and _number(scores[key].get('score')):plotted[key].setdefault(model,[]).append(scores[key]['score'])
        rows.append(row)
    summary={'contract_version':'experimental-cohort-summary/1.1','run_count':len(rows),'runs':rows,
             'plot_values':plotted,'plot_policy':'Only complete scores per metric are plotted; missing scores are not replaced with zero. Negative scores remain unchanged.',
             'research_acceptance':'NOT_ESTABLISHED_BY_PLOTS_OR_SCORE_DISTRIBUTIONS'}
    write(paths['experiment_summary.json'],summary)
    columns=list(rows[0]) if rows else ['run_index','case_id','model_id','status']
    with paths['experiment_summary.csv'].open('w',encoding='utf-8-sig',newline='') as handle:
        writer=csv.DictWriter(handle,fieldnames=columns);writer.writeheader();writer.writerows(rows)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    figure,axes=plt.subplots(2,2,figsize=(12,8))
    for axis,(metric,models) in zip(axes.flat,plotted.items()):
        names=sorted(models)
        if names:
            positions=list(range(1,len(names)+1));values=[models[m] for m in names]
            axis.boxplot(values,positions=positions,showmeans=True)
            axis.set_xticks(positions);axis.set_xticklabels([m+' (n='+str(len(models[m]))+')' for m in names],rotation=20,ha='right')
        else:axis.text(.5,.5,'No complete scores',ha='center',va='center',transform=axis.transAxes)
        axis.set_title(metric.capitalize());axis.set_ylabel('Experimental score');axis.grid(axis='y',alpha=.25)
    figure.suptitle('Experimental scores: complete observations only; negative values retained')
    figure.tight_layout();figure.savefig(paths['score_boxplots.png'],dpi=180);figure.savefig(paths['score_boxplots.svg'])
    plt.close(figure)
    return {'summary':summary,'files':{k:str(v) for k,v in paths.items()}}
