"""Name-only pairing experiment with an external dictionary challenge panel.

Dictionary examples are positive association evidence, not observed pair counts.
Unlisted combinations remain possible. No locale labels enter this experiment.
"""
import collections,hashlib,json,sys,unicodedata,argparse
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT/'src'))
from rich_name_dependencies import DependentNameSampler
from rich_name_evidence import stable_id
HERE=Path(__file__).parent;OLD=HERE.parent/'evidence_v2';OUT=ROOT/'reports/name-cluster-matching-2026-11-30'
PANEL=[
 ('Nguyen','Thanh Hung Dung Tuan Minh Hoa Hai Son Tam Hoang Thuy Long','https://www.familysearch.org/en/surname?surname=Nguyen'),
 ('Hassan','Mohamed Syed Ali Mohammad Mohammed Ahmed Hassan Mahmoud Ibrahim Mahmood Mostafa Omar','https://www.familysearch.org/en/search/discovery/results/?q.surname=hassan&tab=preview'),
 ('Kim','Young Yong Sung Chong Jung Sang Jong Jin Chang Kyung Dong Kwang','https://www.familysearch.org/en/search/discovery/results/?q.surname=kim&tab=preview'),
 ('Yilmaz','Ali Adnan Emin Ibrahim Salih Adil Ahmet Arzu Aziz Bahri Cafer Coskun','https://www.familysearch.org/tr/surname?surname=yilmaz'),
 ('Korhonen','Reino Esko Hannu Pentti Petri Sirkka Toivo Veijo Vesa','https://www.familysearch.org/tr/search/discovery/results/?q.surname=korhonen&tab=preview'),
 ('Wang','Wei Hong Jian Li Yi Jing Ping Ming Yang Ying Jin Yan','https://www.familysearch.org/en/surname?surname=wang'),
 ('Nakamura','Kenji Hiroshi Masao Noboru Takeshi Toru Koichi Takashi Toshio Akira Katsumi Akihiro','https://ancestors.familysearch.org/en/LXQL-MPD/kenta-nakamura-1874-1956'),
 ('Garcia','Jesus Carlos Luis Francisco Pedro Miguel Jorge Mario Raul Roberto Ramon Rafael','https://www.familysearch.org/en/search/discovery/results/?q.surname=garc%C3%ADa&tab=preview')]
