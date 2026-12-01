"""Six guarded writer calls testing optional fictional material realizations."""

import sys
from pathlib import Path

# Explicit research entry point; archived modules are outside the current src tree.
sys.path[:0] = [str(Path(__file__).resolve().parents[3]),
                str(Path(__file__).resolve().parents[3] / "src")]
from experiments.archive import archive_source_hashes
import argparse
import copy
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT=Path(__file__).resolve().parents[3]
from inference_client import GroundedClient
from rich_pipeline import StageRunner, source_code_hashes, write_fixed_json, write_json, digest
from rich_request_budget import audit_request_budget
from rich_request_representation import payload_text
from rich_styleguide import SYSTEM
from experiments.archive.rich_material_realizations import VERSION,build,restore
from rich_writer_interface import normalize_prose, validate_writer_output

RUN=ROOT/'artifacts/rich/gemma_everyday_realizations_pair3'
SOURCE=ROOT/'artifacts/rich/gemma_integrated30_fresh12_budget_recovered'
PLAN=Path(__file__).with_name('EVERYDAY_REALIZATION_PLAN_2026-11-29.md')
LIBRARY=Path(__file__).with_name('everyday_realizations_v1.json')
MODEL='nvidia/google/gemma-4-31b-it'
ARMS=('control','realizations')
NAMES=('Fredrik Björn','Maria Wallin','Lucas Eriksson')


def read(path):return json.loads(Path(path).read_text())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def body(case,arm):return case['payload'] if arm=='control' else build(case['payload'],case['source_profile'],read(LIBRARY))[0]
def messages(case,arm):return [{'role':'system','content':SYSTEM},{'role':'user','content':payload_text(body(case,arm))}]


def prepare(key):
    sources={n:(ROOT/'artifacts/rich/gemma_reconditioning_live2' if n=='Fredrik Björn' else SOURCE) for n in NAMES}
    profiles={n:next(p for p in map(json.loads,(sources[n]/'profiles.jsonl').read_text().splitlines()) if p['base']['name']==n) for n in NAMES}
    cases=[];budgets=[];client=GroundedClient(MODEL,key_file=key)
    for name in NAMES:
        p=profiles[name];ident=p['id'];path=sources[name]/'stages'/ident/'prose.attempt1.json'
        request=read(path)['receipt']['request'];payload=json.loads(request['messages'][1]['content'])
        c={'id':ident,'name':name,'source_profile':p,'source_receipt':str(path.relative_to(ROOT)),
           'source_receipt_sha256':sha(path),'source_run':str(sources[name]),'source_profiles_sha256':sha(sources[name]/'profiles.jsonl'),'payload':payload}
        assert messages(c,'control')==request['messages']
        view,ledger=build(payload,p,read(LIBRARY));assert restore(view,ledger,p,read(LIBRARY))==payload
        write_fixed_json(RUN/'derivations'/(ident+'.json'),ledger)
        for arm in ARMS:
            check=audit_request_budget(client,messages(c,arm),.7,8192)
            assert check['dispatch_allowed'] and check['max_tokens']==8192
            budgets.append({'id':ident,'arm':arm,'budget':check})
        cases.append(c)
    code=archive_source_hashes(source_code_hashes());extra={str(p.relative_to(ROOT)):sha(p) for p in (Path(__file__),PLAN,LIBRARY,ROOT/'tests/experimental/test_rich_material_realizations.py')}
    manifest={'version':VERSION,'model':MODEL,'n':3,'arms':list(ARMS),'planned_responses':6,
        'temperature':.7,'max_tokens':8192,'max_attempts':1,'cases_sha256':digest(cases),
        'source_profiles_sha256':sha(SOURCE/'profiles.jsonl'),'code_sha256':code,'extra_sha256':extra,
        'system_sha256':hashlib.sha256(SYSTEM.encode()).hexdigest(),
        'scope':'Familiar development cases; append sampled ordinary fictional expansions to existing optional notes; original text/facts/selections exact; no production/default change.'}
    for name,value in [('manifest.json',manifest),('cases.json',cases),('budget_preflight.json',budgets)]:write_fixed_json(RUN/name,value)
    for relative,expected in {**code,**extra}.items():
        target=RUN/'code_snapshot'/relative;target.parent.mkdir(parents=True,exist_ok=True)
        raw=(ROOT/relative).read_bytes();assert hashlib.sha256(raw).hexdigest()==expected
        if target.exists():assert target.read_bytes()==raw
        else:target.write_bytes(raw)
    print(json.dumps({'people':3,'planned_responses':6,'minimum_headroom':min(b['budget']['estimated_headroom'] for b in budgets)}))


