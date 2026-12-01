"""Frozen, bounded R25 diagnostic using the actual inference client and runner."""
import argparse
import copy
import hashlib
import json
import random
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'src'))
import rich_pipeline as pipeline
import rich_perspective_eval as task
from inference_client import GroundedClient
from rich_request_budget import audit_request_budget
from rich_request_representation import payload_text
from rich_run_inputs import freeze_hashes

SOURCE = ROOT/'artifacts/rich/gemma_current30_fresh20_verified'
RUN = ROOT/'artifacts/rich/gemma_perspective_source4_v1'
EVIDENCE = Path(__file__).parent/'lund_meroppet_2026-11-30'
PLAN = Path(__file__).with_name('PERSPECTIVE_PLAN_2026-11-30.md')
MODEL = 'nvidia/google/gemma-4-31b-it'
INDICES = (2,3,12,19)
LIMIT = 1600
SOURCE_BRIEF = {
    'titel':'Meröppet, Folkbiblioteken i Lund',
    'url':'https://folkbiblioteken.lund.se/mer%C3%B6ppet',
    'sammanfattning':
        'I Lund finns bibliotek som går att använda även utanför bemannad tid. '
        'För att få egen tillgång behöver man ha fyllt 18 år, besöka ett bemannat '
        'bibliotek med legitimation och bibliotekskort, få en genomgång och skriva '
        'ett avtal. Vid entrén används bibliotekskort eller personnummer tillsammans '
        'med pinkod. Man kan bland annat låna och lämna tillbaka i automater, '
        'hämta reservationer, läsa, studera och använda dator eller trådlöst nät. '
        'Fjärrlån och tv-spel kräver bemannad tid. Den som behöver personalens '
        'hjälp får komma när biblioteket är bemannat. Tiderna varierar mellan '
        'biblioteken; exempelvis har Dalby meröppet 07–22 alla dagar. '
        'Tillfälliga ändringar kan förekomma.',
    'avgransning':'Beskrivningen säger inget om nedskärningar eller att bemannad tid ska tas bort. '
        'Frågan gäller hypotetiskt liknande tillgång nära personen. Personaåldern är fryst.'}


def read(path): return json.loads(Path(path).read_text())
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def client(): return GroundedClient(MODEL, key_file='/Users/hugi/Desktop/inference-key.txt',
    timeout=240, enable_thinking=False, max_transport_attempts=1)
def messages(payload): return [{'role':'system','content':task.SYSTEM},
                              {'role':'user','content':payload_text(payload)}]


def prepare():
    if RUN.exists(): raise ValueError('Refusing to overwrite an existing experiment')
    receipt = read(EVIDENCE/'receipt.json')
    assert receipt['sha256'] == sha(EVIDENCE/'source.html')
    profiles = [json.loads(s) for s in (SOURCE/'profiles.jsonl').read_text().splitlines()]
    cases, budgets = [], []
    for index in INDICES:
        profile = profiles[index]
        case = {'index':index,'id':profile['id'],'profile':profile,
                'payloads':{arm:task.payload(profile,SOURCE_BRIEF,arm) for arm in task.ARMS}}
        with tempfile.TemporaryDirectory(prefix='perspective-preflight-') as temp:
            mock = client(); seen = []
            response = {'svar':'Det här är en teknisk provtext för att kontrollera att rätt '
                'underlag når den avsedda processen och att svaret sparas utan ändringar. '
                'Den används endast i ett lokalt test och är varken ett intervjusvar '
                'från en person eller en bedömning av bibliotekets tjänst.'}
            def chat(request_messages, **settings):
                seen.append(request_messages)
                return {'text':json.dumps(response,ensure_ascii=False),'model':MODEL,
                    'request':{'model':MODEL,'messages':request_messages,**settings,'stream':False,
                               'chat_template_kwargs':{'enable_thinking':False}},'transport_config':mock.transport_config(),
                    'http_attempts':1}
            mock.chat = chat
            for arm in task.ARMS:
                value = pipeline.StageRunner(Path(temp)/arm,mock,recipe=pipeline.RECIPE).run(
                    profile['id'],'perspective',task.SYSTEM,case['payloads'][arm],task.validate,
                    temperature=.7,max_tokens=LIMIT,max_attempts=1,validation_policy=task.VERSION)
                assert value == response and seen[-1] == messages(case['payloads'][arm])
                budget = audit_request_budget(client(),messages(case['payloads'][arm]),.7,LIMIT)
                assert budget['dispatch_allowed']
                budgets.append({'id':profile['id'],'arm':arm,'budget':budget})
        for arm in task.ARMS:
            assert case['payloads'][arm]['kalla'] == SOURCE_BRIEF
            assert case['payloads'][arm]['fraga'] == task.QUESTION
        bio = copy.deepcopy(case['payloads']['biography']); bio.pop('biografi')
        assert bio == case['payloads']['statistics']
        cases.append(case)
    order = [(i,a) for i in range(len(cases)) for a in task.ARMS]
    random.Random(2026113005).shuffle(order)
    pipeline.source_code_hashes.cache_clear(); code = pipeline.source_code_hashes()
    extra_paths = [Path(__file__), PLAN, EVIDENCE/'source.html', EVIDENCE/'receipt.json']
    extra = {str(p.relative_to(ROOT)):sha(p) for p in extra_paths}
    sources = {name:sha(SOURCE/name) for name in ('profiles.jsonl','sampled.json','registry.json')}
    manifest = {'version':task.VERSION,'model':MODEL,'max_stage_attempts':1,
        'max_transport_attempts':1,'max_calls':12,'max_tokens':LIMIT,'temperature':.7,
        'enable_thinking':False,'request_order':order,'cases_sha256':pipeline.digest(cases),
        'source_sha256':sources,'code_sha256':code,'extra_sha256':extra,
        'source_brief':SOURCE_BRIEF,'source_brief_sha256':pipeline.digest(SOURCE_BRIEF),
        'system_sha256':pipeline.digest(task.SYSTEM),'fresh_evaluation':False,
        'scope':'Four familiar adults, one hypothetical task, one response per condition; no biography generation'}
    for name,value in (('manifest',manifest),('cases',cases),('budget_preflight',budgets)):
        pipeline.write_fixed_json(RUN/(name+'.json'),value)
    freeze_hashes(ROOT,RUN/'code_snapshot',{**code,**extra})
    freeze_hashes(SOURCE,RUN/'source_snapshot',sources)
    print(json.dumps({'prepared':len(cases),'calls':12,
        'minimum_headroom':min(b['budget']['estimated_headroom'] for b in budgets)}))