def norm(n):return unicodedata.normalize('NFC',n).casefold()
def group(n):
 s=''.join(c for c in unicodedata.normalize('NFKD',n).casefold() if c.isalnum())
 return 'muhammad-variant-family' if s in ['mohamed','mohammad','mohammed','muhammed','muhammad'] else s
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def prepare():
 ids=json.loads((OLD/'embedding-ids.json').read_text());index={v:i for i,v in enumerate(ids)};rows=[];excluded=[]
 for surname,names,url in PANEL:
  for name in names.split():
   if stable_id('given',name) not in index or stable_id('family',surname) not in index:excluded.append([name,surname]);continue
   h=int(hashlib.sha256(('pair-challenge-3011:'+group(name)).encode()).hexdigest()[:8],16)%100
   rows.append({'given':name,'family':surname,'source_url':url,'split':'train' if h<60 else 'calibration' if h<80 else 'test','group':group(name),'evidence':'dictionary_characteristic_forename_no_frequency'})
 write(HERE/'pair-panel.json',{'publisher':'Dictionary of American Family Names, Patrick Hanks, 2003/2006, displayed by FamilySearch','records':rows,'excluded_not_in_generation_vocabulary':excluded,'scope':'Eight surname entries; positive documented associations. Other surname choices are unlabelled, not negative truth. No real-person profiles are imported.','sources_not_used':'Faker locale lists excluded from matching','split':'Stable given-name/variant group hash; 60/20/20; surname candidates fixed across splits'})
 return index,rows

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--refined',action='store_true');args=parser.parse_args()
 index,rows=prepare();base=DependentNameSampler();candidates=[x[0] for x in PANEL];given=sorted({r['given'] for r in rows});truth={g:{r['family'] for r in rows if r['given']==g} for g in given}
 arrays={level:np.load(HERE/f'refined-clusters-{level}.npz' if args.refined else OLD/f'clusters-{level}.npz')['indices'][:,0] for level in (24,96)}
 kernels={};fits={}
 for level,ix in arrays.items():
  counts=np.zeros((level,level));support=collections.Counter()
  for r in rows:
   if r['split']!='train':continue
   i,j=int(ix[index[stable_id('given',r['given'])]]),int(ix[index[stable_id('family',r['family'])]])
   # One catalogue example, not one observed person or population count.
   counts[i,j]+=1;support[i]+=1
  # Separate role-to-role link model, with shrinkage to independence.
  col=counts.sum(0)+1;col=col/col.sum();conditional=(counts+5*col)/(counts.sum(1,keepdims=True)+5)
  kernel=conditional/col; kernels[level]=kernel;fits[str(level)]={'kernel':kernel.tolist(),'given_support':dict(support),'example_counts':counts.tolist(),'smoothing':5,'counts_meaning':'number of dictionary examples in training partition; not population frequencies'}
 def scores(g,arm,level=96,weight=1):
  if arm=='independent':return np.ones(len(candidates))
  if arm=='legacy_family':return np.array([base.affinity(base.family('G',g),base.family('S',s)) for s in candidates])
  ix=arrays[level];i=ix[index[stable_id('given',g)]]
  cluster=np.array([kernels[level][i,ix[index[stable_id('family',s)]]] for s in candidates])
  if arm=='cluster':return cluster
  # Blend evidence supports, not actual frequencies or cultural correctness probabilities.
  prior=scores(g,'legacy_family');prior=prior/prior.mean();cluster=cluster/cluster.mean();return prior*((1-weight)+weight*cluster)
 def evaluate(split,arm,level=96,weight=1):
  names=sorted({r['given'] for r in rows if r['split']==split});details=[]
  for g in names:
   s=scores(g,arm,level,weight);positive=[i for i,n in enumerate(candidates) if n in truth[g]]
   top=np.flatnonzero(np.isclose(s,s.max(),rtol=1e-10));credit=sum(i in positive for i in top)/len(top)
   # Mean fractional rank treats ties symmetrically.
   ranks=[1+sum(s>s[i]+1e-10)+.5*sum((np.abs(s-s[i])<1e-10)&(np.arange(len(s))!=i)) for i in positive]
   details.append({'given':g,'documented_surnames':sorted(truth[g]),'scores':dict(zip(candidates,map(float,s))),'top1_tie_adjusted_credit':credit,'best_documented_rank':float(min(ranks))})
  return {'n':len(names),'top1_tie_adjusted_recovery':sum(d['top1_tie_adjusted_credit'] for d in details)/len(names),'mean_best_documented_rank':sum(d['best_documented_rank'] for d in details)/len(names),'details':details}
 calibration=[]
 for level in (24,96):
  for weight in (.25,.5,.75,1.):
   e=evaluate('calibration','blend',level,weight);calibration.append({'level':level,'weight':weight,'top1':e['top1_tie_adjusted_recovery'],'rank':e['mean_best_documented_rank']})
 chosen=max(calibration,key=lambda r:(r['top1'],-r['rank'],-r['weight']))
 result={'link_rule':'multiplicative_refinement_preserves_existing_family_evidence','representation':'external-reference-refined-byte' if args.refined else 'inherited-label-byte','panel_pairs':len(rows),'groups':len(given),'split_pair_counts':dict(collections.Counter(r['split'] for r in rows)),'candidate_surnames':candidates,'calibration':calibration,'chosen_without_test_tuning':chosen,'test':{arm:evaluate('test',arm,chosen['level'],chosen['weight']) for arm in ['independent','legacy_family','cluster','blend']},'limitations':['Small, deliberately diverse dictionary challenge; not a population sample.','All candidates retain support; unlisted pairs are not proven implausible.','This tests recovery of dictionary-supported associations, not actual Swedish pair frequencies.','Embedding pretraining used inherited labels; held-out refers to pair-link fitting, not every prior exposure to a spelling.','Dictionary readings were checked by this agent; not independent human review.']}
 write(HERE/('refined-pair-link-model.json' if args.refined else 'pair-link-model.json'),{'fits':fits,'selected':chosen,'link_rule':'multiplicative_refinement','panel_sha256':hashlib.sha256((HERE/'pair-panel.json').read_bytes()).hexdigest()});write(OUT/('refined-pair-benchmark.json' if args.refined else 'pair-benchmark.json'),result)
 print(json.dumps({k:v if k!='test' else {a:{m:r[m] for m in ['n','top1_tie_adjusted_recovery','mean_best_documented_rank']} for a,r in v.items()} for k,v in result.items() if k not in ['calibration','limitations']}))
if __name__=='__main__':main()
