"""Authored material transfer diagnostic using the unchanged real writer stage."""
import argparse
import copy
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'src'))
from inference_client import GroundedClient
from rich_pipeline import StageRunner, digest, source_code_hashes, write_fixed_json, write_json
from rich_request_budget import audit_request_budget
from rich_request_representation import payload_text
from rich_styleguide import SYSTEM
from rich_writer_interface import normalize_prose, validate_writer_output
from rich_material import choose_entrypoint
from rich_salience import _hash as detail_hash

VERSION='authored-material-transfer-0.1'
MODEL='nvidia/google/gemma-4-31b-it'
STAGE_RECIPE='rich-swedish-development-0.28'
ARMS=('control','enriched')
BASELINE=ROOT/'artifacts/rich/gemma_v1_targeted17_check'
PLAN=Path(__file__).with_name('MATERIAL_ENRICHMENT_PLAN_2026-11-29.md')
EDITS=Path(__file__).with_name('material_enrichment_edits.json')
IDS=('9f0b631d7ac580aa1345b6fd0b5a0ee0','6def08c10a9353711fd04ba74a761e5e','9155bca38a801fbe2650717a65b0be49')


def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def enrich(profile,payload,edits):
    """Edit only declared fictional text; refresh mirrors without reselection."""
    p,q=copy.deepcopy(profile),copy.deepcopy(payload);changes=[]
    selected_entry=profile['entrypoint_plan']['selected']['detail_id']
    notes={d['id']:d for d in p['life_record']['details']}
    visible={d['id']:d for d in q['berattelsematerial']}
    if not edits or not set(edits)<=set(notes)&set(visible):raise ValueError('Unknown or hidden detail edit')
    for ident,edit in edits.items():
        if ident==selected_entry:raise ValueError('The chosen entrypoint must remain unchanged')
        if notes[ident]['origin']!='fictional_elaboration':raise ValueError('Only fictional notes may be enriched')
        if set(edit)!={'text','reason'} or not all(isinstance(v,str) and v.strip() for v in edit.values()):
            raise ValueError('An edit needs text and a compatibility reason')
        old=notes[ident]['text'];new=edit['text']
        assert visible[ident]['text']==old and new!=old
        notes[ident]['text']=new;visible[ident]['text']=new
        changes.append({'id':ident,'old_text':old,'new_text':new,'reason':edit['reason'],
                        'origin':'authored_compatible_fiction_not_empirical'})
    passages=p['narrative_selection']['passages']
    for item in passages['candidates']:
        ident=item['id'].removeprefix('detail:')
        if item['id'].startswith('detail:') and ident in edits:
            assert item['content']==next(c['old_text'] for c in changes if c['id']==ident)
            item['content']=notes[ident]['text'];item['detail_hash']=detail_hash(notes[ident])
    passages['selected']=[copy.deepcopy(x) for x in passages['candidates'] if x['selected']]
    ep=choose_entrypoint(p['life_record'],p['id'],profile['entrypoint_plan']['seed'])
    assert {k:v for k,v in ep.items() if k!='life_sha256'}=={
        k:v for k,v in profile['entrypoint_plan'].items() if k!='life_sha256'}
    p['entrypoint_plan']=ep
    # Invert the declared edits to prove that no other writer input changed.
    restored=copy.deepcopy(q)
    for d in restored['berattelsematerial']:
        if d['id'] in edits:d['text']=next(c['old_text'] for c in changes if c['id']==d['id'])
    assert restored==payload
    assert p['narrative_selection']['anchors']==profile['narrative_selection']['anchors']
    for old,new in zip(profile['narrative_selection']['passages']['candidates'],passages['candidates']):
        assert {k:v for k,v in old.items() if k not in ('content','detail_hash')}=={
            k:v for k,v in new.items() if k not in ('content','detail_hash')}
    return p,q,changes


def prepare(out):
    edits=read(EDITS);cases=[];budgets=[]
    client=GroundedClient(MODEL,key_file='/Users/hugi/Desktop/inference-key.txt')
    source_profiles={p['id']:p for p in map(json.loads,(BASELINE/'profiles.jsonl').read_text().splitlines())}
    for ident in IDS:
        p=source_profiles[ident]
        accepted=read(BASELINE/'stages'/ident/'prose.json')
        n=accepted['validation_attempts'][-1]['attempt']
        path=BASELINE/'stages'/ident/('prose.attempt'+str(n)+'.json')
        receipt=read(path);request=receipt['receipt']['request']
        assert request['model']==MODEL and request['messages'][0]['content']==SYSTEM
        payload=json.loads(request['messages'][1]['content'])
        for k,v in normalize_prose(accepted['result']).items():assert p[k]==v
        enhanced,changed,log=enrich(p,payload,edits['people'][ident])
        case={'id':ident,'source_profile':p,'source_receipt':receipt,'source_receipt_sha256':sha(path),
              'source_run':str(BASELINE),'source_user_content':request['messages'][1]['content'],
              'profiles':{'control':p,'enriched':enhanced},'payloads':{'control':payload,'enriched':changed},'changes':log}
        cases.append(case)
        for arm in ARMS:
            messages=[{'role':'system','content':SYSTEM},{'role':'user','content':payload_text(case['payloads'][arm])}]
            budget=audit_request_budget(client,messages,.7,8192)
            assert budget and budget['dispatch_allowed']
            budgets.append({'arm':arm,'id':ident,'budget':budget})
    code=source_code_hashes();extra={str(p.relative_to(ROOT)):sha(p) for p in (Path(__file__),PLAN,EDITS)}
    m={'version':VERSION,'model':MODEL,'stage_recipe':STAGE_RECIPE,'n':3,'seed':2026112996,
       'planned_response_n':6,'max_tokens':8192,'temperature':.7,'max_attempts':1,
       'development_selection':{'selected_ids':list(IDS)},'arms':list(ARMS),
       'code_sha256':code,'extra_sha256':extra,'cases_sha256':digest(cases),
       'writer_system_sha256':hashlib.sha256(SYSTEM.encode()).hexdigest(),
       'scope':'Authored-material transfer diagnostic, not an automated life generator or production export.'}
    out.mkdir(parents=True,exist_ok=True)
    for name,value in [('manifest.json',m),('cases.json',cases),('budget_preflight.json',budgets),('prompts.json',{'writer':SYSTEM})]:
        write_fixed_json(out/name,value)
    for arm in ARMS:write_fixed_json(out/'arms'/arm/'manifest.json',{**m,'arm':arm})
    for relative,expected in {**code,**extra}.items():
        p=out/'code_snapshot'/relative;p.parent.mkdir(parents=True,exist_ok=True);raw=(ROOT/relative).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==expected
        if p.exists():assert p.read_bytes()==raw
        else:p.write_bytes(raw)
    print(json.dumps({'prepared_people':3,'edits':sum(len(c['changes']) for c in cases),'planned_responses':6,
         'minimum_context_headroom':min(b['budget']['estimated_headroom'] for b in budgets)}))