def frozen():
    manifest, cases = read(RUN/'manifest.json'),read(RUN/'cases.json')
    assert manifest['cases_sha256'] == pipeline.digest(cases)
    for name,expected in {**manifest['code_sha256'],**manifest['extra_sha256']}.items():
        assert sha(ROOT/name) == sha(RUN/'code_snapshot'/name) == expected, name
    for name,expected in manifest['source_sha256'].items():
        assert sha(SOURCE/name) == sha(RUN/'source_snapshot'/name) == expected, name
    return manifest,cases


def one(case,arm):
    output = RUN/arm; ident = case['id']
    done,bad = output/'answers'/f'{ident}.json',output/'failures'/f'{ident}.json'
    if done.exists(): return {'id':ident,'arm':arm,'status':'already_complete'}
    if bad.exists(): return read(bad)
    folder = output/'stages'/ident
    if list(folder.glob('*.dispatch*.json')):
        raise RuntimeError('Existing dispatch requires inspection; no automatic redispatch')
    try:
        result = pipeline.StageRunner(output,client(),recipe=pipeline.RECIPE).run(
            ident,'perspective',task.SYSTEM,case['payloads'][arm],task.validate,
            temperature=.7,max_tokens=LIMIT,max_attempts=1,validation_policy=task.VERSION)
        saved = {'id':ident,'arm':arm,'answer':result['svar'],
                 'payload_sha256':pipeline.digest(case['payloads'][arm])}
        pipeline.write_fixed_json(done,saved)
        return {'id':ident,'arm':arm,'status':'complete','words':len(result['svar'].split())}
    except Exception as error:
        result = {'id':ident,'arm':arm,'status':'failed','error':str(error),'retry':'none; preserved'}
        pipeline.write_fixed_json(bad,result)
        return result


def verify():
    manifest,cases = frozen(); answers=[]; failures=[]; checks=[]
    usage={'responses':0,'prompt_tokens':0,'completion_tokens':0,'total_tokens':0,'http_attempts':0}
    for c in cases:
        for arm in task.ARMS:
            output=RUN/arm; folder=output/'stages'/c['id']
            good,bad=output/'answers'/f"{c['id']}.json",output/'failures'/f"{c['id']}.json"
            if bad.exists():failures.append(read(bad))
            if good.exists():
                answer=read(good);stage=read(folder/'perspective.json')
                assert answer['answer']==stage['result']['svar'] and not task.validate(stage['result'])
                assert answer['payload_sha256']==pipeline.digest(c['payloads'][arm]); answers.append(answer)
            paths=list(folder.glob('perspective.attempt*.json'))
            assert len(paths)<=1
            for path in paths:
                env=read(path)
                pipeline.StageRunner.validate_saved_attempt(folder,c['id'],'perspective',1,env,require=True)
                rec=env['receipt'];req=rec['request']
                assert req['messages']==messages(c['payloads'][arm])
                assert req['model']==MODEL and req['max_tokens']==LIMIT and req['temperature']==.7
                assert req['chat_template_kwargs']=={'enable_thinking':False}
                assert rec['http_attempts']==1 and rec['transport_config']['max_attempts']==1
                assert rec['response']['choices'][0]['finish_reason']=='stop'
                usage['responses']+=1;usage['http_attempts']+=rec['http_attempts']
                for key in ('prompt_tokens','completion_tokens','total_tokens'):
                    usage[key]+=rec.get('usage',{}).get(key,0)
                checks.append(arm+'/'+c['id']+': exact input, receipt, response and HTTP budget')
    summary={'complete_answers':len(answers),'expected_answers':12,'failures':failures,
        'usage':usage,'checks':checks,'status':'complete' if len(answers)==12 else 'incomplete',
        'semantic_acceptance':'not established by this verification'}
    pipeline.write_json(RUN/'answers.json',answers);pipeline.write_json(RUN/'verification.json',summary)
    print(json.dumps({k:v for k,v in summary.items() if k not in ('checks','failures')},ensure_ascii=False))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=('prepare','run','verify'))
    args=parser.parse_args()
    if args.action=='prepare':prepare()
    elif args.action=='verify':verify()
    else:
        manifest,cases=frozen()
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs=[pool.submit(one,cases[i],a) for i,a in manifest['request_order']]
            for job in as_completed(jobs):print(json.dumps(job.result(),ensure_ascii=False),flush=True)
        verify()


if __name__=='__main__':main()
