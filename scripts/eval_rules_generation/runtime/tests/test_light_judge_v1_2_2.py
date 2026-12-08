"""Offline regressions for the observed Stage B defects; never sends API calls."""
import copy
import json
import tempfile
import unittest
from pathlib import Path

from scripts.eval_rules_generation.runtime import light_judge_v1_2_2 as light
from scripts.eval_rules_generation.runtime import light_judge_v1_2_1 as old
from scripts.eval_rules_generation.runtime.binding_validation_v1_2_2 import validate_bindings
from scripts.eval_rules_generation.runtime.common import ROOT, read, fingerprint
from scripts.eval_rules_generation.runtime.tests.test_light_judge_v1_2_1 import cfg as old_cfg, fixture
from scripts.eval_rules_generation.runtime.tests.test_light_judge import answer, reply
from scripts.eval_rules_generation.runtime.experiment import light_severity_v1_2_2 as severity

CASE = ROOT/'evaluations/R01_20261020_48x8/cases/case-004-T2'
ARCHIVE = ROOT/'自动化评测流程优化/experiments/light_judge_stage_b_20261110/run_01'


def config(ids):
    value=old_cfg(ids);value['judge_protocol']=light.PROTOCOL
    for key in ('light_batch_plan','light_measurement_plan'):
        plan=value[key];plan.update(protocol=light.PROTOCOL,version=plan['version'].replace('1.2.1','1.2.2'))
        plan['plan_sha256']=fingerprint({k:v for k,v in plan.items() if k!='plan_sha256'})
    return value


