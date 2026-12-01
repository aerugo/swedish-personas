"""Full-vocabulary experiment; weak-label agreement is not cultural accuracy."""
import os
os.environ.setdefault('TOKENIZERS_PARALLELISM','false')
import csv,gzip,hashlib,json,random,sys,time
from collections import Counter,defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT/'src'))
import numpy as np
import torch
from torch.nn import functional as F
from sklearn.cluster import MiniBatchKMeans
from sklearn.metrics import accuracy_score,balanced_accuracy_score,f1_score
from rich_name_dependencies import DependentNameSampler
from rich_name_evidence import EvidenceInventory,grouped_splits,stable_id,FILES,GEOGRAPHY
from encoder import ByteEncoder,encode,multitask_loss
HERE=Path(__file__).parent;OUT=ROOT/'reports/name-evidence-2026-11-30';SEED=20261130192
random.seed(SEED);np.random.seed(SEED % 2**32);torch.manual_seed(SEED);torch.set_num_threads(4)
DEVICE='mps' if torch.backends.mps.is_available() else 'cpu'

def write(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def batches(indices,n=256):
 for start in range(0,len(indices),n):yield indices[start:start+n]
def probabilities(logits,temp=1.):
 x=np.asarray(logits,dtype=np.float64)/temp;x-=x.max(axis=1,keepdims=True);x=np.exp(x);return x/x.sum(axis=1,keepdims=True)
def metrics(logits,truth,temp=1.):
 p=probabilities(logits,temp);pred=p.argmax(axis=1);conf=p.max(axis=1);correct=pred==truth
 ece=0.;bins=[]
 for lo in np.linspace(0,1,11)[:-1]:
  sel=(conf>=lo)&((conf<lo+.1) if lo<.9 else (conf<=1))
  if sel.any():
   acc=float(correct[sel].mean());mean=float(conf[sel].mean());ece+=float(sel.mean())*abs(acc-mean)
   bins.append({'lower':float(lo),'n':int(sel.sum()),'mean_score':mean,'agreement':acc})
 return {'n':len(truth),'top1_agreement':float(accuracy_score(truth,pred)),
 'macro_f1':float(f1_score(truth,pred,average='macro',zero_division=0)),
 'balanced_agreement':float(balanced_accuracy_score(truth,pred)),
 'weak_label_ece':ece,'weak_label_brier':float(((p-np.eye(p.shape[1])[truth])**2).sum(axis=1).mean()),
 'selective_coverage':[{'threshold':v,'n':int((conf>=v).sum()),'coverage':float((conf>=v).mean()),
   'agreement':float(correct[conf>=v].mean()) if (conf>=v).any() else None} for v in (0.,.4,.6,.8,.9,.95)],'reliability_bins':bins}
def fit_temperature(logits,truth):
 grid=np.geomspace(.25,8,61);return float(min(grid,key=lambda t:-np.log(probabilities(logits,t)[np.arange(len(truth)),truth]+1e-12).mean()))

def main():
 OUT.mkdir(parents=True,exist_ok=True);start=time.time();base=DependentNameSampler();inventory=EvidenceInventory(base)
 labels=sorted(set(base.groups)-{'UNKNOWN','INT'});rows=[]
 with gzip.open(OUT/'inventory.jsonl.gz','wt',encoding='utf-8') as f:
  for r in inventory.inventory_records():
   f.write(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n')
   freq=sum(o['observation'].get('count',0) for o in r['observations'] if o['source_id'] in ('given_names_2020','surnames_2020'))
   rows.append({k:r[k] for k in ('id','original','role','memberships','status')}|{'frequency':freq})
 links=[(stable_id(v['role'],v['a']),stable_id(v['role'],v['b'])) for v in inventory.evidence['variants']]
 split_records={r['id']:r for r in rows}
 for v in inventory.evidence['variants']:
  for text in (v['a'],v['b']):
   ident=stable_id(v['role'],text)
   split_records.setdefault(ident,{'id':ident,'original':text,'role':v['role']})
 splits=grouped_splits(list(split_records.values()),links);write(OUT/'split-manifest.json',splits)
 for r in rows:r.update(splits[r['id']])
 # Heuristic suffixes are not training targets. Independently reviewed records
 # use their memberships; inherited labels are explicitly weak supervision.
 eligible=[i for i,r in enumerate(rows) if r['memberships'] and (r['status']=='reviewed_overlapping_associations' or
            base.label('G' if r['role']=='given' else 'S',r['original'])[1] in ('legacy_model_label','declared_override'))]
 partitions={s:[i for i in eligible if rows[i]['split']==s] for s in ('train','calibration','test')}
 y=np.array([[r['memberships'].get(g,0) for g in labels] for r in rows],dtype='float32')
 model=ByteEncoder(len(labels)).to(DEVICE);opt=torch.optim.AdamW(model.parameters(),lr=.004,weight_decay=.01)
 history=[];best=None;best_loss=float('inf')
 def evaluate(indices):
  model.eval();es=[];ls=[]
  with torch.no_grad():
   for ix in batches(indices):
    e,l=encode(model,[rows[i]['original'] for i in ix],DEVICE);es.append(e.cpu().numpy());ls.append(l.cpu().numpy())
  return np.concatenate(es),np.concatenate(ls)
 # Only training-connected documented variants/pairs may supply auxiliary loss.
 training_names={rows[i]['original'] for i in partitions['train']}
 variant_pairs=[(v['a'],v['b']) for v in inventory.evidence['variants'] if splits[stable_id(v['role'],v['a'])]['split']=='train' and splits[stable_id(v['role'],v['b'])]['split']=='train' and v['relation']!='related_record']
 pair_signals=[(v['given'],v['family']) for v in inventory.evidence['pairs'] if v['given'] in training_names and v['family'] in training_names and inventory.evidence['sources'][v['source_id']]['review_status']=='independently_reviewed']
 for epoch in range(16):
  model.train();order=list(partitions['train']);random.shuffle(order);losses=[]
  for ix in batches(order):
   opt.zero_grad();loss,terms=multitask_loss(model,[rows[i]['original'] for i in ix],torch.tensor(y[ix],device=DEVICE),DEVICE,variant_pairs[:64],pair_signals[:64]);loss.backward();opt.step();losses.append(float(loss.detach()))
  _,cal=evaluate(partitions['calibration']);truth=y[partitions['calibration']].argmax(1);vl=float(-np.log(probabilities(cal)[np.arange(len(truth)),truth]+1e-12).mean())
  history.append({'epoch':epoch+1,'train_loss':float(np.mean(losses)),'calibration_weak_label_loss':vl})
  if vl<best_loss:best_loss=vl;best={k:v.detach().cpu().clone() for k,v in model.state_dict().items()}
  print(json.dumps(history[-1]),flush=True)
 model.load_state_dict(best);torch.save({'state':best,'labels':labels,'dimension':64,'seed':SEED},HERE/'byte-encoder.pt')
 embeddings,logits=evaluate(list(range(len(rows))));np.save(HERE/'byte-embeddings.npy',embeddings)
 write(HERE/'embedding-ids.json',[r['id'] for r in rows]);write(HERE/'training-history.json',history)
 write(HERE/'training-index.json',[{'embedding_index':i,**rows[i]} for i in partitions['train']])
 calidx=partitions['calibration'];testidx=partitions['test'];temperature=fit_temperature(logits[calidx],y[calidx].argmax(1))
 result={'seed':SEED,'numpy_seed':SEED % 2**32,'device':DEVICE,'vocabulary_records':len(rows),'split_counts':{k:len(v) for k,v in partitions.items()},
 'training_signals':{'provisional_or_reviewed_association_records':len(eligible),'documented_variant_pairs':len(variant_pairs),'observed_pair_auxiliary_records':len(pair_signals)},
 'independent_classification_accuracy':None,'independent_confidence_calibration':None,'independent_pairing_quality':None,
 'evidence_boundary':'All benchmark labels in this initial run are inherited provisional modeling labels. Test agreement and ECE below do not establish cultural accuracy or calibrated confidence.',
 'byte_cnn':{'temperature_for_weak_label_diagnostic':temperature,'test':metrics(logits[testidx],y[testidx].argmax(1),temperature)},
 'sources':{p:sha(ROOT/p) for p in (*base.input_hashes,*FILES,*GEOGRAPHY,str(Path(__file__).relative_to(ROOT)),str((HERE/'encoder.py').relative_to(ROOT)),str((HERE/'requirements.lock').relative_to(ROOT)))},'training_seconds':round(time.time()-start,2)}
 print('Loading frozen pretrained baseline',flush=True)
 from transformers import AutoTokenizer,AutoModel
 tok=AutoTokenizer.from_pretrained(HERE/'pretrained',local_files_only=True,trust_remote_code=False)
 pretrained=AutoModel.from_pretrained(HERE/'pretrained',local_files_only=True,trust_remote_code=False).to(DEVICE).eval()
 # Baseline on all labeled records and every vocabulary entry. No truncation:
 # tokenize first, then pool all chunks with length weights.
 def baseline_embed(texts):
  chunks=[];owners=[]
  for i,text in enumerate(texts):
   for start in range(0,max(1,len(text)),32):chunks.append(text[start:start+32]);owners.append(i)
  encoded=tok(chunks,padding=True,truncation=False,return_token_type_ids=False,return_tensors='pt').to(DEVICE)
  with torch.no_grad():
   h=pretrained(**encoded).last_hidden_state;mask=encoded['attention_mask'].unsqueeze(-1)
   sums=(h*mask).sum(1);counts=mask.sum(1)
   out=torch.zeros(len(texts),h.shape[-1],device=DEVICE);den=torch.zeros(len(texts),1,device=DEVICE)
   owner=torch.tensor(owners,device=DEVICE);out.index_add_(0,owner,sums);den.index_add_(0,owner,counts.to(out.dtype))
   return F.normalize(out/den.clamp(min=1),dim=-1).cpu().numpy()
 baseline_path=HERE/'pretrained-embeddings.npy'
 old_receipt=json.loads((HERE/'model-receipt.json').read_text()) if (HERE/'model-receipt.json').exists() else {}
 use_cache=(baseline_path.exists() and old_receipt.get('artifacts',{}).get(baseline_path.name)==sha(baseline_path)
            and old_receipt.get('dataset_size')==len(rows)
            and old_receipt.get('baseline')==json.loads((HERE/'pretrained-receipt.json').read_text())
            and old_receipt.get('artifacts',{}).get('embedding-ids.json')==sha(HERE/'embedding-ids.json'))
 if use_cache:
  baseline=np.load(baseline_path);print('Reusing hash-verified frozen baseline embeddings for identical vocabulary',flush=True)
 else:
  baseline=[]
  for ix in batches(list(range(len(rows))),256):
   baseline.append(baseline_embed([rows[i]['original'] for i in ix]))
   if ix[0]%25600==0:print('Pretrained embeddings',ix[0],len(rows),flush=True)
  baseline=np.concatenate(baseline);np.save(baseline_path,baseline)
 del pretrained
 # Same supervised objective and split, linear head on frozen generic features.
 head=torch.nn.Linear(baseline.shape[1],len(labels)).to(DEVICE);opt=torch.optim.AdamW(head.parameters(),lr=.025)
 features=torch.tensor(baseline,device=DEVICE);best=None;best_loss=float('inf')
 for epoch in range(60):
  order=list(partitions['train']);random.shuffle(order)
  for ix in batches(order):
   opt.zero_grad();l=head(features[ix]);loss=-(torch.tensor(y[ix],device=DEVICE)*F.log_softmax(l,dim=-1)).sum(-1).mean();loss.backward();opt.step()
  with torch.no_grad():cal=head(features[calidx]).cpu().numpy()
  vl=float(-np.log(probabilities(cal)[np.arange(len(calidx)),y[calidx].argmax(1)]+1e-12).mean())
  if vl<best_loss:best_loss=vl;best={k:v.detach().cpu().clone() for k,v in head.state_dict().items()}
 head.load_state_dict(best)
 with torch.no_grad():bl=head(features).cpu().numpy()
 bt=fit_temperature(bl[calidx],y[calidx].argmax(1));torch.save(best,HERE/'baseline-head.pt')
 result['pretrained_baseline']={'source':json.loads((HERE/'pretrained-receipt.json').read_text()),'temperature_for_weak_label_diagnostic':bt,'test':metrics(bl[testidx],y[testidx].argmax(1),bt)}
 # Breakdowns by role, rarity, structure and provisional class. Empty cells stay missing.
 for arm,values,t in [('byte_cnn',logits,temperature),('pretrained_baseline',bl,bt)]:
  result[arm]['slices']={}
  selectors={'rare_stock_le_10':lambda r:r['frequency']<=10,'common_stock_gt_1000':lambda r:r['frequency']>1000,'compound':lambda r:any(x in r['original'] for x in (' ','-')),'non_ascii':lambda r:not r['original'].isascii(),'given':lambda r:r['role']=='given','family':lambda r:r['role']=='family'}
  selectors.update({'provisional_'+g:lambda r,g=g:g in r['memberships'] for g in labels})
  for k,fn in selectors.items():
   ix=[i for i in testidx if fn(rows[i])];result[arm]['slices'][k]=metrics(values[ix],y[ix].argmax(1),t) if ix else None
 # Overlapping unlabelled coarse/fine partitions of every vocabulary embedding.
 clusters={};queue=[]
 for count in (24,96):
  km=MiniBatchKMeans(n_clusters=count,random_state=SEED % 2**32,batch_size=2048,n_init=3,max_iter=100).fit(embeddings)
  centers=km.cluster_centers_;distance=km.transform(embeddings);order=np.argsort(distance,axis=1)[:,:3]
  top=np.take_along_axis(distance,order,axis=1);score=np.exp(-(top-top[:,0:1])/0.25);score/=score.sum(1,keepdims=True)
  clusters[str(count)]={'centers':centers.tolist(),'membership_semantics':'relative distance strengths; NOT calibrated probabilities'}
  for k in range(count):
   members=np.where(order[:,0]==k)[0];near=members[np.argsort(distance[members,k])[:8]]
   boundary=members[np.argsort(top[members,1]-top[members,0])[:5]]
   queue.append({'level':count,'cluster':int(k),'n':len(members),'label':None,'review_status':'awaiting_independent_review',
     'representatives':[rows[i] for i in near],'boundaries':[rows[i] for i in boundary],
     'provisional_label_mix':dict(Counter(g for i in members for g in rows[i]['memberships']))})
  np.savez_compressed(HERE/f'clusters-{count}.npz',indices=order,strengths=score)
 write(HERE/'clusters.json',clusters);write(OUT/'cluster-review-queue.json',queue)
 cp=probabilities(logits,temperature);bp=probabilities(bl,bt);predictions={}
 for i,r in enumerate(rows):
  top=cp[i].argsort()[::-1][:3];btop=bp[i].argsort()[::-1][:3]
  predictions[r['id']]={'candidate_memberships':{labels[j]:round(float(cp[i,j]),6) for j in top},
   'baseline_candidate_memberships':{labels[j]:round(float(bp[i,j]),6) for j in btop},
   'score_meaning':'softmax outputs temperature-fit to inherited weak labels; NOT calibrated cultural confidence',
   'calibrated_confidence':None,'used_for_pairing':False}
 write(HERE/'predictions.json',predictions)
 result['elapsed_seconds']=round(time.time()-start,2);result['unclassified_records']=sum(not r['memberships'] for r in rows)
 result['processing_coverage']=1.;result['promotion_status']='not_promoted_no_independent_calibration';write(OUT/'benchmark.json',result)
 write(HERE/'model-receipt.json',{'version':'name-encoder-candidate-1.0','classes':labels,'dimension':64,'dataset_size':len(rows),'seed':SEED,'baseline':result['pretrained_baseline']['source'],'source_hashes':result['sources'],'artifacts':{p.name:sha(p) for p in HERE.iterdir() if p.suffix in ('.pt','.npy','.npz') or p.name in ('predictions.json','training-history.json','clusters.json','embedding-ids.json','training-index.json')},'independently_calibrated':False,'pairing_enabled':False,'split_manifest_sha256':sha(OUT/'split-manifest.json'),'gpu_training_bitwise_reproducibility_guaranteed':False})
 print(json.dumps({'vocabulary':len(rows),'byte_test':result['byte_cnn']['test']['top1_agreement'],'baseline_test':result['pretrained_baseline']['test']['top1_agreement'],'elapsed':result['elapsed_seconds']}),flush=True)

if __name__=='__main__':main()
