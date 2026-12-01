"""Audit the complete vocabulary, exact marginals, sampler and source replay."""
import copy,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT/'src'))
from rich_name_evidence_sampler import EvidenceNameSampler,reconstruct,validate_row,KEY
from rich_name_dependencies import lock_country
from rich_pipeline import sample_rich,RELIGIOUS_PRACTICE_RECIPE,source_code_hashes,generation_contract,write_json
from rich_run_inputs import freeze_hashes
from independent_eval import evaluate
OUT=ROOT/'reports/name-evidence-2026-11-30'
SEED=20261130192

def stripped(v):
 if isinstance(v,dict):return {k:stripped(x) for k,x in v.items() if k!='fixed_record_sha256'}
 if isinstance(v,list):return [stripped(x) for x in v]
 return v

def main():
 model=EvidenceNameSampler();strata=[]
 for sex in ['1','2']:
  for year in [1925,1950,1975,2000,2025]:
   for country in [None,'Irak','Vietnam']:
    f=model.fitted(sex,year,country);columns={s:0. for s in f['sm']};unknown=0
    for g,p in f['gm'].items():
     q=model.surname_group_probabilities(f,g)
     assert abs(sum(q.values())-1)<1e-9 and all(v>0 for v in q.values())
     if f['gr'][g]==0:assert q==f['sm'];unknown+=1
     for s,v in q.items():columns[s]+=p*v
    error=max(abs(columns[s]-p) for s,p in f['sm'].items());assert error<1e-9
    strata.append({'sex':sex,'birth_year':year,'country':country,'maximum_marginal_error':error,'unresolved_groups_exact_baseline':unknown})
 # 64 full recipe draws and identical statistical controls, no selection.
 rows,registry=sample_rich(64,SEED,recipe=RELIGIOUS_PRACTICE_RECIPE,name_model='evidence')
 old,_=sample_rich(64,SEED,recipe=RELIGIOUS_PRACTICE_RECIPE,name_model='independent')
 comparisons=[]
 for row,prior in zip(rows,old):
  comp=copy.deepcopy(prior['components']);lock_country(comp['assignments'])
  assert stripped(row['components'])==stripped(comp)
  for key in prior['base'].keys()-{'name','first_name','last_name','grounded_dossier'}:assert row['base'][key]==prior['base'][key]
  validate_row(row,{'base':row['base'],'selected_components':row['components']['assignments']},model)
  comparisons.append({'index':row['index'],'id':row['id'],'before':prior['base']['name'],'after':row['base']['name'],
      'given_status':row['base']['naming_receipt']['given_evidence']['status'],'family_status':row['base']['naming_receipt']['family_evidence']['status'],
      'pairing':row['base']['naming_receipt']['pairing']})
 out=OUT/'replay';out.mkdir(exist_ok=True)
 manifest={'name_model':'evidence','generation_contract':generation_contract(recipe=RELIGIOUS_PRACTICE_RECIPE,name_model='evidence'),
           'source_code_hashes':source_code_hashes(),'source_input_hashes':registry['input_hashes']}
 freeze_hashes(ROOT,out/'source_inputs',manifest['source_input_hashes'])
 # Base reconstruction also requires the ordinary grounded source registry.
 base_manifest=json.loads((ROOT/'data/grounded_sources/manifest.json').read_text())
 freeze_hashes(ROOT,out/'source_inputs',base_manifest['files'])
 freeze_hashes(ROOT,out/'source_inputs',{'data/grounded_sources/manifest.json':__import__('hashlib').sha256((ROOT/'data/grounded_sources/manifest.json').read_bytes()).hexdigest()})
 freeze_hashes(ROOT,out/'code_snapshot',manifest['source_code_hashes'])
 restored=reconstruct(out,manifest,registry);validate_row(rows[0],{'base':rows[0]['base'],'selected_components':rows[0]['components']['assignments']},restored)
 write_json(out/'manifest.json',manifest);write_json(out/'registry.json',registry);write_json(out/'sampled.json',rows)
 inputs=['محمد','Nguyễn','李 小龍','Anne-Marie de la Cruz','Sukarno','कुमार','김','𐐷','']
 unseen=[model.inspect(n,'unknown') for n in inputs]
 assert all(x['status']=='unresolved' and x['fallback']=='exact_contextual_baseline' for x in unseen)
 independent=evaluate(model.inventory.evidence['independent_evaluation'],model.inventory.evidence['sources'],{},set())
 result={'processing_coverage':1.,'source_vocabulary_records':len(model.inventory.vocabulary),'strata':strata,
         'matched_full_records':64,'non_name_draws_preserved':True,'exact_source_replay':True,'independent_evaluation':independent,
         'candidate_encoder_activated':False,'population_validated':False,'engineering_checks_passed':True,
         'note':'Unresolved outcomes are valid processing, not successful cultural classification.'}
 write_json(OUT/'runtime-audit.json',result);write_json(OUT/'first64.json',comparisons);write_json(OUT/'complete-persona-trace.json',rows[0]);write_json(OUT/'unseen-fallbacks.json',unseen)
 print(json.dumps({k:v for k,v in result.items() if k!='strata'}))

if __name__=='__main__':main()
