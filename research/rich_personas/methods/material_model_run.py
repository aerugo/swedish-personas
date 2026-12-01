"""Compare upstream models with fixed facts and the same Gemma prose writer."""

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
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = Path(__file__).resolve().parents[3]
from experiments.archive import rich_life_account as material
import rich_pipeline as pipeline
import rich_styleguide as guide
from inference_client import GroundedClient, NVIDIA_URL
from rich_material import choose_entrypoint
from rich_relationships import life_prompt, validate_interpretation
from rich_request_budget import audit_request_budget
from rich_request_representation import payload_text
from rich_run_inputs import freeze_hashes
from rich_temperament_aspects import LIFE_APPENDIX
from rich_writer_interface import normalize_prose

VERSION = 'fixed-core-material-models-0.1'
RECIPE = 'rich-swedish-development-0.28'
LIFE_STAGE_RECIPE = 'rich-swedish-development-0.24'
SOURCE = ROOT/'artifacts/rich/gemma_joint28_matched3'
PLAN = Path(__file__).with_name('MATERIAL_MODEL_PLAN_2026-11-29.md')
CATALOG = Path(__file__).with_name('nvidia_material_model_catalog_2026-11-29.json')
MODELS = {'gemma':'nvidia/google/gemma-4-31b-it', 'qwen':'nvidia/qwen/qwen3-5-397b-a17b'}
IDS = ('013bbc7a712af8a0b98ffdea5c02aa11','14f7ca61cdb4beae6a3dae1903b4c1b6','ef1fed232ad9ad508452b72d443a7220')
ARMS = tuple(MODELS)


def read(p): return json.loads(Path(p).read_text())
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def client(arm, key=None):
    return GroundedClient(MODELS[arm], key_file=key or '/Users/hugi/Desktop/inference-key.txt',
                          timeout=240, enable_thinking=False if arm == 'qwen' else None)


def messages(case):
    return [{'role':'system','content':case['system']},
            {'role':'user','content':payload_text(case['payload'])}]


def prepare(out):
    if out.exists() and any(out.iterdir()): raise ValueError('Use a new empty output directory')
    rows={r['id']:r for r in read(SOURCE/'sampled.json')}; cases=[]; budgets=[]
    sources={n:sha(SOURCE/n) for n in ('manifest.json','sampled.json','registry.json')}
    catalog={m['id']:m for m in read(CATALOG)}
    for model in MODELS.values(): assert model in catalog
    for ident in IDS:
        pfile=SOURCE/'profiles'/(ident+'.json'); p=read(pfile)
        first=SOURCE/'stages'/ident/'life.attempt1.json'
        sources[str(pfile.relative_to(SOURCE))]=sha(pfile)
        sources[str(first.relative_to(SOURCE))]=sha(first)
        original=read(first)['receipt']['request']
        payload=json.loads(original['messages'][1]['content'])
        core={k:copy.deepcopy(p['life_record'][k]) for k in material.CORE_KEYS}
        payload['fixed_core']=core
        system=material.life_system('notes').replace('base:-id', 'base: följt av en faktisk nyckel, exempelvis base:background eller base:kommun')
        system+='\n\n'+life_prompt(p['relationship_context'])+'\n\n'+LIFE_APPENDIX
        aspects=next(c['value'] for c in p['selected_components'] if c['id']=='personality_bfas_aspects')
        assert len(aspects)==10 and payload['temperament_tolkning']==p['temperament_tolkning']['skiss']
        c={'id':ident,'row':rows[ident],'source_profile':p,'fixed_core':core,'payload':payload,'system':system}
        old={'details':p['life_record']['details'],'major_attribute_additions':[]}
        assert not material.validate_result(old,rows[ident],p['selected_components'],core,'notes',p['established_work'])
        assert material.validate_result({**old,'household':{}},rows[ident],p['selected_components'],core,'notes',p['established_work'])
        # Exercise the real dispatch/validation path without a network request.
        for arm in ARMS:
            probe=client(arm); recorded=[]
            def offline_chat(request_messages, **settings):
                recorded.append((request_messages,settings))
                request={'model':probe.model,'messages':request_messages,**settings,'stream':False}
                if probe.enable_thinking is not None:request['chat_template_kwargs']={'enable_thinking':probe.enable_thinking}
                return {'text':json.dumps(old,ensure_ascii=False),'model':probe.model,'request':request}
            probe.chat=offline_chat
            with tempfile.TemporaryDirectory(prefix='personas-material-contract-') as folder:
                result=pipeline.StageRunner(folder,probe,recipe=LIFE_STAGE_RECIPE).run(ident,'life',system,payload,
                    lambda raw:material.validate_result(raw,rows[ident],p['selected_components'],core,'notes',p['established_work']),
                    temperature=.7,max_tokens=8192,max_attempts=1)
                assert result==old and len(recorded)==1 and recorded[0][0]==messages(c)
        for arm in ARMS:
            budget=audit_request_budget(client(arm),messages(c),.7,8192)
            if arm=='gemma': assert budget and budget['dispatch_allowed']
            else:
                size=sum(len(m['content'].encode()) for m in messages(c))
                budget={'method':'UTF-8 message bytes + 2048 template reserve; uncalibrated upper-bound screen',
                        'message_bytes':size,'template_reserve':2048,'max_tokens':8192,
                        'catalog_input_limit':catalog[MODELS[arm]]['max_input_tokens'],
                        'dispatch_allowed':size+2048+8192<catalog[MODELS[arm]]['max_input_tokens'],
                        'provider_exact':False}
                assert budget['dispatch_allowed']
            budgets.append({'arm':arm,'id':ident,'budget':budget})
        cases.append(c)
    pipeline.source_code_hashes.cache_clear(); code=archive_source_hashes(pipeline.source_code_hashes())
    extra={str(p.relative_to(ROOT)):sha(p) for p in (Path(__file__),PLAN,CATALOG)}
    manifest={'version':VERSION,'recipe':RECIPE,'life_stage_recipe':LIFE_STAGE_RECIPE,'models':MODELS,'writer_model':MODELS['gemma'],
              'ids':list(IDS),'max_attempts':1,'max_tokens':8192,'temperature':.7,'narrative_seed':0,
              'planned_response_limit':12,'code_sha256':code,'extra_sha256':extra,'source_sha256':sources,
              'cases_sha256':pipeline.digest(cases),'source':str(SOURCE),'writer_system_sha256':sha(ROOT/'src/rich_styleguide.py'),
              'scope':'Research comparison; fixed core, shared facts and ten aspects; no production export or defaults.'}
    pipeline.write_fixed_json(out/'manifest.json',manifest)
    pipeline.write_fixed_json(out/'cases.json',cases)
    pipeline.write_fixed_json(out/'budget_preflight.json',budgets)
    freeze_hashes(ROOT,out/'code_snapshot',{**code,**extra}); freeze_hashes(SOURCE,out/'source_snapshot',sources)
    for arm in ARMS: pipeline.write_fixed_json(out/'arms'/arm/'manifest.json',{**manifest,'arm':arm})
    print(json.dumps({'prepared':len(cases),'response_limit':12,'gemma_minimum_headroom':min(x['budget']['estimated_headroom'] for x in budgets if x['arm']=='gemma')}))


