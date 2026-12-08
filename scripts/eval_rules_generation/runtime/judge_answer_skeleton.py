"""Prepare exact reply rows and geometry-only citation choices for the Judge.

This module does not judge pixels or fill any verdict/sufficiency answer. The
existing coverage calculation supplies state/choice/cycle eligibility, so the
reply guide cannot silently use a different definition from the validator.
"""
from __future__ import annotations

from collections import Counter
from .judge_revalidation import coverage_assessment


def add_answer_skeleton(request):
    """Annotate a prepared request in place; keep every observation intact."""
    pairs=[(key,m['candidate_id']) for key,t in request['resolution'].items() for m in t['members']]
    subjects=set(pairs)
    for sample in request['samples']:
        for key,nodes in sample['snapshot']['targets'].items():
            for node in nodes:
                node['judge_role']='reporting_subject' if (key,node['candidate_id']) in subjects else 'context_only'
    members=[]
    for key,member in pairs:
        observed=[s['sample_id'] for s in request['samples'] if any(
            n.get('candidate_id')==member for n in s['snapshot']['targets'].get(key,[]))]
        members.append({'target':key,'candidate_id':member,'verdict':None,'reason':'',
                        'sample_ids':observed,'asset_ids':[]})
    reviews=[{'sample_id':s['sample_id'],'sufficient':None,'reason':'','asset_ids':[]}
             for s in request['samples']]
    request['answer_skeleton']={'evidence_id':request['evidence_id'],'verdict':None,'reason':'',
                                'member_results':members,'sample_reviews':reviews}

    # This private probe asks only which supplied images could cover declared
    # units if reviewed as sufficient. No hypothetical result is persisted.
    probe={'member_results':[{**r,'asset_ids':[a['asset_id'] for a in request['assets']]} for r in members],
           'sample_reviews':[{**r,'sufficient':True,'asset_ids':next(s['asset_ids'] for s in request['samples'] if s['sample_id']==r['sample_id'])} for r in reviews]}
    coverage=coverage_assessment(probe,request)
    assets={a['asset_id']:a for a in request['assets']}
    units=[]
    for unit in coverage['units']:
        choices={}
        for aid in unit['asset_ids']:
            choices.setdefault(assets[aid]['sample_id'],[]).append(aid)
        identity={k:unit[k] for k in ('target','candidate_id','role','members','type','required_state') if k in unit}
        units.append({**identity,'complete_view_choices':[{'sample_id':sid,'asset_ids':aids} for sid,aids in choices.items()]})
    request['citation_guide']={
        'meaning':'Geometry/capture eligibility only, not a PASS or a sufficiency judgment. Select cited images after inspecting them. Empty choices mean unavailable coverage; never invent a citation.',
        'required_citations':units,
        'sample_assets':[{'sample_id':s['sample_id'],'available_asset_ids':s['asset_ids']} for s in request['samples']],
        'unavailable_coverage':coverage['gaps'],
    }
    return request


def retry_details(answer,request):
    """Describe exact contract defects; never repair or relabel the answer."""
    expected={(k,m['candidate_id']) for k,t in request['resolution'].items() for m in t['members']}
    rows=answer.get('member_results',[]) if isinstance(answer,dict) else []
    counts=Counter((r.get('target'),r.get('candidate_id')) for r in rows if isinstance(r,dict))
    def identities(values):
        return [{'target':k,'candidate_id':m} for k,m in sorted(values,key=str)]
    details={'expected_members':identities(expected),'missing_members':identities(expected-set(counts)),
             'unexpected_members':identities(set(counts)-expected),
             'duplicated_members':identities(k for k,v in counts.items() if v>1)}
    if isinstance(answer,dict):
        try:details['coverage_gaps']=coverage_assessment(answer,request)['gaps']
        except (KeyError,TypeError,ValueError):details['coverage_gaps']=[{'reason':'Answer structure prevents coverage inspection; use the supplied skeleton.'}]
    guide=request.get('citation_guide',{})
    gap_pairs={(g.get('target'),g.get('candidate_id')) for g in details.get('coverage_gaps',[]) if g.get('target')}
    choices=guide.get('required_citations',[])
    details['required_citation_choices']=[u for u in choices if not gap_pairs or (u.get('target'),u.get('candidate_id')) in gap_pairs or u.get('type')=='RELATION_CONTEXT']
    details['instruction']='Return exactly the answer_skeleton member identities and sample review identities, one row each. Cite a complete view for every declared state from these choices. Do not alter the criterion or invent observations.'
    return details
