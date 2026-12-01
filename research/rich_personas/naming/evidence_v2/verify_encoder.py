"""Verify shipped candidate artifacts and the arbitrary-spelling processing path."""
import hashlib,json,sys
from pathlib import Path
import numpy as np
import torch
from encoder import ByteEncoder,encode
HERE=Path(__file__).parent;ROOT=HERE.resolve().parents[3];OUT=ROOT/'reports/name-evidence-2026-11-30'
receipt=json.loads((HERE/'model-receipt.json').read_text());checked=[]
for name,expected in receipt['artifacts'].items():
 assert hashlib.sha256((HERE/name).read_bytes()).hexdigest()==expected,name;checked.append(name)
for name,expected in receipt['source_hashes'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==expected,name
ids=json.loads((HERE/'embedding-ids.json').read_text());assert len(ids)==len(set(ids))==122876
for name,width in [('byte-embeddings.npy',64),('pretrained-embeddings.npy',384)]:
 a=np.load(HERE/name,mmap_mode='r');assert a.shape==(122876,width) and np.isfinite(a).all();assert np.allclose(np.linalg.norm(a,axis=1),1,atol=1e-5)
for level in (24,96):
 c=np.load(HERE/f'clusters-{level}.npz');assert c['indices'].shape==c['strengths'].shape==(122876,3);assert np.isfinite(c['strengths']).all() and (c['strengths']>0).all();assert np.allclose(c['strengths'].sum(1),1,atol=1e-6)
torch.set_num_threads(2);checkpoint=torch.load(HERE/'byte-encoder.pt',map_location='cpu',weights_only=True);model=ByteEncoder(len(checkpoint['labels']));model.load_state_dict(checkpoint['state']);model.eval()
values=['','محمد','Nguyễn','Nguye\u0302\u0303n','李 小龍','Anne-Marie de la Cruz','Sukarno','कुमार','김','𐐷','  Åsa  ','𐐷'*4000]
with torch.no_grad():e,logits=encode(model,values)
assert e.shape==(len(values),64) and torch.isfinite(e).all() and torch.isfinite(logits).all();assert torch.allclose(e.norm(dim=1),torch.ones(len(values)),atol=1e-5)
result={'passed':True,'vocabulary_records':len(ids),'all_artifact_hashes_verified':checked,'all_training_source_hashes_verified':True,'both_full_embedding_arrays_finite_and_normalized':True,'both_cluster_membership_arrays_valid':True,'arbitrary_inputs':[{'original':v if len(v)<80 else '[4,000 Deseret characters]','characters':len(v),'bytes':len(v.encode('utf8')),'embedding_finite':True} for v in values],'independent_classification_validated':False,'candidate_used_for_pairing':False}
(OUT/'encoder-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False))
