import unittest,copy
from scripts.eval_rules_generation.runtime.coverage_policy import attach_coverage_policy
class CoverageDeclarations(unittest.TestCase):
 def fixture(self):
  return {'resolution':{'a':{},'b':{}}},{'case_id':'c','conditions':[{'evidence_id':'E.C1','source_check':'exact frozen condition','targets':['a','b']}]},{'case_id':'c','coverage_policy_by_evidence':{'E.C1':{'source_condition':'exact frozen condition','same_view_target_sets':[['a','b']],'rationale':'The two declared participants must be visible together.'}}}
 def call(self,env,plan,config):return attach_coverage_policy(env,plan,'E.C1',config)
 def test_exact_policy_preserved(self):
  e,p,c=self.fixture();r=self.call(e,p,c);self.assertEqual(r['coverage_policy'],{'same_view_target_sets':[['a','b']]});self.assertEqual(r['coverage_policy_declaration'],c['coverage_policy_by_evidence']['E.C1'])
 def test_explicit_independent_facts(self):
  e,p,c=self.fixture();c['coverage_policy_by_evidence']['E.C1'].update(same_view_target_sets=[],rationale='Only separate font/color facts are checked; no inter-object relation.');self.assertEqual(self.call(e,p,c)['coverage_policy']['same_view_target_sets'],[])
 def test_missing_policy_does_not_default(self):
  e,p,c=self.fixture();c.pop('coverage_policy_by_evidence');self.assertNotIn('coverage_policy',self.call(e,p,c))
 def test_invalid_declarations(self):
  for field,value in [('source_condition','stale'),('rationale',''),('same_view_target_sets',[['missing']]),('same_view_target_sets',[[]]),('same_view_target_sets',[['a','a']]),('same_view_target_sets',[['a','b'],['b','a']]),('same_view_target_sets','all')]:
   e,p,c=self.fixture();c['coverage_policy_by_evidence']['E.C1'][field]=value
   with self.subTest(field=field,value=value),self.assertRaises(ValueError):self.call(e,p,c)
 def test_unknown_evidence_or_case(self):
  for mode in ['case','evidence']:
   e,p,c=self.fixture()
   if mode=='case':c['case_id']='wrong'
   else:c['coverage_policy_by_evidence']['wrong']=c['coverage_policy_by_evidence'].pop('E.C1')
   with self.assertRaises(ValueError):self.call(e,p,c)
 def test_roles_conflict(self):
  e,p,c=self.fixture();c['target_roles_by_evidence']={'E.C1':{}}
  with self.assertRaises(ValueError):self.call(e,p,c)
 def test_existing_policy_must_agree(self):
  e,p,c=self.fixture();self.call(e,p,c);self.call(e,p,c)
  e['coverage_policy']={'same_view_target_sets':[]}
  with self.assertRaises(ValueError):self.call(e,p,c)
  e,p,c=self.fixture();e['coverage_policy_declaration']={'rationale':'other'}
  with self.assertRaises(ValueError):self.call(e,p,c)
 def test_absent_actual_subject(self):
  e,p,c=self.fixture();e['resolution'].pop('b')
  with self.assertRaises(ValueError):self.call(e,p,c)
if __name__=='__main__':unittest.main()
