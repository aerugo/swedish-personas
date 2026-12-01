"""Refine name spelling embeddings using overlapping external usage associations."""
import json,sys,time,hashlib,random
from pathlib import Path
import numpy as np
import torch
from torch.nn import functional as F
from sklearn.cluster import MiniBatchKMeans
HERE=Path(__file__).parent;OLD=HERE.parent/'evidence_v2';ROOT=HERE.resolve().parents[3];sys.path.insert(0,str(OLD));sys.path.insert(0,str(ROOT/'src'))
from encoder import ByteEncoder,encode
from rich_name_dependencies import DependentNameSampler
from rich_name_evidence import stable_id
SEED=301193;random.seed(SEED);np.random.seed(SEED);torch.manual_seed(SEED);torch.set_num_threads(4)
device='mps' if torch.backends.mps.is_available() else 'cpu';refs=json.loads((HERE/'references.json').read_text());labels=sorted(refs['sources']);records=list(refs['records'].values());names=[r['originals'][0] for r in records]
y=np.array([[float(l in r['locales'])/len(r['locales']) for l in labels] for r in records],dtype='float32');parts={s:[i for i,r in enumerate(records) if r['split']==s] for s in ['train','calibration','test']}
model=ByteEncoder(len(labels)).to(device);opt=torch.optim.AdamW(model.parameters(),lr=.003,weight_decay=.01);best=None;bestloss=1e9;history=[];start=time.time()
def batches(ix):
 for off in range(0,len(ix),256):yield ix[off:off+256]
def predict(texts):
 model.eval();es=[];ls=[]
 with torch.no_grad():
  for off in range(0,len(texts),256):
   e,l=encode(model,texts[off:off+256],device);es.append(e.cpu().numpy());ls.append(l.cpu().numpy())
 return np.concatenate(es),np.concatenate(ls)
# Temper large reference lists without resampling rare labels into the test set.
counts=y[parts['train']].sum(0);weights=np.sqrt(counts.max()/np.maximum(counts,1));weights=np.minimum(weights,5)
for epoch in range(24):
 model.train();ix=list(parts['train']);random.shuffle(ix);losses=[]
 for batch in batches(ix):
  opt.zero_grad();_,l=encode(model,[names[i] for i in batch],device);target=torch.tensor(y[batch],device=device);w=torch.tensor(weights,dtype=torch.float32,device=device)
  loss=-(target*w*F.log_softmax(l,dim=1)).sum(1).mean();loss.backward();opt.step();losses.append(float(loss.detach()))
 _,cal=predict([names[i] for i in parts['calibration']]);logp=F.log_softmax(torch.tensor(cal),dim=1).numpy();val=float(-(y[parts['calibration']]*logp).sum(1).mean());pred=cal.argmax(1);agreement=float((y[parts['calibration']][np.arange(len(pred)),pred]>0).mean())
 row={'epoch':epoch+1,'train_loss':float(np.mean(losses)),'calibration_soft_target_loss':val,'calibration_any_reference_agreement':agreement};history.append(row);print(json.dumps(row),flush=True)
 if val<bestloss:bestloss=val;best={k:v.detach().cpu().clone() for k,v in model.state_dict().items()}
model.load_state_dict(best);torch.save({'state':best,'labels':labels,'seed':SEED,'dimension':64},HERE/'refined-byte-encoder.pt')
base=DependentNameSampler();vocab=[('given',n) for n in sorted(set().union(*[set(v) for v in base.stock.values()]))]+[('family',n) for n in sorted(base.surnames)]
ids=json.loads((OLD/'embedding-ids.json').read_text());byid={stable_id(role,n):n for role,n in vocab};emb,_=predict([byid[i] for i in ids]);np.save(HERE/'refined-embeddings.npy',emb)
for n in (24,96):
 km=MiniBatchKMeans(n_clusters=n,random_state=SEED,batch_size=2048,n_init=3,max_iter=100).fit(emb);d=km.transform(emb);ix=np.argsort(d,axis=1)[:,:3];top=np.take_along_axis(d,ix,axis=1);s=np.exp(-(top-top[:,0:1])/.25);s/=s.sum(1,keepdims=True)
 np.savez_compressed(HERE/f'refined-clusters-{n}.npz',indices=ix,strengths=s,centers=km.cluster_centers_)
_,test=predict([names[i] for i in parts['test']]);pred=test.argmax(1);agreement=float((y[parts['test']][np.arange(len(pred)),pred]>0).mean())
result={'seed':SEED,'device':device,'training_records':len(parts['train']),'calibration_records':len(parts['calibration']),'test_records':len(parts['test']),'test_any_reference_agreement':agreement,'history':history,'seconds':round(time.time()-start,1),'meaning':'External locale-list association, not cultural accuracy; no test-tuned model selection','reference_sha256':hashlib.sha256((HERE/'references.json').read_bytes()).hexdigest(),'code_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
(HERE/'training.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='history'}))
