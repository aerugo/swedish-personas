"""Fixed factual inputs, fresh paired writer calls, one metadata projection."""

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

ROOT = Path(__file__).resolve().parents[3]
from inference_client import GroundedClient
from rich_pipeline import StageRunner, digest, source_code_hashes, write_fixed_json, write_json
from rich_request_budget import audit_request_budget
from rich_request_representation import payload_text
from rich_styleguide import SYSTEM
from experiments.archive.rich_writer_focus import VERSION, project, restore
from rich_writer_interface import normalize_prose, validate_writer_output

MODEL = 'nvidia/google/gemma-4-31b-it'
RECIPE = 'rich-swedish-development-0.30'
ARMS = ('control', 'inclusion')
PLAN = Path(__file__).with_name('INCLUSION_FRAMING_PLAN_2026-11-29.md')
CASES = (
    ('artifacts/rich/identity_selection04_recovered', 'f56209a4faa10d770ae897142d89fc48'),
    ('artifacts/rich/history29_pilot3', 'ea11e2534dd45235052221161652bfbb'),
    ('artifacts/rich/history29_pilot3', 'eb4ea6baecefaabc944263ea55381df0'),
)


def read(path): return json.loads(Path(path).read_text())
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def verify_content(control, candidate, removed):
    assert restore(candidate, removed) == control
    for key in ('givna_forhallanden', 'statistiska_ramar', 'writer_interface_version'):
        assert candidate[key] == control[key]
    notes = [(x['id'], x['text'], x['anchor_ids'], x['prioriterad']) for x in control['berattelsematerial']]
    assert notes == [(x['id'],x['text'],x['anchor_ids'],x['prioriterad']) for x in candidate['berattelsematerial']]
    priorities = [{k:v for k,v in x.items() if k!='reason'} for x in control['prioriterade_uppgifter']]
    assert priorities == candidate['prioriterade_uppgifter']


def prepare(out, key):
    client = GroundedClient(MODEL, key_file=key)
    cases, budgets = [], []
    for relative, ident in CASES:
        source = ROOT/relative
        profile = next(p for p in map(json.loads,(source/'profiles.jsonl').read_text().splitlines()) if p['id']==ident)
        final = read(source/'stages'/ident/'prose.json')
        number = final['validation_attempts'][-1]['attempt']
        path = source/'stages'/ident/('prose.attempt%d.json'%number)
        envelope = read(path); request = envelope['receipt']['request']
        assert request['model']==MODEL and request['messages'][0]['content']==SYSTEM
        assert request['temperature']==.7 and request['max_tokens']==8192
        control = json.loads(request['messages'][1]['content'])
        assert payload_text(control)==request['messages'][1]['content']
        candidate, removed = project(control)
        verify_content(control,candidate,removed)
        assert len(next(a['value'] for a in profile['selected_components'] if a['id']=='personality_bfas_aspects'))==10
        case = {'id':ident,'source_profile':profile,'source_run':relative,
            'source_receipt':str(path.relative_to(ROOT)),'source_receipt_sha256':sha(path),
            'payloads':{'control':control,'inclusion':candidate},'removed_metadata':removed}
        cases.append(case)
        for arm in ARMS:
            messages=[{'role':'system','content':SYSTEM},{'role':'user','content':payload_text(case['payloads'][arm])}]
            budget=audit_request_budget(client,messages,.7,8192)
            assert budget['dispatch_allowed'] and not budget['messages_truncated'] and not budget['output_allowance_reduced']
            budgets.append({'id':ident,'arm':arm,'budget':budget})
    code=archive_source_hashes(source_code_hashes())
    extra={str(p.relative_to(ROOT)):sha(p) for p in (Path(__file__),PLAN)}
    manifest={'version':VERSION,'stage_recipe':RECIPE,'model':MODEL,'n':3,'arms':list(ARMS),
        'planned_responses':6,'max_attempts':1,'max_tokens':8192,'temperature':.7,
        'code_sha256':code,'extra_sha256':extra,'cases_sha256':digest(cases),
        'system_sha256':hashlib.sha256(SYSTEM.encode()).hexdigest(),
        'scope':'Fixed-person development comparison. Research writer projection; no production activation or population acceptance.'}
    for name,value in [('manifest.json',manifest),('cases.json',cases),('budget_preflight.json',budgets)]:
        write_fixed_json(out/name,value)
    for relative,expected in {**code,**extra}.items():
        target=out/'code_snapshot'/relative; target.parent.mkdir(parents=True,exist_ok=True)
        raw=(ROOT/relative).read_bytes(); assert hashlib.sha256(raw).hexdigest()==expected
        if target.exists(): assert target.read_bytes()==raw
        else: target.write_bytes(raw)
    print(json.dumps({'people':len(cases),'planned_responses':6,
        'minimum_context_headroom':min(b['budget']['estimated_headroom'] for b in budgets),
        'unchanged_notes':[len(c['payloads']['control']['berattelsematerial']) for c in cases],
        'unchanged_anchor_counts':[len(c['payloads']['control']['prioriterade_uppgifter']) for c in cases]}))