class ProtocolTests(unittest.TestCase):
    def test_normal_judge_prompt_unchanged(self):
        self.assertEqual(light.PROMPT_SHA256,old.PROMPT_SHA256)
        self.assertEqual(old.PROMPT_SHA256,'32d1191ccac1e23aee2ec96332aad4b17bf412e74947fd77ccd3f9e4ed0bf93a')

    def test_exclusion_keywords_do_not_select_measurements(self):
        for text in ['图片正常显示；底色由SR-30.C4检查。','图片正常显示，不要求特定颜色，不规定宽度。']:
            self.assertEqual(light._measurement_fields({'criterion':{'source_condition':text}}),{'style':[],'geometry':False})
        self.assertIn('backgroundColor',light._measurement_fields({'criterion':{'source_condition':'底色为灰色'}})['style'])

    def test_all_equal_members_do_not_trigger(self):
        p={'members':[{'member_id':i} for i in ('a','b','c')], 'states':[{'measurements':[
            {'member':i,'style':{'color':'gray'}} for i in ('a','b','c')]}]}
        f={'style':['color'],'geometry':False};a=answer('FAIL',failed_members=['a'])
        self.assertEqual(light.omitted_members(p,a,f),{})
        p['states'][0]['measurements'][-1]['style']['color']='white'
        self.assertEqual(light.omitted_members(p,a,f),{'b':['a']})

    def test_reason_length_and_explicit_contradiction(self):
        self.assertIsNotNone(light.reason_problem(answer('FAIL',reason='应判为PASS。')))
        self.assertIsNotNone(light.reason_problem(answer('FAIL',reason='a'*151)))
        self.assertIsNone(light.reason_problem(answer('FAIL',reason='文字不满足完整显示要求。')))

    def test_reason_retries_once_then_unresolved(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);t=fixture(root);t['request']['judge_protocol']=light.PROTOCOL;calls=[]
            def client(*args):
                calls.append(args);return reply({'R.C1':answer('FAIL',reason='应为PASS。',failed_members=['n1'])})
            result=light.run_batches([t],root,root/'out',config(['R.C1']),client)
            self.assertEqual(len(calls),2);self.assertEqual(result['R.C1']['verdict'],'UNRESOLVED')

    def test_english_sentence_not_rejected_by_raw_character_length(self):
        text="The secondary navigation panel displays the All entry on the far left, the group of navigation links in the center, and the highlight text on the far right, with spacing that visually distributes the parts across the available width."
        self.assertGreater(len(text),150)
        self.assertIsNone(light.reason_problem(answer('PASS',reason=text)))
        self.assertIsNotNone(light.reason_problem(answer('FAIL',reason='截'*151)))

    def test_missing_id_does_not_consume_reason_retry(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);t=fixture(root);t['request']['judge_protocol']=light.PROTOCOL;calls=[]
            def client(*args):
                calls.append(args)
                if len(calls)==1:return reply({})
                return reply({'R.C1':answer('PASS' if len(calls)==3 else 'FAIL',reason='OK' if len(calls)==3 else '应为PASS。')})
            result=light.run_batches([t],root,root/'out',config(['R.C1']),client)
            self.assertEqual(len(calls),3);self.assertEqual(result['R.C1']['verdict'],'PASS')

    def test_specific_member_retry(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);t=fixture(root);q=t['request'];q['judge_protocol']=light.PROTOCOL
            q['members'].append(dict(q['members'][0],member_id='n3',candidate_id='n3'))
            node=copy.deepcopy(q['samples'][0]['snapshot']['targets']['target'][0]);node['candidate_id']='n3';node['computed_style']['color']='white'
            q['samples'][0]['snapshot']['targets']['target'].append(node);calls=[]
            def client(prompt,images):
                calls.append(prompt)
                return reply({'R.C1':answer('FAIL',failed_members=['n1'] if len(calls)==1 else ['n1','n2'])})
            result=light.run_batches([t],root,root/'out',config(['R.C1']),client)
            self.assertEqual(len(calls),2);self.assertIn(light.MEMBER_RETRY+'n2',calls[-1]);self.assertEqual(result['R.C1']['failed_members'],['n1','n2'])

    def test_severity_symbolic_reference_and_validation_retry(self):
        row={'evidence_id':'R.C1','requirement_id':'R','verdict':'FAIL','judge_result':{'verdict':'FAIL','reason':'“Hom” is clipped','failed_members':[]}}
        context={'source_condition':'选中文字完整显示','requirement_id':'R'}
        request=severity.build_request(row,context)
        self.assertIn('judge_reason',request['allowed_evidence_refs']);self.assertNotIn('“Hom” is clipped',request['allowed_evidence_refs'])
        calls=[]
        def client(prompt,images):
            calls.append(prompt)
            a={'evidence_id':'R.C1','status':'SCORED','deduction':1,'level':'medium','reason':'Needs context','evidence_refs':['bad free text' if len(calls)==1 else 'judge_reason']}
            return {'model':'judge','content':json.dumps({'answers':{'R.C1':a}})}
        with tempfile.TemporaryDirectory() as d:
            result=severity.grade_failed_evidence([row],{'R.C1':context},{'judge_protocol':light.PROTOCOL,'model':'judge'},Path(d)/'out',call=client)
        self.assertEqual(len(calls),2);self.assertIn(severity.FORMAT_RETRY,calls[1]);self.assertEqual(result['results'][0]['level'],'medium')

    def test_old_anchor_hash_and_new_shorter_anchor(self):
        from scripts.eval_rules_generation.runtime.experiment.light_severity_v1_1 import protocol_prompt
        oldprompt,hash_=protocol_prompt(old.PROTOCOL)
        self.assertEqual(hash_,'b5a12a47142588d8e9080b599a61199d1ab9eb8f75b241e838591cf5c5e29e45')
        self.assertLessEqual(len(severity.PROMPT),len(oldprompt))


