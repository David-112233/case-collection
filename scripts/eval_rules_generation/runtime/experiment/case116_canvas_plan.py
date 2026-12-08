"""Explicit normalized canvas actions, independent of GT cell-node indexes."""
from __future__ import annotations
import copy
from pathlib import Path
from ...preparation.policy import read_json
from ...preparation.multi_case.storage import save_json
from ...preparation.compiler import digest

def build(case:Path,out:Path):
    source=case/'evaluation_preparation/v1/acquisition_plan.json';plan=copy.deepcopy(read_json(source))
    if plan['case_id']!='case-116':raise ValueError('this finite adapter is only for case116')
    steps=[{'action':'capture','capture_states':['drawing_trace.before']}]
    # Ordinary sampling points, not expected positions, acceptance thresholds,
    # GT selectors, or claims that the DOM contains 3750 individual cells.
    points=[(.08,.1),(.85,.1),(.15,.3),(.5,.55),(.1,.9),(.9,.9)]
    for i,(x,y) in enumerate(points):
        steps.extend([{'action':'hover','target':'drawing','position':{'x_fraction':x,'y_fraction':y},'observation_label':'canvas-point-'+str(i)},
                      {'action':'wait','ms':50},{'action':'capture','capture_states':['drawing_trace.entered']},
                      {'action':'pointer_outside'},{'action':'wait','ms':100},{'action':'capture','capture_states':['drawing_trace.left']}])
    original=plan['scenarios']['drawing_trace']['steps']
    start=next(i for i,s in enumerate(original) if s.get('capture_states')==['drawing_trace.accumulated'])
    steps.extend(copy.deepcopy(original[start:]))
    plan['scenarios']['drawing_trace']['steps']=steps
    plan['scenarios']['drawing_trace']['members']=[]
    plan['scenarios']['drawing_trace']['member_identity']='Physical canvas-relative probe points; actual hit-test retained. No GT node index equivalence is assumed.'
    plan['experiment_plan_adaptation']={'kind':'case116-normalized-canvas-probes/1.0','source_plan_sha256':digest(source),'points':points,'criterion_change':False,'reason':'The subject need not represent each drawing grid location as one GT-equivalent DOM node.'}
    save_json(out,plan);return plan

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--case',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();build(a.case,a.out)
