"""Research-only instrument-bridge sensitivity over archived linked draws."""
import gzip
import hashlib
import json
import math
import random
import shutil
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'src'))
import rich_personality_aspects as aspects
from rich_personality import TRAITS

OUT = ROOT/'artifacts/rich/aspect_bridge_sensitivity_v1'
SOURCE = ROOT/'artifacts/rich/history_route_numeric_v1'
PLAN = Path(__file__).with_name('ASPECT_BRIDGE_SENSITIVITY_PLAN_2026-11-29.md')
LAMBDAS = (1.,.8,.5,0.)
VERSION = 'aspect-bridge-sensitivity-0.1'
sha = lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read = lambda p:json.loads(p.read_text())


def write(path, obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n')


def screen(values, expected):
    values=np.asarray(values); delta=values.mean(axis=0)-expected
    se=values.std(axis=0,ddof=1)/math.sqrt(len(values))
    zeros=(se<1e-14)
    z=np.divide(delta,se,out=np.zeros_like(delta),where=~zeros)
    exact=bool(np.all(np.abs(delta[zeros])<1e-10))
    return {'max_abs_z':float(np.max(np.abs(z))), 'zero_error_check':exact,
        'pass':exact and bool(np.max(np.abs(z))<=6)}


def describe(a):
    return {'mean':a.mean(axis=0).tolist(),'sd':a.std(axis=0,ddof=1).tolist(),
        'covariance':np.cov(a,rowvar=False).tolist(),
        'quantiles':{str(q):np.quantile(a,q,axis=0).tolist() for q in (.01,.05,.5,.95,.99)},
        'low_tail':(a<=-1.5).mean(axis=0).tolist(),'high_tail':(a>=1.5).mean(axis=0).tolist(),
        'outside_display_bounds':(np.abs(a)>3).mean(axis=0).tolist()}


def main():
    if OUT.exists():raise ValueError('Use an empty output location; never replace an audit')
    old=read(SOURCE/'manifest.json'); cohort_path=SOURCE/'cohort.jsonl'
    assert sha(cohort_path)==old['cohort_sha256']
    assert sys.version==old['runtime']['python']
    rows=[json.loads(x) for x in cohort_path.read_text().splitlines()]
    inputs=[Path(__file__),PLAN,aspects.MODEL,ROOT/'src/rich_personality.py',ROOT/'src/rich_personality_aspects.py']
    for p in inputs:
        target=OUT/'snapshot'/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,target)
    with cohort_path.open('rb') as source,gzip.open(OUT/'cohort.jsonl.gz','wb',compresslevel=1) as dest:shutil.copyfileobj(source,dest)
    manifest={'version':VERSION,'status':'running','n':len(rows),'seed':old['seed'],
        'lambdas':LAMBDAS,'cohort_sha256':sha(cohort_path),'source_manifest_sha256':sha(SOURCE/'manifest.json'),
        'runtime':{'python':sys.version,'numpy':np.__version__,'executable':sys.executable},
        'frozen_sha256':{str(p.relative_to(ROOT)):sha(p) for p in inputs},'inference_calls':0,'production_active':False,
        'scope':'Archived eligible employees, ages 20–64; modeled foreign history links and instrument bridge, not Swedish aspect norms.'}
    write(OUT/'manifest.json',manifest)
    model=aspects.load_model(); R=np.array(aspects.correlation_matrix(model)); B=np.array(aspects.domain_matrix(model))
    C=B@R@B.T; K=np.linalg.solve(C,B@R).T; S=R-K@C@K.T
    assert np.max(np.abs(B@K-np.eye(5)))<1e-12
    assert np.max(np.abs(B@S))<1e-12
    assert np.linalg.eigvalsh(S).min()>-1e-12
    initial=[];noise=[]
    for row in rows:
        scope=f'rich-personality-aspects:{old["seed"]}:{row["uuid"]}'
        rng=random.Random(scope);initial.append([rng.gauss(0,1) for _ in range(10)])
        rng=random.Random('instrument-bridge:'+scope);noise.append([rng.gauss(0,1) for _ in range(5)])
    initial=np.array(initial)@np.array(aspects.cholesky(R.tolist())).T
    residual=initial-(initial@B.T)@K.T
    noise=np.array(noise)@np.linalg.cholesky(C).T
    assert np.max(np.abs(residual@B.T))<1e-12
    order=[list(TRAITS).index(n) for n in aspects.DOMAIN_PAIRS]
    results={}; checks=[]; no_link=None; fixed_history=None;fixed_fraud=None
    for scenario in old['scenarios']:
        records=[r['scenarios'][scenario]['reverse'] for r in rows]
        scores=np.array([r['scores'] for r in records]);D=(scores[:,order]-50)/10
        history=np.array([r['history'] for r in records]);fraud=np.array([r['fraud'] for r in records])
        if fixed_history is None:fixed_history=history.copy();fixed_fraud=fraud.copy()
        assert np.array_equal(history,fixed_history) and np.array_equal(fraud,fixed_fraud)
        baseline=None;results[scenario]={}
        for lam in LAMBDAS:
            V=R-lam**2*K@C@K.T
            assert np.linalg.eigvalsh(V).min()>-1e-12
            assert np.max(np.abs(lam**2*K@C@K.T+V-R))<1e-12
            z=lam*D+math.sqrt(1-lam**2)*noise
            mean=lam*D@K.T;A=z@K.T+residual;innovation=A-mean
            public=np.rint(np.clip(50+10*A,20,80)).astype(int)
            if lam==1:
                baseline=public
                assert np.max(np.abs(A@B.T-D))<1e-12
                for i in range(256):
                    expected=aspects.conditional_aspects(dict(zip(TRAITS,scores[i].tolist())),f'rich-personality-aspects:{old["seed"]}:{rows[i]["uuid"]}',model)
                    assert public[i].tolist()==[expected[a] for a in aspects.ASPECTS]
            if lam==0:
                if no_link is None:no_link=A.copy()
                assert np.array_equal(A,no_link)
            pairs=[(i,j) for i in range(10) for j in range(i,10)]
            tests={'innovation_mean':screen(innovation,np.zeros(10)),
                'innovation_second_moment':screen(np.column_stack([innovation[:,i]*innovation[:,j] for i,j in pairs]),np.array([V[i,j] for i,j in pairs])),
                'domain_innovation_cross_moment':screen(np.einsum('ni,nj->nij',D-D.mean(axis=0),innovation).reshape(len(D),-1),np.zeros(50))}
            groups={}
            for y in (0,1):
                mask=history==y
                tests['history_%d_conditional_mean'%y]=screen(innovation[mask],np.zeros(10))
                groups[str(y)]={'n':int(mask.sum()),'mean':A[mask].mean(axis=0).tolist(),
                    'expected_mean':mean[mask].mean(axis=0).tolist(),'sd':A[mask].std(axis=0,ddof=1).tolist()}
            checks.append({'scenario':scenario,'lambda':lam,'checks':tests,'pass':all(t['pass'] for t in tests.values())})
            results[scenario][str(lam)]={'latent':describe(A),'display_standardized':describe((public-50)/10),
                'domain_composite_rms_difference':np.sqrt(np.mean((A@B.T-D)**2,axis=0)).tolist(),
                'changed_display_scores_fraction':float((public!=baseline).mean()),
                'mean_absolute_display_change':float(np.abs(public-baseline).mean()),
                'pair_gap_over_10_T_fraction':[(np.abs(public[:,i]-public[:,j])>10).mean().item() for i,j in aspects.DOMAIN_PAIRS.values()],
                'history_conditional':groups,
                'history_mean_contrast':(A[history==1].mean(axis=0)-A[history==0].mean(axis=0)).tolist(),
                'expected_history_mean_contrast':(mean[history==1].mean(axis=0)-mean[history==0].mean(axis=0)).tolist()}
    assert sha(cohort_path)==manifest['cohort_sha256']
    result={'version':VERSION,'n':len(rows),'aspects':aspects.ASPECTS,'domain_order':list(aspects.DOMAIN_PAIRS),
        'fixed_history_count':int(fixed_history.sum()),'fixed_subset_count':int(fixed_fraud.sum()),
        'source_matrices':{'R':R.tolist(),'B':B.tolist(),'C':C.tolist(),'K':K.tolist(),'S':S.tolist()},
        'results':results,'numerical_checks':checks,'numerical_screen_pass':all(c['pass'] for c in checks),
        'baseline_exact_public_checks':4*256,'source_sha256_unchanged':True,'bridge_strength_selected':None}
    write(OUT/'results.json',result)
    manifest.update(status='complete',result_sha256=sha(OUT/'results.json'),screen_pass=result['numerical_screen_pass'])
    write(OUT/'manifest.json',manifest)
    print(json.dumps({'n':len(rows),'baseline_checks':result['baseline_exact_public_checks'],
        'scenarios':len(checks),'pass':result['numerical_screen_pass'],'max_abs_z':max(t['max_abs_z'] for c in checks for t in c['checks'].values())}))


if __name__=='__main__':main()