class BindingTests(unittest.TestCase):
    def check_archive(self,model):
        certificate=read(ARCHIVE/model/'target_bindings.json')
        config=read(CASE/'evaluation/runtime__cost_20261027/resolver_config.json')
        config['targets']['hero.message.text']['noninteractive_text']=True
        result=validate_bindings(certificate,read(CASE/'evaluation/preparation/target_registry.json'),config)
        self.assertEqual(certificate,read(ARCHIVE/model/'target_bindings.json'))
        return result

    def test_pro_and_minimax_container_types_corrected(self):
        for model in ['deepseek-v4-pro-0813','minimax-m3']:
            r=self.check_archive(model);byid={c['candidate_id']:c for c in r['inventory']['candidates']}
            self.assertEqual(byid[r['targets']['language']['members'][0]['candidate_id']]['tag'],'select')
            self.assertEqual(r['targets']['secondary.links']['status'],'RESOLVED')
            self.assertTrue(r['targets']['secondary.links']['members'])
            self.assertTrue(all(byid[m['candidate_id']]['tag']=='a' for m in r['targets']['secondary.links']['members']))
            self.assertEqual(r['targets']['secondary.highlight']['status'],'RESOLVED')

    def test_text_link_confusion_corrected(self):
        for model in ['glm-5.2','glm-5.3']:
            r=self.check_archive(model);text=r['targets']['hero.message.text']
            self.assertEqual(text['status'],'RESOLVED')
            self.assertEqual(text['members'][0]['kind'],'text_run')
            self.assertNotEqual(text['members'][0]['candidate_id'],r['targets']['hero.message.link']['members'][0]['candidate_id'])

    def test_extra_group_members_preserved_and_no_control_is_unresolved(self):
        nodes=[{'candidate_id':'p','kind':'element','tag':'div','document_order':0}]
        nodes += [{'candidate_id':str(i),'parent_id':'p','kind':'element','tag':'a','document_order':i+1} for i in range(7)]
        cert={'inventory':{'candidates':nodes},'targets':{'scope':{'status':'RESOLVED','members':[{'candidate_id':'p'}]},'links':{'status':'RESOLVED','members':[{'candidate_id':'p'}]},'select':{'status':'RESOLVED','members':[{'candidate_id':'p'}]}}}
        reg={'targets':{'scope':{'cardinality':'single'},'links':{'cardinality':'group'},'select':{'cardinality':'single'}}}
        cfg={'targets':{'scope':{},'links':{'mode':'links','scope':'scope'},'select':{'family':'select'}}}
        r=validate_bindings(cert,reg,cfg)
        self.assertEqual(len(r['targets']['links']['members']),7)
        self.assertEqual(r['targets']['select']['status'],'UNRESOLVED');self.assertEqual(r['targets']['select']['members'],[])

    def test_duplicate_ownership_can_point_forward(self):
        from scripts.eval_rules_generation.runtime.aggregate_scores import aggregate
        compiled=read(CASE/'evaluation/preparation/compiled_eval_rules.json')
        compiled['fact_ownership']=[{'source':'SR-30.C1','owner':'SR-30.C5','fact_kind':'broken_image'}]
        folder=ARCHIVE/'qwen3.8-max';rows=read(folder/'evidence_verdicts.json')
        grades={s['evidence_id']:s for s in read(folder/'severity/severity_results.json')['results']}
        policy=read(ROOT/'scripts/eval_rules_generation/preparation/evaluation_policy.json')['scoring_policy']
        r=aggregate(compiled,rows,read(folder/'gate_results.json'),severities=grades,scoring_policy=policy)
        c=next(s for s in r['evidence_scores'] if s['evidence_id']=='SR-30.C1')
        self.assertEqual(c['deduction'],0);self.assertEqual(c['duplicate_of'],'SR-30.C5')
        compiled.pop('fact_ownership');r=aggregate(compiled,rows,read(folder/'gate_results.json'),severities=grades,scoring_policy=policy)
        self.assertEqual(next(s for s in r['evidence_scores'] if s['evidence_id']=='SR-30.C1')['deduction'],0.5)



