"""Twelve-call frozen material screen; actual client/runner with no quality retries."""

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
import random
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT=Path(__file__).resolve().parents[3]
import rich_pipeline as pipeline
from experiments.archive import rich_material_sampling as task
from inference_client import GroundedClient
from rich_request_budget import audit_request_budget
from rich_request_representation import payload_text
from rich_run_inputs import freeze_hashes

SOURCE=ROOT/'artifacts/rich/gemma_current30_fresh20_verified'
RUN=ROOT/'artifacts/rich/gemma_compact_material4_v1'
PLAN=Path(__file__).with_name('COMPACT_MATERIAL_PLAN_2026-11-30.md')
CANDIDATE=Path(__file__).with_name('COMPACT_MATERIAL_SAMPLING_CANDIDATE_2026-11-30.md')
MODEL='nvidia/google/gemma-4-31b-it'
INDICES=(2,3,12,19)
SEED=2026113006


def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def client():return GroundedClient(MODEL,key_file='/Users/hugi/Desktop/inference-key.txt',timeout=240,
    enable_thinking=False,max_transport_attempts=1)
def messages(c,arm):return [{'role':'system','content':task.SYSTEM},
    {'role':'user','content':payload_text(c['payloads'][arm])}]
def validator(arm):return lambda raw:task.validate(raw,arm)


def prepare():
    if RUN.exists():raise ValueError('Refusing to overwrite existing run')
    profiles=[json.loads(s) for s in (SOURCE/'profiles.jsonl').read_text().splitlines()]
    cases=[];checks=[];budgets=[]
    for index in INDICES:
        p=profiles[index]
        c={'index':index,'id':p['id'],'source_profile':p,'payloads':{a:task.payload(p,a) for a in task.ARMS}}
        for arm in task.ARMS:
            facts=copy.deepcopy(c['payloads'][arm]);facts.pop('uppgift')
            ref=copy.deepcopy(c['payloads']['direct']);ref.pop('uppgift')
            assert facts==ref
            aspects=next(x['value'] for x in p['selected_components'] if x['id']=='personality_bfas_aspects')
            assert len(aspects)==10
            assert next(x['value'] for x in facts['statistiska_ramar']['items'] if x['id']=='personality_bfas_aspects')==aspects
            raw={'alternativ':[{'text':' '.join([word]*70)} for word in (['Teknisk'] if arm=='direct' else ['Första','Andra','Tredje'])]}
            if arm=='weighted_set':
                for x,w in zip(raw['alternativ'],(.2,.3,.5)):x['vikt']=w
            with tempfile.TemporaryDirectory(prefix='compact-material-preflight-') as folder:
                mock=client();seen=[]
                def chat(msgs,**options):
                    seen.append(msgs)
                    return {'text':json.dumps(raw,ensure_ascii=False),'model':MODEL,
                        'request':{'model':MODEL,'messages':msgs,**options,'stream':False,
                            'chat_template_kwargs':{'enable_thinking':False}},
                        'transport_config':mock.transport_config(),'http_attempts':1}
                mock.chat=chat
                result=pipeline.StageRunner(Path(folder),mock,recipe=pipeline.RECIPE).run(
                    p['id'],'material',task.SYSTEM,c['payloads'][arm],validator(arm),temperature=.7,
                    max_tokens=task.LIMITS[arm],max_attempts=1,validation_policy=task.VERSION+'/'+arm)
                assert result==raw and seen==[messages(c,arm)]
            budget=audit_request_budget(client(),messages(c,arm),.7,task.LIMITS[arm])
            assert budget['dispatch_allowed']
            budgets.append({'id':p['id'],'arm':arm,'budget':budget})
            checks.append({'id':p['id'],'arm':arm,'same_facts':True,'aspects':10,'offline_actual_dispatch':True})
        cases.append(c)
    order=[(i,a) for i in range(4) for a in task.ARMS];random.Random(2026113007).shuffle(order)
    pipeline.source_code_hashes.cache_clear();code=archive_source_hashes(pipeline.source_code_hashes())
    extra={str(p.relative_to(ROOT)):sha(p) for p in (Path(__file__),PLAN,CANDIDATE,ROOT/'tests/experimental/test_rich_material_sampling.py')}
    sources={f:sha(SOURCE/f) for f in ('profiles.jsonl','sampled.json','registry.json')}
    manifest={'version':task.VERSION,'model':MODEL,'selection_seed':SEED,'request_order':order,
        'max_calls':12,'max_stage_attempts':1,'max_transport_attempts':1,'temperature':.7,'thinking':False,
        'limits':task.LIMITS,'system_sha256':pipeline.digest(task.SYSTEM),'cases_sha256':pipeline.digest(cases),
        'code_sha256':code,'extra_sha256':extra,'source_sha256':sources,
        'scope':'Development material only; no full biographies and no production adoption'}
    for name,value in [('manifest',manifest),('cases',cases),('budget_preflight',budgets),('offline_preflight',checks)]:
        pipeline.write_fixed_json(RUN/(name+'.json'),value)
    freeze_hashes(ROOT,RUN/'code_snapshot',{**code,**extra});freeze_hashes(SOURCE,RUN/'source_snapshot',sources)
    print(json.dumps({'cases':4,'calls':12,'offline_dispatches':12,
        'minimum_headroom':min(b['budget']['estimated_headroom'] for b in budgets)}))


