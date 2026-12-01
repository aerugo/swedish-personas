"""Frozen twelve-call scope experiment using the actual guarded runner."""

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
from concurrent.futures import ThreadPoolExecutor,as_completed

ROOT=Path(__file__).resolve().parents[3]
import rich_pipeline as pipeline
from experiments.archive import rich_focused_material as task
from inference_client import GroundedClient
from rich_request_budget import audit_request_budget
from rich_request_representation import payload_text
from rich_run_inputs import freeze_hashes

SOURCE=ROOT/'artifacts/rich/gemma_current30_fresh20_verified'
RUN=ROOT/'artifacts/rich/gemma_focused_material4_v1'
PLAN=Path(__file__).with_name('FOCUSED_MATERIAL_PLAN_2026-11-30.md')
MODEL='nvidia/google/gemma-4-31b-it'
CASES=((2,'board_games'),(3,'archive'),(12,'crafts'),(19,'digital_games'))


def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def client():return GroundedClient(MODEL,key_file='/Users/hugi/Desktop/inference-key.txt',timeout=240,
    enable_thinking=False,max_transport_attempts=1)
def messages(c,a):return [{'role':'system','content':task.SYSTEM},
    {'role':'user','content':payload_text(c['payloads'][a])}]


def input_check(c):
    whole=c['payloads']['whole_person'];full=c['payloads']['focus_full'];reduced=c['payloads']['focus_reduced']
    comparable=copy.deepcopy(full);comparable.pop('fokus');assert comparable==whole
    comparable=copy.deepcopy(reduced);comparable['statistiska_ramar']['items']=full['statistiska_ramar']['items']
    assert comparable==full
    complete={r['id']:r for r in full['statistiska_ramar']['items']}
    for r in reduced['statistiska_ramar']['items']:assert r==complete[r['id']]
    original=next(x['value'] for x in c['source_profile']['selected_components'] if x['id']=='personality_bfas_aspects')
    assert len(original)==10
    for a in task.ARMS:
        assert c['payloads'][a]==task.build(c['source_profile'],c['focus'],a)[0]
        rows=c['payloads'][a]['statistiska_ramar']['items']
        assert next(x['value'] for x in rows if x['id']=='personality_bfas_aspects')==original
    assert set(c['scope']['focus_reduced']['omitted_ids']) <= task.OPTIONAL_ACTIVITY_IDS
    return {'id':c['id'],'factual_differences':'only declared removed activity rows',
        'full_rows':len(complete),'retained_rows':len(reduced['statistiska_ramar']['items']),
        'omitted_ids':c['scope']['focus_reduced']['omitted_ids'],'all_ten_aspects_equal':True}


def prepare():
    if RUN.exists():raise ValueError('Refusing to overwrite an existing run')
    profiles=[json.loads(s) for s in (SOURCE/'profiles.jsonl').read_text().splitlines()]
    cases=[];checks=[];budgets=[]
    for index,focus in CASES:
        p=profiles[index];values={a:task.build(p,focus,a) for a in task.ARMS}
        c={'index':index,'id':p['id'],'focus':focus,'source_profile':p,
           'payloads':{a:v[0] for a,v in values.items()},'scope':{a:v[1] for a,v in values.items()}}
        checks.append(input_check(c))
        for a in task.ARMS:
            raw={'alternativ':[{'text':' '.join(['Teknisk']*70)}]}
            with tempfile.TemporaryDirectory(prefix='focused-material-preflight-') as folder:
                mock=client();seen=[]
                def chat(msgs,**options):
                    seen.append(msgs)
                    return {'text':json.dumps(raw,ensure_ascii=False),'model':MODEL,
                        'request':{'model':MODEL,'messages':msgs,**options,'stream':False,'chat_template_kwargs':{'enable_thinking':False}},
                        'transport_config':mock.transport_config(),'http_attempts':1}
                mock.chat=chat
                answer=pipeline.StageRunner(Path(folder),mock,recipe=pipeline.RECIPE).run(
                    p['id'],'material',task.SYSTEM,c['payloads'][a],task.validate,temperature=.7,
                    max_tokens=task.LIMIT,max_attempts=1,validation_policy=task.VERSION)
                assert answer==raw and seen==[messages(c,a)]
            budget=audit_request_budget(client(),messages(c,a),.7,task.LIMIT);assert budget['dispatch_allowed']
            budgets.append({'id':p['id'],'arm':a,'budget':budget})
        cases.append(c)
    order=[(i,a) for i in range(4) for a in task.ARMS];random.Random(2026113008).shuffle(order)
    pipeline.source_code_hashes.cache_clear();code=archive_source_hashes(pipeline.source_code_hashes())
    extra={str(p.relative_to(ROOT)):sha(p) for p in (Path(__file__),PLAN,ROOT/'tests/experimental/test_rich_focused_material.py')}
    sources={name:sha(SOURCE/name) for name in ('profiles.jsonl','sampled.json','registry.json')}
    manifest={'version':task.VERSION,'model':MODEL,'max_calls':12,'max_stage_attempts':1,'max_transport_attempts':1,
        'temperature':.7,'thinking':False,'max_tokens':task.LIMIT,'request_order':order,'system_sha256':pipeline.digest(task.SYSTEM),
        'cases_sha256':pipeline.digest(cases),'code_sha256':code,'extra_sha256':extra,'source_sha256':sources,
        'scope':'Four known adults, diagnostic activity foci, no full biographies or production activation'}
    for name,value in [('manifest',manifest),('cases',cases),('scope_audit',checks),('budget_preflight',budgets)]:
        pipeline.write_fixed_json(RUN/(name+'.json'),value)
    freeze_hashes(ROOT,RUN/'code_snapshot',{**code,**extra});freeze_hashes(SOURCE,RUN/'source_snapshot',sources)
    print(json.dumps({'cases':4,'calls':12,'offline_dispatches':12,'rows':checks,
        'minimum_headroom':min(b['budget']['estimated_headroom'] for b in budgets)}))