def frozen():
    m,cases=read(RUN/'manifest.json'),read(RUN/'cases.json')
    assert digest(cases)==m['cases_sha256'] and sha(SOURCE/'profiles.jsonl')==m['source_profiles_sha256']
    for relative,expected in {**m['code_sha256'],**m['extra_sha256']}.items():assert sha(ROOT/relative)==sha(RUN/'code_snapshot'/relative)==expected,relative
    for c in cases:
        assert sha(ROOT/c['source_receipt'])==c['source_receipt_sha256']
        assert sha(Path(c['source_run'])/'profiles.jsonl')==c['source_profiles_sha256']
        view,ledger=build(c['payload'],c['source_profile'],read(LIBRARY));assert read(RUN/'derivations'/(c['id']+'.json'))==ledger
        assert restore(view,ledger,c['source_profile'],read(LIBRARY))==c['payload']
    return m,cases


def one(case,arm,key):
    run=RUN/'arms'/arm;ident=case['id'];failure=run/'failures'/(ident+'.json')
    if failure.exists():return read(failure)
    try:
        runner=StageRunner(run,GroundedClient(MODEL,key_file=key),recipe='rich-swedish-development-0.30')
        raw=runner.run(ident,'prose',SYSTEM,body(case,arm),validate_writer_output,temperature=.7,max_tokens=8192,max_attempts=1)
        p=copy.deepcopy(case['source_profile'])
        for k in ('review','life_audit','writer_contract','generation_contract'):p.pop(k,None)
        p.update(normalize_prose(raw),recipe=VERSION,experiment_arm=arm,assessment_status='unreviewed',
            population_certified=False,export_scope='research_material_realization_not_production_compatible',
            writing_lineage={'source_profile_sha256':digest(case['source_profile']),
                'source_run':case['source_run'],'facts_or_selection_changed':False,
                'draft_edits':build(case['payload'],case['source_profile'],read(LIBRARY))[1]['edits'] if arm=='realizations' else []})
        write_fixed_json(run/'profiles'/(ident+'.json'),p)
        return {'id':ident,'arm':arm,'status':'complete'}
    except Exception as e:
        error={'id':ident,'arm':arm,'status':'terminal_failure','type':type(e).__name__,'error':str(e)}
        write_fixed_json(failure,error);return error


def verify():
    _,cases=frozen();summary={'arms':{}}
    for arm in ARMS:
        run=RUN/'arms'/arm;profiles=[];failures=[];usage={'responses':0,'prompt_tokens':0,'completion_tokens':0,'total_tokens':0}
        for c in cases:
            ident=c['id'];folder=run/'stages'/ident;attempts=list(folder.glob('prose.attempt*.json'))
            assert len(attempts)<=1
            if attempts:
                e=read(attempts[0]);assert not e.get('reused_from')
                StageRunner.validate_saved_attempt(folder,ident,'prose',1,e,require=True)
                request=e['receipt']['request'];assert request['messages']==messages(c,arm)
                assert request['model']==MODEL and request['temperature']==.7 and request['max_tokens']==8192
                usage['responses']+=1
                for k in ('prompt_tokens','completion_tokens','total_tokens'):usage[k]+=e['receipt']['usage'][k]
            path=run/'profiles'/(ident+'.json');failure=run/'failures'/(ident+'.json')
            if failure.exists():failures.append(read(failure))
            if path.exists():
                assert not failure.exists()
                p=read(path);raw=read(folder/'prose.json')['result']
                for k,v in normalize_prose(raw).items():assert p[k]==v
                for k in ('base','initial_components','selected_components','life_record','narrative_selection','established_work'):assert p[k]==c['source_profile'][k]
                profiles.append(p)
        run.mkdir(parents=True,exist_ok=True)
        (run/'profiles.jsonl').write_text(''.join(json.dumps(p,ensure_ascii=False)+'\n' for p in profiles))
        write_json(run/'failures.json',failures)
        summary['arms'][arm]={'complete':len(profiles),'failures':failures,'usage':usage,
            'words':{p['id']:sum(len(t.split()) for t in p['texts'].values()) for p in profiles}}
    dispatches=list((RUN/'arms').glob('*/stages/*/prose.dispatch*.json'))
    pending=[str(p.relative_to(RUN)) for p in dispatches if not p.with_name(p.name.replace('.dispatch','.attempt')).exists()]
    summary['pending_dispatches']=pending
    write_json(RUN/'summary.json',summary);return summary


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--infer',action='store_true');ap.add_argument('--verify',action='store_true')
    ap.add_argument('--key-file',default='/Users/hugi/Desktop/inference-key.txt');args=ap.parse_args()
    if args.verify:print(json.dumps(verify()))
    elif args.infer:
        _,cases=frozen()
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs=[pool.submit(one,c,a,args.key_file) for c in cases for a in ARMS]
            for j in as_completed(jobs):print(json.dumps(j.result()),flush=True)
        print(json.dumps(verify()),flush=True)
    else:prepare(args.key_file)
