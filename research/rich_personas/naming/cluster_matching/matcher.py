"""Names-only cluster/family matcher; positive support and fixed source marginals.

No biography, persona stages, inference endpoint or export is involved.
"""
import argparse,collections,hashlib,json,random,sys,unicodedata
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT/'src'))
from rich_name_dependencies import DependentNameSampler
from rich_name_evidence import stable_id
HERE=Path(__file__).parent;OLD=HERE.parent/'evidence_v2';OUT=ROOT/'reports/name-cluster-matching-2026-11-30'
class Matcher:
 def __init__(self,refined=True):
  self.base=DependentNameSampler();self.refined=refined
  self.link=json.loads((HERE/('refined-pair-link-model.json' if refined else 'pair-link-model.json')).read_text());self.level=self.link['selected']['level'];self.weight=self.link['selected']['weight']
  if self.link.get('link_rule')!='multiplicative_refinement':raise ValueError('Unsupported pairing rule')
  self.ids={v:i for i,v in enumerate(json.loads((OLD/'embedding-ids.json').read_text()))};path=HERE/f'refined-clusters-{self.level}.npz' if refined else OLD/f'clusters-{self.level}.npz'
  arrays=np.load(path);self.clusters=arrays['indices'];self.strengths=arrays['strengths'];self.kernel=np.array(self.link['fits'][str(self.level)]['kernel']);self.support=self.link['fits'][str(self.level)]['example_counts'];self.cache={}
 def descriptor(self,role,name):
  label,provenance=self.base.label('G' if role=='given' else 'S',name);i=self.ids.get(stable_id(role,name))
  return {'original':name,'role':role,'legacy_family':label,'legacy_evidence':provenance,'cluster':int(self.clusters[i,0]) if i is not None else None,'overlapping_clusters':[{'id':int(k),'relative_strength':float(v)} for k,v in zip(self.clusters[i],self.strengths[i])] if i is not None else [],'strengths_are_confidence':False,'personal_ethnicity':None,'generation_eligible':i is not None}
 def fitted(self,sex='1',year=1990):
  key=(sex,year)
  if key in self.cache:return self.cache[key]
  original=self.base.fitted(sex,year,None);tables=self.base.given_tables(sex,year)
  gp={n:original['given_marginal'][i]*w/t.total for i,g in enumerate(original['given_groups']) for t in (tables[g],) for n,w in t.weights.items()}
  sp={n:original['surname_marginal'][i]*w/t.total for i,g in enumerate(original['surname_groups']) for t in (self.base.surname_tables[g],) for n,w in t.weights.items()}
  def groups(role,weights):
   out=collections.defaultdict(dict)
   for name,w in weights.items():
    d=self.descriptor(role,name);out[(d['legacy_family'],d['cluster'])][name]=w
   keys=sorted(out);mass=np.array([sum(out[k].values()) for k in keys]);mass/=mass.sum()
   return keys,mass,[out[k] for k in keys]
  gs,p,gn=groups('given',gp);ss,q,sn=groups('family',sp)
  legacy=np.array([[self.base.affinity(g[0],s[0]) for s in ss] for g in gs]);cluster=np.array([[self.kernel[g[1],s[1]] for s in ss] for g in gs])
  legacy/=np.maximum(legacy@q,1e-20)[:,None];cluster/=np.maximum(cluster@q,1e-20)[:,None]
  k=legacy*((1-self.weight)+self.weight*cluster)
  # Association strength is an explicit design parameter, not model confidence.
  r=np.array([0. if g[0]=='INT' else .95 if g[0]!='UNKNOWN' else .35 if sum(self.support[g[1]])>=3 else 0. for g in gs]);s=np.array([0. if g[0]=='INT' else .95 if g[0]!='UNKNOWN' else .35 if sum(row[g[1]] for row in self.support)>=3 else 0. for g in ss])
  a=float(p@r);b=float(q@s);ii=np.flatnonzero(r);jj=np.flatnonzero(s);row=p[ii]*r[ii]/a;col=q[jj]*s[jj]/b;h=k[np.ix_(ii,jj)].copy();h/=h.sum()
  for iteration in range(5000):
   h*= (row/h.sum(1))[:,None];h*= (col/h.sum(0))[None,:]
   err=max(float(np.abs(h.sum(1)-row).max()),float(np.abs(h.sum(0)-col).max()))
   if err<1e-11:break
  else:raise ValueError('Pairing fit did not converge')
  joint=np.outer(p,q)-np.outer(p*r,q*s);joint[np.ix_(ii,jj)]+=a*b*h
  assert np.all(joint>0) and np.max(np.abs(joint.sum(1)-p))<1e-9 and np.max(np.abs(joint.sum(0)-q))<1e-9
  self.cache[key]={'given_groups':gs,'family_groups':ss,'given_names':gn,'family_names':sn,'p':p,'q':q,'joint':joint,'given_index':{n:i for i,t in enumerate(gn) for n in t},'family_index':{n:i for i,t in enumerate(sn) for n in t},'r':r,'s':s,'iterations':iteration+1,'marginal_error':max(float(np.abs(joint.sum(1)-p).max()),float(np.abs(joint.sum(0)-q).max()))}
  return self.cache[key]
 def conditional(self,given,family,sex='1',year=1990):
  f=self.fitted(sex,year)
  if family not in f['family_index']:return {'given':given,'family':family,'generation_eligible':False,'reason':'Exact surname spelling is outside this source vocabulary; no silent transliteration or admission.'}
  j=f['family_index'][family];within=f['family_names'][j][family]/sum(f['family_names'][j].values());baseline=float(f['q'][j]*within)
  if given not in f['given_index']:probability=baseline;reason='unseen_given_exact_baseline'
  else:
   i=f['given_index'][given];probability=float(f['joint'][i,j]/f['p'][i]*within);reason='joint_cluster_family_coupling' if f['r'][i] else 'unresolved_exact_baseline'
  return {'given':given,'family':family,'generation_eligible':given in f['given_index'],'conditional_surname_probability':probability,'baseline_surname_probability':baseline,'ratio_to_baseline':probability/baseline,'route':reason,'given_evidence':self.descriptor('given',given),'family_evidence':self.descriptor('family',family),'independent_cultural_validation':False}
 def sample(self,n=100,seed=301193,sex='1',year=1990):
  f=self.fitted(sex,year);rng=random.Random(seed);out=[]
  for _ in range(n):
   i=rng.choices(range(len(f['p'])),weights=f['p'])[0];g=rng.choices(list(f['given_names'][i]),weights=list(f['given_names'][i].values()))[0]
   j=rng.choices(range(len(f['q'])),weights=f['joint'][i]/f['p'][i])[0];s=rng.choices(list(f['family_names'][j]),weights=list(f['family_names'][j].values()))[0]
   out.append(self.conditional(g,s,sex,year))
  return out

def main():
 p=argparse.ArgumentParser();p.add_argument('--given');p.add_argument('--family');p.add_argument('--sample',type=int,default=0);p.add_argument('--seed',type=int,default=301193);p.add_argument('--output',type=Path);args=p.parse_args();m=Matcher()
 result=m.sample(args.sample,args.seed) if args.sample else m.conditional(args.given or 'Muhammed',args.family or 'Nguyen')
 text=json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
 if args.output:args.output.write_text(text)
 else:print(text)
if __name__=='__main__':main()
