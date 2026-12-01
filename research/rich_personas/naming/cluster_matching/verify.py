"""Names-only frequency, fallback, determinism and pairing checks."""
import json,sys,hashlib
from pathlib import Path
import numpy as np
from matcher import Matcher,HERE,OLD,OUT
m=Matcher();contexts=[]
for sex in ['1','2']:
 for year in [1940,1990,2020]:
  f=m.fitted(sex,year)
  assert all(f['joint'][i].sum()>0 for i in range(len(f['p'])))
  unknown=np.where(f['r']==0)[0]
  for i in unknown:assert np.allclose(f['joint'][i]/f['p'][i],f['q'],rtol=0,atol=1e-14)
  assert set(f['given_index'])==set(m.base.stock[sex]);assert set(f['family_index'])==set(m.base.surnames)
  contexts.append({'sex':sex,'year':year,'given_names':len(f['given_index']),'family_names':len(f['family_index']),'marginal_error':f['marginal_error'],'unresolved_groups_exact_baseline':len(unknown),'every_name_positive_support':True})
examples=[m.conditional(g,s) for g,s in [('Muhammed','Nguyen'),('Muhammed','Hassan'),('Mikko','Korhonen'),('Minh','Nguyen'),('Jing','Wang'),('Kim','Nguyen'),('Unknown 𐐷','Nguyen'),('Muhammed','Nguyễn')]]
assert examples[0]['ratio_to_baseline']<1 and examples[1]['ratio_to_baseline']>1
assert abs(examples[5]['ratio_to_baseline']-1)<1e-14
assert examples[-2]['ratio_to_baseline']==1 and examples[-1]['generation_eligible'] is False
first=m.sample(100);assert first==m.sample(100)
f=m.fitted();rng=np.random.default_rng(301193);draws=rng.choice(f['joint'].size,10000,p=f['joint'].ravel());counts=np.bincount(draws,minlength=f['joint'].size).reshape(f['joint'].shape)
for i,j in zip(*np.where(10000*f['joint']>=20)):
 expected=10000*f['joint'][i,j];sd=np.sqrt(expected*(1-f['joint'][i,j]));assert abs(counts[i,j]-expected)<7*sd+1
for p in ['refined-embeddings.npy']:
 a=np.load(HERE/p,mmap_mode='r');assert a.shape==(122876,64) and np.isfinite(a).all()
files=['matcher.py','pair_benchmark.py','pair-panel.json','refined-pair-link-model.json','refined-clusters-24.npz','refined-clusters-96.npz','refined-byte-encoder.pt','refined-embeddings.npy','references.json','training.json']
result={'passed':True,'scope':'name matching only','contexts':contexts,'monte_carlo_draws':10000,'deterministic_name_samples':100,'example_pairs':examples,'model_files_sha256':{n:hashlib.sha256((HERE/n).read_bytes()).hexdigest() for n in files},'independent_cultural_accuracy':None,'production_persona_pipeline_modified':False,'note':'Exact frequency preservation and exploratory dictionary-association improvement; not population or universal cultural validation.'}
for name,data in [('verification.json',result),('pair-examples.json',examples),('first100-names.json',first)]: (OUT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
print(json.dumps({'passed':True,'contexts':len(contexts),'max_error':max(c['marginal_error'] for c in contexts),'pairs':[{k:v for k,v in x.items() if k in ['given','family','ratio_to_baseline','route']} for x in examples]}))
