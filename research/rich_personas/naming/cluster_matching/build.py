"""Anchor spelling clusters to external name-reference lists; keep evidence semantics."""
import ast,collections,hashlib,json,math,sys,unicodedata
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT/'src'))
from rich_name_evidence import stable_id
from rich_name_dependencies import DependentNameSampler
HERE=Path(__file__).parent;OLD=HERE.parent/'evidence_v2';OUT=ROOT/'reports/name-cluster-matching-2026-11-30';OUT.mkdir(exist_ok=True)
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def norm(s):return unicodedata.normalize('NFC',s).casefold()
def group(s):return ''.join(c for c in unicodedata.normalize('NFKD',s).casefold() if c.isalnum())
def literal(n):
 if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='OrderedDict':return dict(ast.literal_eval(n.args[0]))
 return ast.literal_eval(n)
def extract(path):
 out={'given':set(),'family':set()};variants=[];skipped=[]
 tree=ast.parse(path.read_text())
 for cls in tree.body:
  if not isinstance(cls,ast.ClassDef) or cls.name!='Provider':continue
  for node in cls.body:
   if isinstance(node,ast.Assign):names=[n.id for n in node.targets if isinstance(n,ast.Name)];value=node.value
   elif isinstance(node,ast.AnnAssign) and isinstance(node.target,ast.Name):names=[node.target.id];value=node.value
   else:continue
   for name in names:
    role='given' if name.startswith(('first_names','first_romanized_names','first_name_')) else 'family' if name.startswith(('last_names','last_romanized_names','last_name_pairs','unisex_last_names','male_last_names')) else None
    if role is None:continue
    try:items=literal(value)
    except (ValueError,TypeError,SyntaxError):skipped.append(name);continue
    if name.endswith('_pairs'):
     for row in items:
      if len(row)>=3:
       out[role].update([row[0],row[2]]);variants.append((row[0],row[2],role))
    elif isinstance(items,(tuple,list,dict)):
     out[role].update(x for x in items if isinstance(x,str) and x.strip())
 return out,variants,skipped