def frozen(out):
    manifest,cases=read(out/'manifest.json'),read(out/'cases.json')
    assert digest(cases)==manifest['cases_sha256']
    for relative,expected in {**manifest['code_sha256'],**manifest['extra_sha256']}.items():
        assert sha(ROOT/relative)==expected==sha(out/'code_snapshot'/relative),relative
    for c in cases:
        assert sha(ROOT/c['source_receipt'])==c['source_receipt_sha256']
        actual=read(ROOT/c['source_receipt'])['receipt']['request']
        assert json.loads(actual['messages'][1]['content'])==c['payloads']['control']
        assert actual['messages'][0]['content']==SYSTEM
        assert project(c['payloads']['control'])==(c['payloads']['inclusion'],c['removed_metadata'])
        verify_content(c['payloads']['control'],c['payloads']['inclusion'],c['removed_metadata'])
    return manifest,cases


def one(out, arm, case, key):
    run=out/'arms'/arm; ident=case['id']; failure=run/'failures'/(ident+'.json')
    if failure.exists(): return read(failure)
    try:
        raw=StageRunner(run,GroundedClient(MODEL,key_file=key),recipe=RECIPE).run(
            ident,'prose',SYSTEM,case['payloads'][arm],validate_writer_output,
            temperature=.7,max_tokens=8192,max_attempts=1)
        p=copy.deepcopy(case['source_profile'])
        for k in ('review','life_audit','writer_contract','generation_contract'):p.pop(k,None)
        p.update(normalize_prose(raw),recipe=VERSION,experiment_arm=arm,
            assessment_status='unreviewed',population_certified=False,
            export_scope='research_projection_not_production_compatible',
            framing_lineage={'source_profile_sha256':digest(case['source_profile']),
                'source_run':case['source_run'],'opening_directive_applied':arm=='control',
                'selection_decisions_changed':False,'metadata_projection':VERSION if arm=='inclusion' else None})
        write_fixed_json(run/'profiles'/(ident+'.json'),p)
        return {'id':ident,'arm':arm,'status':'complete'}
    except Exception as error:
        record={'id':ident,'arm':arm,'status':'terminal_failure','type':type(error).__name__,'error':str(error)}
        write_fixed_json(failure,record);return record


def summarize(out):
    manifest,cases=frozen(out)
    result={'arms':{},'usage':{'responses':0,'prompt_tokens':0,'completion_tokens':0,'total_tokens':0}}
    for arm in ARMS:
        run=out/'arms'/arm; profiles=[]; failures=[]
        for c in cases:
            path=run/'profiles'/(c['id']+'.json');failure=run/'failures'/(c['id']+'.json')
            if path.exists(): profiles.append(read(path))
            if failure.exists(): failures.append(read(failure))
            folder=run/'stages'/c['id']
            for path in folder.glob('prose.attempt*.json'):
                assert path.name=='prose.attempt1.json'
                envelope=read(path);assert not envelope.get('reused_from')
                StageRunner.validate_saved_attempt(folder,c['id'],'prose',1,envelope,require=True)
                receipt=envelope['receipt'];request=receipt['request']
                assert request['messages']==[{'role':'system','content':SYSTEM},
                    {'role':'user','content':payload_text(c['payloads'][arm])}]
                assert request['max_tokens']==8192 and request['temperature']==.7
                result['usage']['responses']+=1
                for key in ('prompt_tokens','completion_tokens','total_tokens'):
                    result['usage'][key]+=receipt['usage'][key]
        run.mkdir(parents=True,exist_ok=True)
        (run/'profiles.jsonl').write_text(''.join(json.dumps(p,ensure_ascii=False)+'\n' for p in profiles))
        write_json(run/'failures.json',failures)
        result['arms'][arm]={'complete':len(profiles),'failures':failures,
            'words':{p['id']:sum(len(t.split()) for t in p['texts'].values()) for p in profiles}}
    write_json(out/'summary.json',result);return result


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--run',type=Path,required=True)
    ap.add_argument('--infer',action='store_true');ap.add_argument('--verify',action='store_true')
    ap.add_argument('--key-file',default='/Users/hugi/Desktop/inference-key.txt');a=ap.parse_args()
    if a.verify: print(json.dumps(summarize(a.run)));return
    if not a.infer: prepare(a.run,a.key_file);return
    _,cases=frozen(a.run)
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs=[pool.submit(one,a.run,arm,c,a.key_file) for c in cases for arm in ARMS]
        for job in as_completed(jobs):print(json.dumps(job.result()),flush=True)
    print(json.dumps(summarize(a.run)),flush=True)


if __name__=='__main__': main()
