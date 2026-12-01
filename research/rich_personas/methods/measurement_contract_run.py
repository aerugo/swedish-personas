"""Bounded fixed-core comparison through the actual guarded life/writer runner."""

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
from experiments.archive import rich_life_account as material
import rich_pipeline as pipeline
import rich_styleguide as guide
from inference_client import GroundedClient
from rich_context import project_components
from experiments.archive.rich_measurement_contracts import annotate, remove
from rich_material_references import CORE_KEYS
from rich_request_budget import audit_request_budget
from rich_request_representation import payload_text
from rich_run_inputs import freeze_hashes
from rich_salience import passage_selection
from rich_writer_interface import validate_writer_output, normalize_prose

SOURCE=ROOT/'artifacts/rich/gemma_current30_fresh20_verified'
RUN=ROOT/'artifacts/rich/gemma_measurement_contract_pair3_v2'
PLAN=Path(__file__).with_name('MEASUREMENT_CONTRACT_PLAN_2026-11-30.md')
MODEL='nvidia/google/gemma-4-31b-it'
VERSION='measurement-contract-comparison-0.1'
ARMS=('control','typed')

def read(path):return json.loads(Path(path).read_text())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def client():return GroundedClient(MODEL,key_file='/Users/hugi/Desktop/inference-key.txt',timeout=300,enable_thinking=False)
def messages(system,payload):return [{'role':'system','content':system},{'role':'user','content':payload_text(payload)}]
def validator(c):
    return lambda result:material.validate_result(result,c['row'],c['profile']['selected_components'],c['core'],'notes',c['profile']['established_work'])

def writer_payload(c,life,arm):
    p=c['profile'];anchors=c['anchors']
    passages=passage_selection(c['row']['id'],life,anchors,variant_seed=anchors['variant_seed'])
    payload=guide.build_payload(p['base'],p['selected_components'],life,anchors,passages,
        established_work=p['established_work'],precise=True,scope_clarifications=True)
    if arm=='typed':
        old=payload['statistiska_ramar']
        payload['statistiska_ramar'],_=annotate(old,p['selected_components'])
        assert remove(payload['statistiska_ramar'])==old
    return payload,passages

def prepare():
    if RUN.exists():raise ValueError('Run already exists; do not overwrite predeclared inputs')
    profiles=[json.loads(s) for s in (SOURCE/'profiles.jsonl').read_text().splitlines()]
    rows={r['id']:r for r in read(SOURCE/'sampled.json')}
    cases=[];budgets=[]
    pipeline.StageRunner(RUN/'preflight',client(),recipe=pipeline.RECIPE)
    for i in (0,16,19):
        p=profiles[i];r=rows[p['id']];core={k:copy.deepcopy(p['life_record'][k]) for k in CORE_KEYS}
        c={'row':r,'profile':p,'core':core,'anchors':p['narrative_selection']['anchors']}
        fixture={'details':copy.deepcopy(p['life_record']['details']),'major_attribute_additions':[]}
        assert not validator(c)(fixture),validator(c)(fixture)
        base=material.life_payload(r,p['selected_components'],c['anchors'],core,p['established_work'])
        base['components']=project_components(p['selected_components'],p['base']['grounded_dossier']['population_reference_year'],precise=True,scope_clarifications=True)
        if p.get('temperament_tolkning') is not None:
            base['temperament_tolkning']=p['temperament_tolkning']['skiss']
        c['system']=material.life_system('notes');c['payloads']={}
        for arm in ARMS:
            payload=copy.deepcopy(base)
            if arm=='typed':
                payload['components'],c['measurement_receipt']=annotate(base['components'],p['selected_components'])
                assert remove(payload['components'])==base['components']
            c['payloads'][arm]=payload
            for stage,system,data in [('life',c['system'],payload),('writer_fixture',guide.SYSTEM,writer_payload(c,p['life_record'],arm)[0])]:
                b=audit_request_budget(client(),messages(system,data),.7,8192)
                assert b['dispatch_allowed'],b
                budgets.append({'id':p['id'],'arm':arm,'stage':stage,'budget':b})
        cases.append(c)
    pipeline.source_code_hashes.cache_clear();code=archive_source_hashes(pipeline.source_code_hashes())
    extra={str(path.relative_to(ROOT)):sha(path) for path in (Path(__file__),PLAN)}
    manifest={'version':VERSION,'model':MODEL,'cases_sha256':pipeline.digest(cases),
              'source_sha256':{name:sha(SOURCE/name) for name in ['profiles.jsonl','sampled.json','registry.json']},
              'code_sha256':code,'extra_sha256':extra,'max_calls':12,'max_attempts':1,
              'max_tokens':8192,'temperature':.7,'enable_thinking':False,'fresh_evaluation':False}
    for name,value in [('cases.json',cases),('manifest.json',manifest),('budget_preflight.json',budgets)]:pipeline.write_fixed_json(RUN/name,value)
    freeze_hashes(ROOT,RUN/'code_snapshot',{**code,**extra})
    print(json.dumps({'prepared':3,'arms':list(ARMS),'max_calls':12,'minimum_fixture_headroom':min(b['budget']['estimated_headroom'] for b in budgets)}))