def frozen(out):
    m,cases=read(out/'manifest.json'),read(out/'cases.json');pipeline.source_code_hashes.cache_clear()
    assert m['code_sha256']==archive_source_hashes(pipeline.source_code_hashes()) and m['cases_sha256']==pipeline.digest(cases)
    for rel,h in {**m['code_sha256'],**m['extra_sha256']}.items(): assert sha(ROOT/rel)==h==sha(out/'code_snapshot'/rel)
    for rel,h in m['source_sha256'].items(): assert sha(SOURCE/rel)==h==sha(out/'source_snapshot'/rel)
    return m,cases


def one(out,arm,c,key):
    run=out/'arms'/arm; ident=c['id']; folder=run/'stages'/ident
    done=run/'profiles'/(ident+'.json');fail=run/'failures'/(ident+'.json')
    if done.exists():return {'arm':arm,'id':ident,'status':'already_complete'}
    if fail.exists():return read(fail)
    if list(folder.glob('*.dispatch*.json')):raise RuntimeError('Existing dispatch requires investigation, not replay: '+str(folder))
    p=c['source_profile']
    try:
        def validate(raw):
            errors=material.validate_result(raw,c['row'],p['selected_components'],c['fixed_core'],'notes',p['established_work'])
            if not errors:errors+=validate_interpretation(material.assemble_life(c['fixed_core'],raw,'notes'),p['relationship_context'])
            return errors
        raw=pipeline.StageRunner(run,client(arm,key),recipe=LIFE_STAGE_RECIPE).run(ident,'life',c['system'],c['payload'],validate,
              temperature=.7,max_tokens=8192,max_attempts=1)
        life=material.assemble_life(c['fixed_core'],raw,'notes')
        pipeline.write_fixed_json(folder/'life_record.json',life)
        ep=choose_entrypoint(life,ident,0)
        prose=pipeline.write_person_prose(c['row'],p['selected_components'],life,run,client('gemma',key),
            narrative_seed=0,writer_style='swedish-guide-v1',anchors=p['narrative_selection']['anchors'],
            established_work=p['established_work'],entrypoint=ep,precise=True,relationship_context=True,
            recipe=RECIPE,writer_max_attempts=1)
        result=copy.deepcopy(p)
        result.update(prose,recipe=VERSION,life_record=life,entrypoint_plan=ep,life_audit=None,
            life_field_diagnostics=pipeline.life_field_diagnostics(life),
            family_diagnostics=pipeline.family_diagnostics(life,p['base'],p['selected_components'],require_timeline_shape=True),
            experimental_arm=arm,life_model=MODELS[arm],writer_model=MODELS['gemma'],
            assessment_status='development_reading_pending',population_certified=False,
            generation_contract=None,export_scope='research_only_not_production_compatible',
            material_lineage={'source':str(SOURCE),'fixed_core_sha256':pipeline.digest(c['fixed_core']),
                              'new_stages':['life','prose'],'old_notes_and_prose_sent':False})
        pipeline.write_fixed_json(done,result)
        return {'arm':arm,'id':ident,'status':'complete'}
    except Exception as exc:
        value={'arm':arm,'id':ident,'status':'failed','error':str(exc),'policy':'Preserved without retry or replacement'}
        pipeline.write_fixed_json(fail,value);return value