def verify(out):
    m,cases=read(out/'manifest.json'),read(out/'cases.json');source_code_hashes.cache_clear()
    assert m['cases_sha256']==digest(cases) and m['code_sha256']==source_code_hashes()
    assert m['writer_system_sha256']==hashlib.sha256(SYSTEM.encode()).hexdigest()
    for rel,h in {**m['code_sha256'],**m['extra_sha256']}.items():
        assert sha(ROOT/rel)==h==sha(out/'code_snapshot'/rel)
    for c in cases:
        p,q,log=enrich(c['source_profile'],json.loads(c['source_user_content']),read(EDITS)['people'][c['id']])
        assert c['profiles']['control']==c['source_profile']
        assert c['payloads']['control']==json.loads(c['source_user_content'])
        assert c['profiles']['enriched']==p and c['payloads']['enriched']==q and c['changes']==log
    return m,cases


def one(out,arm,c,key):
    run=out/'arms'/arm;failure=run/'failures'/(c['id']+'.json')
    if failure.exists():return read(failure)
    try:
        raw=StageRunner(run,GroundedClient(MODEL,key_file=key),recipe=STAGE_RECIPE).run(
            c['id'],'prose',SYSTEM,c['payloads'][arm],validate_writer_output,temperature=.7,max_tokens=8192,max_attempts=1)
        p=copy.deepcopy(c['profiles'][arm])
        for k in ('review','life_audit','writer_contract','generation_contract'):p.pop(k,None)
        p.update(normalize_prose(raw),recipe=VERSION,writer_style='swedish-guide-v1',experiment_arm=arm,
                 assessment_status='unreviewed',population_certified=False,
                 export_scope='research_only_not_production_compatible',
                 material_lineage={'source_run':str(BASELINE),'changes':c['changes'] if arm=='enriched' else [],
                                   'source_profile_sha256':digest(c['source_profile'])})
        write_fixed_json(run/'profiles'/(c['id']+'.json'),p)
        return {'arm':arm,'id':c['id'],'status':'complete'}
    except Exception as e:
        result={'arm':arm,'id':c['id'],'status':'terminal_failure','error':str(e),'type':type(e).__name__}
        write_fixed_json(failure,result);return result


def summarize(out):
    m,cases=verify(out);result={'usage':{'responses':0,'prompt_tokens':0,'completion_tokens':0,'total_tokens':0},'arms':{}}
    for arm in ARMS:
        run=out/'arms'/arm;profiles=[];failures=[]
        runner=StageRunner(run,GroundedClient(MODEL,key_file='/Users/hugi/Desktop/inference-key.txt'),recipe=STAGE_RECIPE)
        for c in cases:
            p=run/'profiles'/(c['id']+'.json');f=run/'failures'/(c['id']+'.json')
            if p.exists():profiles.append(read(p))
            if f.exists():failures.append(read(f))
            folder=run/'stages'/c['id']
            for path in folder.glob('prose.attempt*.json'):
                assert path.name=='prose.attempt1.json'
                e=read(path);runner.validate_saved_attempt(folder,c['id'],'prose',1,e)
                assert not e.get('reused_from')
                req=e['receipt']['request'];assert req['messages']==[
                    {'role':'system','content':SYSTEM},{'role':'user','content':payload_text(c['payloads'][arm])}]
                result['usage']['responses']+=1
                for k in ('prompt_tokens','completion_tokens','total_tokens'):result['usage'][k]+=e['receipt']['usage'][k]
        (run/'profiles.jsonl').write_text(''.join(json.dumps(p,ensure_ascii=False)+'\n' for p in profiles))
        write_json(run/'failures.json',failures)
        result['arms'][arm]={'complete':len(profiles),'failures':failures,
           'words':{p['id']:sum(len(t.split()) for t in p['texts'].values()) for p in profiles}}
    write_json(out/'summary.json',result);return result


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--infer',action='store_true');ap.add_argument('--verify',action='store_true');ap.add_argument('--key-file',type=Path)
    a=ap.parse_args()
    if a.verify:print(json.dumps(summarize(a.output)));return
    if not a.infer:prepare(a.output);return
    if not a.key_file:ap.error('--infer requires --key-file')
    m,cases=verify(a.output)
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs=[pool.submit(one,a.output,arm,c,a.key_file) for c in cases for arm in ARMS]
        for job in as_completed(jobs):print(json.dumps(job.result()),flush=True)
    print(json.dumps(summarize(a.output)),flush=True)


if __name__=='__main__':main()
