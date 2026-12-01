import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('editorial_verifier',ROOT/'research/rich_personas/methods/verify_broad48_editorial.py')
v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)

class EditorialVerifierTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
  self.root=Path(self.temp.name).resolve();self.run=self.root/'run';self.run.mkdir()
  self.addCleanup(patch.stopall);patch.object(v,'ROOT',self.root).start()
  self.write('manifest.json',{'n':1});self.write('sampled.json',[{'id':'p'}])
  self.profile={'id':'p','texts':{k:'En exakt mening.' for k in v.FIELD_MAP.values()},**{k:['Exakt lista'] for k in v.LIST_MAP.values()}}
  self.write('profiles/p.json',self.profile)
  self.write('prose.attempt1.json',{'receipt':{'request':{'messages':[{}, {'content':json.dumps({'fact':False,'zero':0,'a/b':{'~':None}})}]}}})
  self.review={'id':'p','name':'P','reviewer_slice':1,'status':'complete','profile_sha256':self.sha('profiles/p.json'),
    'source_bindings':{'profile':{'path':'profiles/p.json','sha256':self.sha('profiles/p.json')},'writer_payload':{'path':'prose.attempt1.json','sha256':self.sha('prose.attempt1.json'),'decode':v.DECODE}},
    'coverage':{'fields_read':list(v.FIELD_MAP.values()),'lists_read':list(v.LIST_MAP.values())},
    'findings':[{'classification':'observation','field':'persona','comment':'Test','references':[{'binding':'profile','json_pointer':'/texts/persona','quote':'exakt mening'},{'binding':'writer_payload','json_pointer':'/fact','value':False},{'binding':'writer_payload','json_pointer':'/a~1b/~0','value':None}]}]}
  self.write_review()
 def write(self,name,value):
  p=self.run/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(value))
 def sha(self,name):return hashlib.sha256((self.run/name).read_bytes()).hexdigest()
 def write_review(self):self.write('editorial_reviews/slice1/p.json',self.review)
 def test_alias_decode_exact_values_and_declared_coverage(self):
  out=v.verify_readings(self.run)
  self.assertTrue(out['evidence_integrity_passed']);self.assertFalse(out['cohort_accepted'])
  self.assertEqual(out['verification_counts']['references'],3)
  self.assertEqual(out['cases'][0]['findings'][0]['kind'],'observation')
 def test_false_does_not_match_zero(self):
  self.review['findings'][0]['references'][1]['value']=0;self.write_review()
  with self.assertRaisesRegex(ValueError,'typed value mismatch'):v.verify_readings(self.run)
 def test_wrong_quote_or_unbound_alias_is_rejected(self):
  r=self.review['findings'][0]['references'][0];r['quote']='hittad på';self.write_review()
  with self.assertRaisesRegex(ValueError,'quote mismatch'):v.verify_readings(self.run)
  r['quote']='exakt mening';r['binding']='unknown';self.write_review()
  with self.assertRaisesRegex(ValueError,'Unbound'):v.verify_readings(self.run)
 def test_hash_and_unsupported_decode_are_rejected(self):
  self.review['source_bindings']['writer_payload']['sha256']='bad';self.write_review()
  with self.assertRaisesRegex(ValueError,'hash mismatch'):v.verify_readings(self.run)
  self.review['source_bindings']['writer_payload']['sha256']=self.sha('prose.attempt1.json')
  self.review['source_bindings']['writer_payload']['decode']='eval(anything)';self.write_review()
  with self.assertRaisesRegex(ValueError,'Unsupported'):v.verify_readings(self.run)
 def test_explicit_external_source_path_is_bound_and_checked(self):
  path=self.root/'evidence.json';path.write_text(json.dumps({'pages':['Exact source definition.']}))
  self.review['external_source_bindings']={'evidence.json':hashlib.sha256(path.read_bytes()).hexdigest()}
  self.review['external_source_evidence']=[{'path':'evidence.json','json_pointer':'/pages/0','quote':'source definition'}]
  self.write_review();out=v.verify_readings(self.run)
  self.assertEqual(out['verification_counts']['references'],4)
  self.review['external_source_evidence'][0]['quote']='invented';self.write_review()
  with self.assertRaisesRegex(ValueError,'quote mismatch'):v.verify_readings(self.run)

if __name__=='__main__':unittest.main()