def summarize(out):
    m,cases=frozen(out);summary={'arms':{},'usage':dict(responses=0,prompt_tokens=0,completion_tokens=0,total_tokens=0),
                              'unknown_dispatches':[],'attempts':[]}
    for arm in ARMS:
        run=out/'arms'/arm; profiles=[]; failures=[]
        for c in cases:
            p=run/'profiles'/(c['id']+'.json');f=run/'failures'/(c['id']+'.json');folder=run/'stages'/c['id']
            if p.exists():
                profile=read(p);profiles.append(profile)
                assert profile['base']==c['source_profile']['base'] and profile['selected_components']==c['source_profile']['selected_components']
                for k in material.CORE_KEYS:
                    if k!='major_attributes': assert profile['life_record'][k]==c['fixed_core'][k]
                assert profile['personality_joint_receipt']==c['source_profile']['personality_joint_receipt']
                assert normalize_prose(read(folder/'prose.json')['result'])=={k:profile[k] for k in ('texts','skills_and_expertise_list','hobbies_and_interests_list')}
                assert profile['life_record']==material.assemble_life(c['fixed_core'],read(folder/'life.json')['result'],'notes')
            if f.exists():failures.append(read(f))
            for path in folder.glob('*.attempt*.json'):
                stage=path.name.split('.')[0];assert path.name==stage+'.attempt1.json' and stage in ('life','prose')
                env=read(path);pipeline.StageRunner.validate_saved_attempt(folder,c['id'],stage,1,env,require=True)
                assert not env.get('reused_from');receipt=env['receipt'];req=receipt['request']
                assert req['temperature']==.7 and req['max_tokens']==8192
                assert req['model']==(MODELS[arm] if stage=='life' else MODELS['gemma'])
                if stage=='life': assert req['messages']==messages(c)
                else: assert req['messages'][0]['content']==guide.SYSTEM
                summary['usage']['responses']+=1
                for k in ('prompt_tokens','completion_tokens','total_tokens'):summary['usage'][k]+=receipt['usage'][k]
                summary['attempts'].append({'arm':arm,'id':c['id'],'stage':stage,'model':req['model'],
                    'finish_reason':receipt['response']['choices'][0]['finish_reason'],'usage':receipt['usage'],
                    'elapsed_seconds':receipt['elapsed_seconds'],'transport_errors':receipt['transport_errors']})
            for path in folder.glob('*.dispatch*.json'):
                if not path.with_name(path.name.replace('.dispatch','.attempt')).exists():summary['unknown_dispatches'].append(str(path.relative_to(out)))
        (run/'profiles.jsonl').write_text(''.join(json.dumps(p,ensure_ascii=False)+'\n' for p in profiles))
        pipeline.write_json(run/'failures.json',failures)
        summary['arms'][arm]={'complete':len(profiles),'failures':failures}
    assert summary['usage']['responses']<=12
    pipeline.write_json(out/'summary.json',summary)
    return {k:v for k,v in summary.items() if k!='attempts'}


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--infer',action='store_true');ap.add_argument('--verify',action='store_true');ap.add_argument('--key-file')
    a=ap.parse_args()
    if a.verify: print(json.dumps(summarize(a.output)));return
    if not a.infer:prepare(a.output);return
    if not a.key_file:ap.error('--infer requires --key-file')
    m,cases=frozen(a.output)
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs=[pool.submit(one,a.output,arm,c,a.key_file) for i,c in enumerate(cases) for arm in (ARMS if i%2==0 else ARMS[::-1])]
        for job in as_completed(jobs):print(json.dumps(job.result()),flush=True)
    print(json.dumps(summarize(a.output)),flush=True)


if __name__=='__main__': main()
