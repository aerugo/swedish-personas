"""Inspect any spelling; candidate scores never masquerade as calibrated evidence."""
import argparse,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT/'src'))
HERE=Path(__file__).parent
from rich_name_evidence_sampler import EvidenceNameSampler
from rich_name_evidence import name_record

def main():
 p=argparse.ArgumentParser();p.add_argument('--name',action='append',required=True);p.add_argument('--role',default='unknown',choices=['given','family','patronymic','matronymic','other','unknown']);p.add_argument('--output',type=Path);p.add_argument('--without-encoder',action='store_true');args=p.parse_args()
 sampler=EvidenceNameSampler();results=[sampler.inspect(n,args.role) for n in args.name]
 if not args.without_encoder:
  import numpy as np
  import torch
  from encoder import ByteEncoder,encode
  torch.set_num_threads(2)
  receipt=json.loads((HERE/'model-receipt.json').read_text())
  for filename in ['byte-encoder.pt','byte-embeddings.npy','embedding-ids.json','training-index.json']:
   if hashlib.sha256((HERE/filename).read_bytes()).hexdigest()!=receipt['artifacts'][filename]:raise ValueError('Encoder artifact mismatch: '+filename)
  checkpoint=torch.load(HERE/'byte-encoder.pt',map_location='cpu',weights_only=True)
  model=ByteEncoder(len(checkpoint['labels']));model.load_state_dict(checkpoint['state']);model.eval()
  with torch.no_grad():e,logits=encode(model,args.name);scores=torch.softmax(logits,dim=1).numpy()
  embeddings=np.load(HERE/'byte-embeddings.npy',mmap_mode='r');train=json.loads((HERE/'training-index.json').read_text());train_embeddings=embeddings[[r['embedding_index'] for r in train]]
  for i,result in enumerate(results):
   similarity=train_embeddings@e[i].numpy();neighbors=np.argsort(similarity)[::-1][:8];order=np.argsort(scores[i])[::-1][:5]
   result['unseen_encoder_analysis']={'embedding_dimension':64,'accepts_spelling':True,'score_meaning':'uncalibrated raw softmax candidate scores',
       'candidate_memberships':{checkpoint['labels'][j]:float(scores[i,j]) for j in order},'confidence':None,'used_for_pairing':False,'unlisted_score_mass':float(1-scores[i,order].sum()),
       'nearest_training_names':[{'name':train[j]['original'],'role':train[j]['role'],'cosine_similarity':float(similarity[j]),'provisional_memberships':train[j]['memberships'],'review_status':'not_independently_reviewed'} for j in neighbors],
       'decision':'No calibrated independent support; retain existing evidence route or unresolved baseline'}
 output=json.dumps(results,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
 if args.output:args.output.write_text(output)
 else:print(output)

if __name__=='__main__':main()