def frozen():
    m,cs=read(RUN/'manifest.json'),read(RUN/'cases.json');assert pipeline.digest(cs)==m['cases_sha256']
    for rel,h in {**m['code_sha256'],**m['extra_sha256']}.items():assert sha(ROOT/rel)==sha(RUN/'code_snapshot'/rel)==h,rel
    for rel,h in m['source_sha256'].items():assert sha(SOURCE/rel)==sha(RUN/'source_snapshot'/rel)==h,rel
    for c in cs:input_check(c)
    return m,cs


def one(c,a):
    out=RUN/a;ident=c['id'];folder=out/'stages'/ident
    done,bad=out/'materials'/f'{ident}.json',out/'failures'/f'{ident}.json'
    if done.exists():return {'id':ident,'arm':a,'status':'already_complete'}
    if bad.exists():return read(bad)
    if list(folder.glob('*.dispatch*.json')):raise RuntimeError('Existing dispatch requires inspection; no redispatch')
    try:
        raw=pipeline.StageRunner(out,client(),recipe=pipeline.RECIPE).run(ident,'material',task.SYSTEM,c['payloads'][a],
            task.validate,temperature=.7,max_tokens=task.LIMIT,max_attempts=1,validation_policy=task.VERSION)
        pipeline.write_fixed_json(done,{'id':ident,'arm':a,'focus':c['focus'],'result':raw,
            'scope_sha256':pipeline.digest(c['scope'][a])})
        return {'id':ident,'arm':a,'status':'complete'}
    except Exception as exc:
        failed={'id':ident,'arm':a,'status':'failed','error':str(exc),'retry':'none; preserved'}
        pipeline.write_fixed_json(bad,failed);return failed


def verify():
    _,cs=frozen();materials=[];failures=[];unknown=[];count=0
    usage={a:{k:0 for k in ('responses','http_attempts','prompt_tokens','completion_tokens','total_tokens','reasoning_tokens')} for a in task.ARMS}
    for c in cs:
        for a in task.ARMS:
            out=RUN/a;folder=out/'stages'/c['id']
            done,bad=out/'materials'/f"{c['id']}.json",out/'failures'/f"{c['id']}.json"
            if done.exists():
                m=read(done);assert not task.validate(m['result'])
                assert m['result']==read(folder/'material.json')['result']
                assert m['scope_sha256']==pipeline.digest(c['scope'][a]);materials.append(m)
            if bad.exists():failures.append(read(bad))
            dispatches=list(folder.glob('material.dispatch*.json'));assert len(dispatches)<=1;count+=len(dispatches)
            paths=list(folder.glob('material.attempt*.json'));assert len(paths)<=1
            if dispatches and not paths:unknown.append(str(folder.relative_to(RUN)))
            for path in paths:
                env=read(path);pipeline.StageRunner.validate_saved_attempt(folder,c['id'],'material',1,env,require=True)
                r=env['receipt'];req=r['request']
                assert req['messages']==messages(c,a) and req['model']==MODEL
                assert req['max_tokens']==task.LIMIT and req['temperature']==.7 and req['chat_template_kwargs']=={'enable_thinking':False}
                assert r['http_attempts']==1 and r['transport_config']['max_attempts']==1
                assert json.loads(r['raw_response'])==r['response'] and r['response']['choices'][0]['message']['content']==r['text']
                if done.exists():
                    assert r['response']['choices'][0]['finish_reason']=='stop' and pipeline.parse_json(r['text'])==read(done)['result']
                usage[a]['responses']+=1;usage[a]['http_attempts']+=r['http_attempts']
                for k in ('prompt_tokens','completion_tokens','total_tokens'):usage[a][k]+=r['usage'][k]
                usage[a]['reasoning_tokens']+=r['usage'].get('completion_tokens_details',{}).get('reasoning_tokens',0)
    result={'completed':len(materials),'expected':12,'dispatch_count':count,'failures':failures,'unknown_provider_outcomes':unknown,
        'usage':usage,'status':'complete' if len(materials)==12 else 'incomplete','literary_acceptance':'not assessed by this verification'}
    pipeline.write_json(RUN/'materials.json',materials);pipeline.write_json(RUN/'verification.json',result)
    print(json.dumps({k:v for k,v in result.items() if k!='failures'}))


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