class ContinuousSeverityScaleTests(unittest.TestCase):
    """DEC-049 bands, opt-in by judge_config severity_scale; default behaviour unchanged."""
    ROW={'evidence_id':'R.C1','requirement_id':'R','verdict':'FAIL','judge_result':{'verdict':'FAIL','reason':'title clipped','failed_members':[]}}
    CONTEXT={'source_condition':'标题完整显示','requirement_id':'R'}

    def grade(self,deductions,scale=severity.CONTINUOUS_SCALE,level='light'):
        calls=[]
        def client(prompt,images):
            calls.append(prompt)
            a={'evidence_id':'R.C1','status':'SCORED','deduction':deductions[min(len(calls),len(deductions))-1],
               'level':level,'reason':'局部偏差，取下段','evidence_refs':['judge_reason']}
            return {'model':'judge','content':json.dumps({'answers':{'R.C1':a}})}
        config={'judge_protocol':light.PROTOCOL,'model':'judge'}
        if scale:config['severity_scale']=scale
        with tempfile.TemporaryDirectory() as d:
            bundle=severity.grade_failed_evidence([self.ROW],{'R.C1':self.CONTEXT},config,Path(d)/'out',call=client)
            sent=json.loads((Path(d)/'out'/'0001-evidence'/'request.json').read_text(encoding='utf-8'))
        return bundle,calls,sent

    def test_default_prompt_and_hash_unchanged(self):
        self.assertEqual(severity.protocol_prompt(light.PROTOCOL),(severity.PROMPT,severity.PROMPT_SHA256))
        prompt,_=severity.protocol_prompt(light.PROTOCOL,severity.CONTINUOUS_SCALE)
        for text in ('light 扣 0.25–0.75','medium 扣 0.75–1.25','severe 扣 1.25–1.75','两位小数'):self.assertIn(text,prompt)
        self.assertNotIn('light=0.5',prompt)
        with self.assertRaises(severity.ValidationError):severity.protocol_prompt(light.PROTOCOL,'other')

    def test_in_band_value_is_kept_and_scale_recorded(self):
        bundle,calls,sent=self.grade([0.47])
        r=bundle['results'][0]
        self.assertEqual((r['status'],r['level'],r['deduction'],r['deduction_scale']),('SCORED','light',0.47,severity.CONTINUOUS_SCALE))
        self.assertEqual(len(calls),1);self.assertNotIn('deduction_scale',sent)
        self.assertEqual(bundle['deduction_scale'],severity.CONTINUOUS_SCALE)

    def test_out_of_band_or_three_decimals_retry_then_unresolved(self):
        bundle,calls,_=self.grade([0.9,0.475])
        self.assertEqual(len(calls),2);self.assertEqual(bundle['results'][0]['status'],'UNRESOLVED')
        bundle,_,_=self.grade([1.5,0.3],level='medium')
        self.assertEqual(bundle['results'][0]['status'],'UNRESOLVED')
        bundle,_,_=self.grade([0.75],level='medium')
        self.assertEqual(bundle['results'][0]['deduction'],0.75)

    def test_without_scale_only_fixed_values(self):
        bundle,_,_=self.grade([0.47,0.47],scale=None)
        self.assertEqual(bundle['results'][0]['status'],'UNRESOLVED');self.assertNotIn('deduction_scale',bundle)

    def test_aggregate_uses_declared_in_band_values_only(self):
        from scripts.eval_rules_generation.runtime.aggregate_scores import aggregate
        from scripts.eval_rules_generation.runtime.tests.test_severity_scoring import COMPILED, POLICY, PUBLICATION, row
        rows=[row('R1','C1','FAIL'),row('R1','C2','FAIL'),row('R2','C1','PASS')]
        scale={'deduction_scale':severity.CONTINUOUS_SCALE}
        grades={'R1.C1':{'status':'SCORED','level':'light','deduction':0.47,**scale},
                'R1.C2':{'status':'SCORED','level':'medium','deduction':1.13,**scale}}
        r=aggregate(COMPILED,rows,[],PUBLICATION,severities=grades,scoring_policy=POLICY)
        self.assertEqual(r['diagnostics']['dimensions']['static']['deduction'],1.6)
        self.assertEqual(r['formal_score'],0.5*8.4+0.5*10);self.assertIn('in-band',r['formula'])
        grades['R1.C2']={'status':'SCORED','level':'medium','deduction':1.13}
        r=aggregate(COMPILED,rows,[],PUBLICATION,severities=grades,scoring_policy=POLICY)
        self.assertIsNone(r['formal_score']);self.assertEqual(r['diagnostics']['ungraded_failed_evidence'],1)
        grades['R1.C2']={'status':'SCORED','level':'medium','deduction':1.3,**scale}
        self.assertIsNone(aggregate(COMPILED,rows,[],PUBLICATION,severities=grades,scoring_policy=POLICY)['formal_score'])