def frozen():
    m=read(RUN/'manifest.json');cases=read(RUN/'cases.json')
    assert pipeline.digest(cases)==m['cases_sha256']
    for rel,value in {**m['code_sha256'],**m['extra_sha256']}.items():assert sha(ROOT/rel)==sha(RUN/'code_snapshot'/rel)==value,rel
    for name,value in m['source_sha256'].items():assert sha(SOURCE/name)==value,name
    return cases

def one(c,arm):
    ident=c['row']['id'];out=RUN/arm;done=out/'profiles'/f'{ident}.json';failed=out/'failures'/f'{ident}.json'
    if done.exists():return {'id':ident,'arm':arm,'status':'already_complete'}
    if failed.exists():return read(failed)
    if list((out/'stages'/ident).glob('*.dispatch*.json')):raise RuntimeError('Inspect existing dispatch before resuming')
    runner=pipeline.StageRunner(out,client(),recipe=pipeline.RECIPE)
    try:
        raw=runner.run(ident,'life',c['system'],c['payloads'][arm],validator(c),
            temperature=.7,max_tokens=8192,max_attempts=1,validation_policy=VERSION)
        life=material.assemble_life(c['core'],raw,'notes')
        payload,passages=writer_payload(c,life,arm)
        pipeline.write_fixed_json(out/'stages'/ident/'writer_payload.json',payload)
        prose=runner.run(ident,'prose',guide.SYSTEM,payload,validate_writer_output,
            temperature=.7,max_tokens=8192,max_attempts=1,validation_policy=VERSION)
        p=copy.deepcopy(c['profile']);p.update(normalize_prose(prose))
        p.update(life_record=life,recipe=VERSION,experimental_arm=arm,assessment_status='unreviewed',
            population_certified=False,generation_contract=None,export_scope='research_only_not_production_compatible',
            narrative_selection={'anchors':c['anchors'],'passages':passages})
        p['experimental_lineage']={'fixed_core_sha256':pipeline.digest(c['core']),'source_profile_sha256':pipeline.digest(c['profile'])}
        pipeline.write_fixed_json(done,p)
        result={'id':ident,'name':p['base']['name'],'arm':arm,'status':'complete'}
    except Exception as exc:
        result={'id':ident,'arm':arm,'status':'failed','error':str(exc),'retry':'none; retained'}
        pipeline.write_fixed_json(failed,result)
    return result

def run():
    cases=frozen()
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs=[pool.submit(one,c,arm) for c in cases for arm in ARMS]
        for f in as_completed(jobs):print(json.dumps(f.result(),ensure_ascii=False),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['prepare','run']);args=parser.parse_args()
    prepare() if args.action=='prepare' else run()