def frozen():
    m,cs=read(RUN/'manifest.json'),read(RUN/'cases.json')
    assert pipeline.digest(cs)==m['cases_sha256']
    for rel,h in {**m['code_sha256'],**m['extra_sha256']}.items():
        assert sha(ROOT/rel)==sha(RUN/'code_snapshot'/rel)==h,rel
    for rel,h in m['source_sha256'].items():
        assert sha(SOURCE/rel)==sha(RUN/'source_snapshot'/rel)==h,rel
    for c in cs:
        for arm in task.ARMS:assert c['payloads'][arm]==task.payload(c['source_profile'],arm)
    return m,cs


def one(c,arm):
    out=RUN/arm;ident=c['id'];folder=out/'stages'/ident
    done,bad=out/'materials'/f'{ident}.json',out/'failures'/f'{ident}.json'
    if done.exists():return {'id':ident,'arm':arm,'status':'already_complete'}
    if bad.exists():return read(bad)
    if list(folder.glob('*.dispatch*.json')):raise RuntimeError('Existing dispatch needs inspection; no automatic redispatch')
    try:
        raw=pipeline.StageRunner(out,client(),recipe=pipeline.RECIPE).run(ident,'material',task.SYSTEM,c['payloads'][arm],
            validator(arm),temperature=.7,max_tokens=task.LIMITS[arm],max_attempts=1,validation_policy=task.VERSION+'/'+arm)
        receipt=task.select(raw,arm,ident,SEED)
        pipeline.write_fixed_json(done,{'id':ident,'arm':arm,'result':raw,'selection':receipt})
        return {'id':ident,'arm':arm,'status':'complete','candidates':len(raw['alternativ'])}
    except Exception as err:
        failure={'id':ident,'arm':arm,'status':'failed','error':str(err),'retry':'none; preserved'}
        pipeline.write_fixed_json(bad,failure);return failure


def verify():
    _,cs=frozen();materials=[];failures=[];unknown=[];checks=[]
    usage={a:{k:0 for k in ('responses','http_attempts','prompt_tokens','completion_tokens','total_tokens','reasoning_tokens')} for a in task.ARMS}
    for c in cs:
        for arm in task.ARMS:
            out=RUN/arm;folder=out/'stages'/c['id']
            good,bad=out/'materials'/f"{c['id']}.json",out/'failures'/f"{c['id']}.json"
            if good.exists():
                m=read(good);assert m['selection']==task.select(m['result'],arm,c['id'],SEED)
                assert m['result']==read(folder/'material.json')['result'];materials.append(m)
            if bad.exists():failures.append(read(bad))
            paths=list(folder.glob('material.attempt*.json'));assert len(paths)<=1
            if not paths and list(folder.glob('material.dispatch*.json')):unknown.append(str(folder.relative_to(RUN)))
            for path in paths:
                env=read(path);pipeline.StageRunner.validate_saved_attempt(folder,c['id'],'material',1,env,require=True)
                r=env['receipt'];req=r['request']
                assert req['messages']==messages(c,arm) and req['model']==MODEL
                assert req['max_tokens']==task.LIMITS[arm] and req['temperature']==.7
                assert req['chat_template_kwargs']=={'enable_thinking':False}
                assert r['http_attempts']==1 and r['transport_config']['max_attempts']==1
                assert json.loads(r['raw_response'])==r['response']
                assert r['response']['choices'][0]['message']['content']==r['text']
                if good.exists():
                    assert r['response']['choices'][0]['finish_reason']=='stop'
                    assert pipeline.parse_json(r['text'])==read(good)['result']
                usage[arm]['responses']+=1;usage[arm]['http_attempts']+=r['http_attempts']
                for k in ('prompt_tokens','completion_tokens','total_tokens'):usage[arm][k]+=r['usage'][k]
                usage[arm]['reasoning_tokens']+=r['usage'].get('completion_tokens_details',{}).get('reasoning_tokens',0)
                checks.append(arm+'/'+c['id'])
    result={'complete_cells':len(materials),'expected_cells':12,'candidate_count':sum(len(m['result']['alternativ']) for m in materials),
        'failures':failures,'unknown_dispatches':unknown,'usage':usage,'verified_receipts':checks,
        'status':'complete' if len(materials)==12 else 'incomplete','quality_acceptance':'not assessed by this audit'}
    pipeline.write_json(RUN/'materials.json',materials);pipeline.write_json(RUN/'verification.json',result)
    print(json.dumps({k:v for k,v in result.items() if k not in ('verified_receipts','failures')}))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=('prepare','run','verify'));args=parser.parse_args()
    if args.action=='prepare':prepare()
    elif args.action=='verify':verify()
    else:
        m,cs=frozen()
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures=[pool.submit(one,cs[i],a) for i,a in m['request_order']]
            for f in as_completed(futures):print(json.dumps(f.result()),flush=True)
        verify()


if __name__=='__main__':main()
