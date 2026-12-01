import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('selected_inventory',ROOT/'research/rich_personas/methods/broad48_selected_trait_inventory.py')
v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)

class InventoryTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.run=Path(self.tmp.name)
  self.rows=[{'id':'p','base':{'name':'P'}},{'id':'pending','base':{'name':'Pending'}}]
  self.anchors=[]
  for ident,p,floor,basis in [('boundary',.1,0,'source_eligible_marginal'),('common',.10001,0,'source_eligible_marginal'),('unknown',None,.72,'unknown'),('identity',.021,0,'source_sex_conditional'),('prior',.025,0,'evidence_informed_approximate_model_prior')]:
   self.anchors.append({'id':ident,'anchor_ids':[ident],'selected':True,'value':'yes','content':'Description '+ident,'origin':'model_prior_assignment' if ident=='prior' else 'empirical_assignment','prevalence':{'probability':p,'basis':basis,'source_ids':['s'],'event':ident,'population':{'minimum_age':16},'reference_period':'past year'},'salience':{'floor':floor}})
  self.profile={'id':'p','selected_components':[{'id':a['id']} for a in self.anchors], 'life_record':{'details':[{'text':'No keyword identity here','anchor_ids':['boundary']}],'major_attributes':[]}, 'narrative_selection':{'anchors':{'selected':self.anchors,'candidates':copy.deepcopy(self.anchors)}}}
  self.write('sampled.json',self.rows);self.write('manifest.json',{'n':2,'sample_sha256':v.digest(self.rows)});self.write('profiles/p.json',self.profile)
 def write(self,name,value):
  p=self.run/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(value))
 def test_boundary_known_scope_and_unknown_are_separate_without_textmatching(self):
  before=(self.run/'profiles/p.json').read_bytes();o=v.inventory(self.run);p=o['people'][0]
  self.assertEqual([a['anchor_id'] for a in p['selected_low_prevalence']],['boundary','identity','prior'])
  self.assertEqual([a['anchor_id'] for a in p['selected_high_salience_unknown_prevalence']],['unknown'])
  self.assertEqual(p['selected_low_prevalence'][0]['direct_life_detail_pointers'],['/life_record/details/0'])
  self.assertTrue(all(a['trace_status']=='unreviewed' for a in p['selected_low_prevalence']))
  self.assertEqual(o['counts']['profiles_available'],1);self.assertEqual(len(o['people']),2)
  self.assertEqual(before,(self.run/'profiles/p.json').read_bytes())
 def test_invalid_probability_and_undeclared_adapter_fail_closed(self):
  for probability,basis in [(False,'source_eligible_marginal'),(.01,'new_unknown_adapter')]:
   with self.subTest(probability=probability,basis=basis):
    p=copy.deepcopy(self.profile)
    for group in ('selected','candidates'):p['narrative_selection']['anchors'][group][0]['prevalence'].update(probability=probability,basis=basis)
    self.write('profiles/p.json',p)
    with self.assertRaises(ValueError):v.inventory(self.run)
 def test_selected_record_must_equal_saved_candidate(self):
  self.profile['narrative_selection']['anchors']['selected'][0]['content']='changed';self.write('profiles/p.json',self.profile)
  with self.assertRaisesRegex(ValueError,'differs from saved candidate'):v.inventory(self.run)

if __name__=='__main__':unittest.main()