class InlineSeverityTests(unittest.TestCase):
    """DEC-052: opt-in grading inside the condition call; default 1.2.2 bytes unchanged."""
    def sev(self,level='light',position='high',deduction=0.62):
        return {'level':level,'position':position,'deduction':deduction,'reason':'4/5 链接缺字仍可认，接近 medium'}

    def run_one(self,answers,fixed=False):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);t=fixture(root);t['request']['judge_protocol']=light.PROTOCOL;calls=[]
            if fixed:t['request'].update(fixed_verdict='FAIL',program_failure='door band missing')
            cfg=config(['R.C1']);cfg['light_inline_severity']=light.INLINE_SCALE
            def client(prompt,images):
                calls.append(prompt);return reply({'R.C1':answers[min(len(calls),len(answers))-1]})
            result=light.run_batches([t],root,root/'out',cfg,client)
            return result['R.C1'],calls

    def test_prompt_opt_in_only(self):
        self.assertEqual(light.active_prompt({}),(light.PROMPT,light.PROMPT_SHA256))
        self.assertEqual(light.answer_tail(False),'\nANSWER_FORMAT\n'+light.ANSWER_FORMAT)
        prompt,digest=light.active_prompt({'light_inline_severity':light.INLINE_SCALE})
        self.assertNotEqual(digest,light.PROMPT_SHA256)
        for text in ('第一步 定档','第二步 档内再选','low 下段','high 上段','示例','数字不要照抄','fixed_verdict'):self.assertIn(text,prompt)
        with self.assertRaises(ValueError):light.active_prompt({'light_inline_severity':'other'})

    def test_valid_grade_is_attached_in_one_call(self):
        result,calls=self.run_one([answer('FAIL',failed_members=['n1','n2'],severity=self.sev())])
        self.assertEqual(len(calls),1);self.assertEqual(result['verdict'],'FAIL')
        g=result['inline_severity']
        self.assertEqual((g['level'],g['band_position'],g['deduction'],g['deduction_scale']),('light','high',0.62,light.INLINE_SCALE))
        self.assertIn('第二步 档内再选',calls[0])

    def test_value_outside_chosen_position_retries_then_keeps_verdict(self):
        bad=answer('FAIL',failed_members=['n1','n2'],severity=self.sev(position='mid',deduction=0.70))
        result,calls=self.run_one([bad,answer('FAIL',failed_members=['n1','n2'],severity=self.sev())])
        self.assertEqual(len(calls),2);self.assertEqual(result['inline_severity']['deduction'],0.62)
        result,calls=self.run_one([bad,bad])
        self.assertEqual(len(calls),2);self.assertEqual(result['verdict'],'FAIL')
        self.assertNotIn('inline_severity',result);self.assertEqual(result['inline_severity_error'],'SEVERITY_OUTSIDE_POSITION')

    def test_pass_needs_null_severity(self):
        none={'level':'none','position':'none','deduction':0,'reason':''}
        result,calls=self.run_one([answer('PASS',severity=none)])
        self.assertEqual((len(calls),result['verdict']),(1,'PASS'));self.assertNotIn('inline_severity',result)
        self.assertEqual(light.severity_problem({'severity':none},'FAIL',{}),'SEVERITY_LEVEL')
        prompt=light.active_prompt({'light_inline_severity':light.INLINE_SCALE})[0]
        self.assertNotIn('Return JSON only',prompt);self.assertEqual(prompt.count('第二步'),1)
        self.assertEqual(light.severity_problem({'severity':self.sev()},'PASS',{}),'SEVERITY_WITHOUT_FAIL')
        self.assertEqual(light.severity_problem({'severity':self.sev(deduction=0.625)},'FAIL',{}),'SEVERITY_VALUE')

    def test_severity_only_task_keeps_program_fail(self):
        result,calls=self.run_one([answer('FAIL',failed_members=['n1','n2'],severity=self.sev('severe','low',1.3))],fixed=True)
        self.assertEqual(result['inline_severity']['deduction'],1.3)
        self.assertIn('"fixed_verdict":"FAIL"',calls[0].replace(' ',''))
        result,calls=self.run_one([answer('PASS',severity=None)]*2,fixed=True)
        self.assertEqual(len(calls),2);self.assertEqual(result['verdict'],'UNRESOLVED')

    def test_merge_takes_most_severe_part(self):
        parts=[{'raw_verdict':'FAIL','inline_severity':{'deduction':0.3,'level':'light'}},
               {'raw_verdict':'FAIL','inline_severity':{'deduction':1.1,'level':'medium'}},{'raw_verdict':'PASS'}]
        self.assertEqual(light.merge_inline(parts)['deduction'],1.1)
        self.assertIsNone(light.merge_inline(parts+[{'raw_verdict':'FAIL'}]))

    def test_formal_stage_uses_inline_grade_and_calls_only_for_the_rest(self):
        from scripts.eval_rules_generation.runtime.severity import grade
        compiled={'requirements':[{'id':'R','conditions':[{'id':'C1','source_check':'标题完整显示'},{'id':'C2','source_check':'按钮可见'}]}]}
        g={'status':'SCORED','level':'medium','band_position':'mid','deduction':0.95,'reason':'x',
           'deduction_scale':light.INLINE_SCALE,'severity_source':'inline_judge'}
        rows=[{'evidence_id':'R.C1','requirement_id':'R','verdict':'FAIL','judge_result':{'verdict':'FAIL','reason':'clip','failed_members':[],'inline_severity':g}},
              {'evidence_id':'R.C2','requirement_id':'R','verdict':'FAIL','judge_result':{'verdict':'FAIL','reason':'hidden','failed_members':[]}}]
        calls=[]
        def client(prompt,images):
            calls.append(prompt)
            a={'evidence_id':'R.C2','status':'SCORED','deduction':1.4,'level':'severe','reason':'不可见','evidence_refs':['judge_reason']}
            return {'model':'judge','content':json.dumps({'answers':{'R.C2':a}})}
        cfg={'judge_protocol':light.PROTOCOL,'model':'judge','severity_scale':severity.CONTINUOUS_SCALE,'light_inline_severity':light.INLINE_SCALE}
        with tempfile.TemporaryDirectory() as d:
            bundle=grade(compiled,rows,None,None,cfg,Path(d)/'out',call=client)
            saved=json.loads((Path(d)/'out'/'severity_results.json').read_text(encoding='utf-8'))
        self.assertEqual({r['evidence_id'] for r in saved['results']},{'R.C1','R.C2'})
        self.assertEqual(len(calls),1);self.assertEqual(bundle['inline_graded'],['R.C1'])
        by={r['evidence_id']:r for r in bundle['results']}
        self.assertEqual((by['R.C1']['deduction'],by['R.C2']['deduction'],bundle['status']),(0.95,1.4,'COMPLETE'))


if __name__=='__main__':unittest.main()