def main():
 upstream=json.loads((HERE/'sources/upstream.json').read_text());refs={};sources={};variants=[]
 for path in sorted((HERE/'sources').glob('*.py')):
  loc=path.stem;names,links,skipped=extract(path);sources[loc]={'url':upstream['repository']+'/blob/'+upstream['revision']+'/faker/providers/person/'+loc+'/__init__.py','sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'counts':{k:len(v) for k,v in names.items()},'skipped_derived_fields':skipped,'meaning':'Names listed by a software locale provider; overlapping usage evidence, not exclusive cultural or ethnic labels'}
  for role,values in names.items():
   for name in sorted(values):
    ident=role+'|'+norm(name);row=refs.setdefault(ident,{'originals':[],'role':role,'locales':[],'group':group(name)})
    if name not in row['originals']:row['originals'].append(name)
    row['locales'].append(loc)
  variants += links
 # Explicit source-linked Japanese native/romanized variants share a split.
 parent={}
 def find(x):
  parent.setdefault(x,x)
  if parent[x]!=x:parent[x]=find(parent[x])
  return parent[x]
 for a,b,role in variants:
  x,y=find(group(a)),find(group(b));parent[max(x,y)]=min(x,y)
 for r in refs.values():r['group']=find(r['group']);r['locales']=sorted(set(r['locales']))
 oldtrain={find(group(r['original'])) for r in json.loads((OLD/'training-index.json').read_text())}
 for r in refs.values():
  h=int(hashlib.sha256(r['group'].encode()).hexdigest()[:8],16)%100
  r['split']='train' if r['group'] in oldtrain or h<60 else 'calibration' if h<80 else 'test'
 ids=json.loads((OLD/'embedding-ids.json').read_text());index={v:i for i,v in enumerate(ids)}
 base=DependentNameSampler();vocab=[('given',n) for n in sorted(set().union(*[set(v) for v in base.stock.values()]))]+[('family',n) for n in sorted(base.surnames)]
 lookup={role+'|'+norm(name):index[stable_id(role,name)] for role,name in vocab}
 levels={level:{'indices':np.load(OLD/f'clusters-{level}.npz')['indices']} for level in (24,96)}
 cluster_rows=[];models={}
 for level,c in levels.items():
  counts=collections.defaultdict(collections.Counter);nobs=collections.Counter();cal=collections.defaultdict(list);test=collections.defaultdict(list)
  for key,r in refs.items():
   if key not in lookup:continue
   cluster=int(c['indices'][lookup[key],0]);k=r['role']+'|'+str(cluster)
   if r['split']=='train':
    nobs[k]+=1
    for loc in r['locales']:counts[k][loc]+=1/len(r['locales'])
  for key,r in refs.items():
   if key not in lookup or r['split']=='train':continue
   k=r['role']+'|'+str(int(c['indices'][lookup[key],0]));guess=counts[k].most_common(1)
   correct=bool(guess and guess[0][0] in r['locales'])
   (cal if r['split']=='calibration' else test)[k].append({'name':r['originals'][0],'correct':correct,'locales':r['locales']})
  for role in ('given','family'):
   for cluster in range(level):
    k=role+'|'+str(cluster);counter=counts[k];total=sum(counter.values());members={loc:v/total for loc,v in counter.items()} if total else {}
    cs=cal[k];ts=test[k];n=len(cs);acc=sum(x['correct'] for x in cs)/n if n else None
    if n:
     z=1.96;den=1+z*z/n;lower=(acc+z*z/(2*n)-z*math.sqrt(acc*(1-acc)/n+z*z/(4*n*n)))/den
    else:lower=0.
    accepted=n>=20 and lower>=.8 and nobs[k]>=30
    item={'level':level,'role':role,'cluster':cluster,'training_reference_names':nobs[k],'memberships':members,'calibration_n':n,'calibration_agreement':acc,'calibration_wilson_lower95':lower,'accepted_for_reference_prediction':accepted,'test_n':len(ts),'test_agreement':sum(x['correct'] for x in ts)/len(ts) if ts else None,'calibration_errors':[x for x in cs if not x['correct']][:8],'test_errors':[x for x in ts if not x['correct']][:8],'meaning':'Source-list agreement, not independently reviewed cultural accuracy'}
    models[str(level)+'|'+k]=item;cluster_rows.append(item)
 # Test is reported after thresholds were fixed; no threshold choice from test results.
 metrics={}
 for level in (24,96):
  rows=[r for r in cluster_rows if r['level']==level];n=sum(r['test_n'] for r in rows);a=[r for r in rows if r['accepted_for_reference_prediction']];an=sum(r['test_n'] for r in a)
  metrics[str(level)]={'test_n':n,'all_test_agreement':sum((r['test_agreement'] or 0)*r['test_n'] for r in rows)/n,'accepted_clusters':len(a),'accepted_test_n':an,'accepted_coverage':an/n,'accepted_test_agreement':sum((r['test_agreement'] or 0)*r['test_n'] for r in a)/an if an else None}
 # Frozen direct reference evidence and predictions for every installed name.
 decisions={};status=collections.Counter()
 for role,name in vocab:
  key=role+'|'+norm(name);i=index[stable_id(role,name)];direct=refs.get(key)
  if direct:
   members={loc:1/len(direct['locales']) for loc in direct['locales']};r={'status':'exact_reference_list','memberships':members,'influence':.85,'source_ids':direct['locales'],'confidence':None,'original':name,'role':role}
  else:
   options=[models[str(level)+'|'+role+'|'+str(int(levels[level]['indices'][i,0]))] for level in (24,96)]
   usable=[v for v in options if v['accepted_for_reference_prediction']]
   if usable:
    chosen=max(usable,key=lambda x:(x['calibration_wilson_lower95'],x['level']))
    r={'status':'calibration_gated_cluster','memberships':chosen['memberships'],'influence':.5,'cluster':{k:chosen[k] for k in ['level','cluster','calibration_n','calibration_agreement','calibration_wilson_lower95']},'confidence':None,'original':name,'role':role}
   else:r={'status':'unresolved','memberships':{},'influence':0.,'confidence':None,'original':name,'role':role}
  decisions[key]=r;status[r['status']]+=1
 write(HERE/'references.json',{'sources':sources,'records':refs,'documented_variants':variants,'revision':upstream['revision'],'limitations':['Locale membership is usage evidence, not ethnic identity or exclusive origin.','National lists include migrants, borrowed names and shared names.','Catalog omission is not proof of incompatibility.','Faker may contain errors and has uneven coverage.','This is a held-out reference-list benchmark, not an independent cultural review.']})
 write(HERE/'cluster-model.json',models);write(HERE/'decisions.json',decisions);write(OUT/'clusters.json',cluster_rows)
 result={'reference_records':len(refs),'providers':len(sources),'source_vocabulary_records':len(vocab),'normalized_decision_keys':len(decisions),'decisions':dict(status),'references_matching_vocabulary':sum(k in lookup for k in refs),'split_counts':dict(collections.Counter(r['split'] for r in refs.values())),'cluster_benchmark':metrics,'gate_predeclared':{'minimum_calibration_n':20,'minimum_training_n':30,'wilson_lower95':.8},'old_embedding_training_groups_excluded_from_evaluation':True,'independent_cultural_accuracy':None,'claim':'External reference-list association benchmark; not ethnicity classification or observed first-surname pair rates'}
 write(OUT/'benchmark.json',result);print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':main()
