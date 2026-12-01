"""Bounded paired final-writing test of verified readable statistical input."""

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
from experiments.archive.rich_writer_dossier import VERSION,build,restore
from rich_writer_interface import normalize_prose, validate_writer_output

RUN=ROOT/'artifacts/rich/gemma_readable_dossier_pair3'
SOURCE=ROOT/'artifacts/rich/gemma_fiction_scope_pair3/cases.json'
PLAN=Path(__file__).with_name('READABLE_DOSSIER_PLAN_2026-11-29.md')
MODEL='nvidia/google/gemma-4-31b-it'
ARMS=('control','readable_dossier')


def read(path): return json.loads(Path(path).read_text())
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def messages(case,arm):
    body=case['payload'] if arm=='control' else build(case['payload'],case['source_profile']['selected_components'])[0]
    return [{'role':'system','content':SYSTEM},{'role':'user','content':payload_text(body)}]


def prepare(key):
    cases=read(SOURCE)
    client=GroundedClient(MODEL,key_file=key)
    budgets=[];coverage=[]
    for c in cases:
        assert sha(ROOT/c['source_receipt'])==c['source_receipt_sha256']
        original=read(ROOT/c['source_receipt'])['receipt']['request']['messages']
        assert original==messages(c,'control')
        candidate,ledger=build(c['payload'],c['source_profile']['selected_components'])
        assert restore(candidate,ledger,c['source_profile']['selected_components'])==c['payload']
        for key in c['payload']:
            if key!='statistiska_ramar': assert candidate[key]==c['payload'][key]
        write_fixed_json(RUN/'dossiers'/(c['id']+'.json'),candidate)
        write_fixed_json(RUN/'coverage'/(c['id']+'.json'),ledger)
        rows=[r for part in ('innehall','endast_kontroll') for r in c['payload']['statistiska_ramar'][part]]
        coverage.append({'id':c['id'],'statistical_rows':len(rows),
            'source_statements_scopes_and_partition_preserved':True,'all_other_payload_fields_unchanged':True,
            'life_notes':len(c['payload']['berattelsematerial']),
            'selected_anchors':len(c['payload']['prioriterade_uppgifter']),
            'full_assignment_fallbacks':[r['id'] for r in rows if r.get('projection')=='full_assignment_fallback']})
        for arm in ARMS:
            b=audit_request_budget(client,messages(c,arm),.7,8192)
            assert b['dispatch_allowed'] and not b['messages_truncated'] and not b['output_allowance_reduced']
            budgets.append({'id':c['id'],'arm':arm,'budget':b})
    assert sum(c['statistical_rows'] for c in coverage)==366
    code=archive_source_hashes(source_code_hashes())
    extra={str(p.relative_to(ROOT)):sha(p) for p in (Path(__file__),PLAN)}
    manifest={'version':VERSION,'model':MODEL,'n':3,'arms':list(ARMS),'planned_responses':6,
        'temperature':.7,'max_tokens':8192,'max_attempts':1,
        'system_sha256':hashlib.sha256(SYSTEM.encode()).hexdigest(),
        'cases_sha256':digest(cases),'source_cases_sha256':sha(SOURCE),
        'code_sha256':code,'extra_sha256':extra,
        'scope':'Familiar development people; readable statistical frame with verified semantic coverage; no production activation.'}
    for name,value in [('manifest.json',manifest),('cases.json',cases),('coverage.json',coverage),('budget_preflight.json',budgets)]:
        write_fixed_json(RUN/name,value)
    for relative,expected in {**code,**extra}.items():
        target=RUN/'code_snapshot'/relative
        target.parent.mkdir(parents=True,exist_ok=True)
        raw=(ROOT/relative).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==expected
        if target.exists(): assert target.read_bytes()==raw
        else: target.write_bytes(raw)
    print(json.dumps({'people':3,'planned_responses':6,'statistical_rows_preserved':366,
        'minimum_headroom':min(b['budget']['estimated_headroom'] for b in budgets)}))


def frozen():
    m,cases=read(RUN/'manifest.json'),read(RUN/'cases.json')
    assert digest(cases)==m['cases_sha256'] and sha(SOURCE)==m['source_cases_sha256']
    assert hashlib.sha256(SYSTEM.encode()).hexdigest()==m['system_sha256']
    for relative,expected in {**m['code_sha256'],**m['extra_sha256']}.items():
        assert sha(ROOT/relative)==sha(RUN/'code_snapshot'/relative)==expected,relative
    for c in cases: assert sha(ROOT/c['source_receipt'])==c['source_receipt_sha256']
    return m,cases


def one(case,arm,key):
    run=RUN/'arms'/arm;ident=case['id']
    failure=run/'failures'/(ident+'.json')
    if failure.exists():return read(failure)
    try:
        body=case['payload'] if arm=='control' else build(case['payload'],case['source_profile']['selected_components'])[0]
        runner=StageRunner(run,GroundedClient(MODEL,key_file=key),recipe='rich-swedish-development-0.30')
        raw=runner.run(ident,'prose',SYSTEM,body,validate_writer_output,
                       temperature=.7,max_tokens=8192,max_attempts=1)
        p=copy.deepcopy(case['source_profile'])
        for k in ('review','life_audit','writer_contract','generation_contract'):p.pop(k,None)
        p.update(normalize_prose(raw),recipe=VERSION,experiment_arm=arm,
            assessment_status='unreviewed',population_certified=False,
            export_scope='research_readable_dossier_not_production_compatible',
            writing_lineage={'source_profile_sha256':digest(case['source_profile']),
                'source_run':case['source_run'],'facts_or_selection_changed':False})
        write_fixed_json(run/'profiles'/(ident+'.json'),p)
        return {'id':ident,'arm':arm,'status':'complete'}
    except Exception as e:
        error={'id':ident,'arm':arm,'status':'terminal_failure','type':type(e).__name__,'error':str(e)}
        write_fixed_json(failure,error);return error


def verify():
    _,cases=frozen()
    summary={'arms':{}}
    for arm in ARMS:
        run=RUN/'arms'/arm;profiles=[];failures=[]
        usage={'responses':0,'prompt_tokens':0,'completion_tokens':0,'total_tokens':0}
        for c in cases:
            ident=c['id'];folder=run/'stages'/ident
            attempts=list(folder.glob('prose.attempt*.json'))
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
                for k in ('base','initial_components','selected_components','life_record','narrative_selection','established_work'):
                    assert p[k]==c['source_profile'][k]
                profiles.append(p)
        run.mkdir(parents=True,exist_ok=True)
        (run/'profiles.jsonl').write_text(''.join(json.dumps(p,ensure_ascii=False)+'\n' for p in profiles))
        write_json(run/'failures.json',failures)
        summary['arms'][arm]={'complete':len(profiles),'failures':failures,'usage':usage,
            'words':{p['id']:sum(len(t.split()) for t in p['texts'].values()) for p in profiles}}
    write_json(RUN/'summary.json',summary)
    return summary


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--infer',action='store_true');ap.add_argument('--verify',action='store_true')
    ap.add_argument('--key-file',default='/Users/hugi/Desktop/inference-key.txt')
    args=ap.parse_args()
    if args.verify:print(json.dumps(verify()))
    elif args.infer:
        _,cases=frozen()
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs=[pool.submit(one,c,a,args.key_file) for c in cases for a in ARMS]
            for j in as_completed(jobs):print(json.dumps(j.result()),flush=True)
        print(json.dumps(verify()),flush=True)
    else:prepare(args.key_file)
