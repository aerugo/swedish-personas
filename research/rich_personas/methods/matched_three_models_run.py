"""Thirty real-pipeline profiles from ten immutable shared statistical draws."""
import argparse
import copy
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import time
from datetime import datetime, timezone
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'src'))
import rich_generate as cli
import rich_pipeline as pipeline
from inference_client import GroundedClient
from rich_run_inputs import freeze_hashes, validate_source_inputs
from rich_recondition_integration import reconstruct
from rich_work import load_assets
from rich_health_crime import base_health_context
from rich_origin_repair import BASE_FACT_FIELDS
from matched_three_models_stage import StatelessStageRunner

RUN=ROOT/'artifacts/rich/matched_three_models10_20261130'
PLAN=Path(__file__).with_name('MATCHED_THREE_MODELS_PLAN_2026-11-30.md')
SEED=2026113021
MODELS={
 'gemma':{'label':'Gemma 4 31B','model':'nvidia/google/gemma-4-31b-it','reasoning_effort':'none','enable_thinking':None},
 'nemotron':{'label':'Nemotron 3.5 Super VL','model':'nvidia/nvidia/nemotron-3.5-super-vl','reasoning_effort':None,'enable_thinking':False},
 'kimi':{'label':'Kimi K3','model':'nvidia/moonshotai/kimi-k3','reasoning_effort':'low','enable_thinking':None}}
POLICY='matched-explicit-base-reference-0.1'
def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def utc():return datetime.now(timezone.utc).isoformat()

def metadata_normalize(life, base):
    result=copy.deepcopy(life); logs=[]
    for i,a in enumerate(result.get('major_attributes',[])):
        if a.get('origin')!='empirical_assignment' or a.get('component_ids')!=[]:continue
        reason=a.get('reason','');value=a.get('value')
        refs=re.findall(r'(?<![\w:])base:([a-z_]+)\b',reason)
        if len(set(refs))!=1:continue
        field=refs[0];matched=False;basis=None
        if field in BASE_FACT_FIELDS|{'employment_status'} and isinstance(value,str):
            v=base.get(field)
            matched=isinstance(v,str) and v.strip() and value.strip().casefold()==v.strip().casefold()
            basis={'base_field':field,'sampled_value':v,'comparison':'casefold and outer whitespace only'}
        elif field=='health_observations':
            matches=[x for x in base_health_context(base) if x.get('value') is True and
                     (a.get('attribute')==x.get('indicator') and value in ['ja','ja, självrapporterat'] or value==x.get('indicator'))]
            matched=len(matches)==1;basis={'positive_observations':matches}
        if matched:
            a['component_ids']=['base:'+field]
            logs.append({'policy':POLICY,'path':'major_attributes[%d].component_ids'%i,'before':[],
                'after':a['component_ids'],'basis':basis,'reason':reason,'narrative_values_changed':False})
    return result,logs

class ComparisonRunner(StatelessStageRunner):
    def run(self,person_id,stage,system,payload,validate,temperature=.7,max_tokens=6000,
            max_attempts=3,validation_policy=None,normalize=None):
        arm=next(k for k,v in MODELS.items() if v['model']==self.client.model)
        actual=(8192 if arm=='gemma' else 16384) if stage in ('life','prose') else max(max_tokens,8192) if arm=='kimi' else max_tokens
        policy={'arm':arm,'stage':stage,'original_max_tokens':max_tokens,'max_tokens':actual,
            'max_stage_attempts':3,'metadata_policy':POLICY,'schema_retry':'stateless user-data previous result and exact errors',
            'wrapper_sha256':sha(__file__),'stage_wrapper_sha256':sha(Path(__file__).with_name('matched_three_models_stage.py'))}
        pipeline.write_fixed_json(self.output/'stages'/person_id/(stage+'.comparison_runtime.json'),policy)
        if stage=='life':
            standard=normalize
            base=next(r['base'] for r in read(self.output/'sampled.json') if r['id']==person_id)
            def combined(v):
                n,log=standard(v);n,extra=metadata_normalize(n,base);return n,log+extra
            normalize=combined
        result=self.run_stage(person_id,stage,system,payload,validate,temperature=temperature,max_tokens=actual,
              max_attempts=3,validation_policy=validation_policy,normalize=normalize)
        print(json.dumps({'arm':arm,'id':person_id,'stage':stage,'status':'complete'}),flush=True)
        return result

def prepare():
    assert not RUN.exists(), 'Refusing to overwrite experiment'
    shared=RUN/'shared'
    sys.argv=['rich_generate','--output',str(shared),'--size','10','--seed',str(SEED),'--model',MODELS['gemma']['model'],
      '--transport-attempts','1','--writer-style','swedish-guide-v1','--life-material','concrete-notes',
      '--work-before-life','--religious-practice','--persist-joint-state','--recondition-history','--birth-chronology',
      '--writer-brief','budget-canonical','--editor','off','--sample-only']
    cli.main()
    extras={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),Path(__file__).with_name('matched_three_models_stage.py'),PLAN]}
    pipeline.write_json(RUN/'experiment_code.json',extras)
    freeze_hashes(ROOT,RUN/'code_snapshot',extras)
    for key,config in MODELS.items():
        arm=RUN/'arms'/key
        shutil.copytree(shared,arm)
        m=read(arm/'manifest.json');m.update(model=config['model'],transport_config={'max_attempts':1,'timeout_seconds':600},
            experiment={'arm':key,'model_settings':config,'metadata_policy':POLICY,'stateless_repair':True,
            'experiment_code':extras,'shared_sample_sha256':sha(shared/'sampled.json'),'editor_disabled_to_lock_draw':True})
        from rich_run_inputs import request_policy
        m['request_policy']=request_policy(config['model'])
        pipeline.write_json(arm/'manifest.json',m)
    rows=read(shared/'sampled.json')
    pipeline.write_json(RUN/'comparison.json',{'seed':SEED,'models':MODELS,'n':10,'created_utc':utc(),
        'shared_sample_file_sha256':sha(shared/'sampled.json'),'sample_digest':pipeline.digest(rows),
        'schedule':'One matched person at a time; all three models concurrent; rotating submission order.',
        'input_equivalence':'Same statistical facts and scores; independently generated fictional elaborations.',
        'timing':'Active job wall duration and summed HTTP latency; no pre-job queue time.',
        'source_code_hashes':read(shared/'manifest.json')['source_code_hashes']})
    print(json.dumps([{'id':r['id'],'name':r['base']['name'],'age':r['base']['age'],'kommun':r['base']['kommun']} for r in rows],ensure_ascii=False))

def frozen():
    config=read(RUN/'comparison.json');rows=read(RUN/'shared/sampled.json')
    assert sha(RUN/'shared/sampled.json')==config['shared_sample_file_sha256']
    for path,expected in read(RUN/'experiment_code.json').items():assert sha(ROOT/path)==sha(RUN/'code_snapshot'/path)==expected,path
    for key in MODELS:
        arm=RUN/'arms'/key;m=read(arm/'manifest.json');reg=read(arm/'registry.json')
        assert sha(arm/'sampled.json')==config['shared_sample_file_sha256']
        assert pipeline.digest(reg)==m['registry_sha256']
        for path,expected in m['source_code_hashes'].items():assert sha(ROOT/path)==sha(arm/'code_snapshot'/path)==expected,path
        validate_source_inputs(arm,m,reg)
    return rows

def run():
    rows=frozen();pipeline.StageRunner=ComparisonRunner
    assets=load_assets(catalogue_path=RUN/'shared/prelife_work_inputs/catalogue.parquet',taxonomy_path=RUN/'shared/prelife_work_inputs/taxonomy.json')
    contexts={k:reconstruct(RUN/'arms'/k,read(RUN/'arms'/k/'manifest.json'),read(RUN/'arms'/k/'registry.json')) for k in MODELS}
    def one(key,row):
        arm=RUN/'arms'/key;target=arm/'profiles'/(row['id']+'.json');timing=arm/'timings'/(row['id']+'.json')
        if target.exists():return {'arm':key,'id':row['id'],'status':'complete_cached'}
        if timing.exists():raise ValueError('Terminal/uncertain job already recorded; explicit recovery required')
        start=time.perf_counter();began=utc()
        pipeline.write_fixed_json(arm/'timings'/(row['id']+'.start.json'),{'started_utc':began,'id':row['id'],'arm':key})
        result=None;error=None
        try:
            c=MODELS[key];client=GroundedClient(c['model'],key_file='/Users/hugi/Desktop/inference-key.txt',timeout=600,
                    max_transport_attempts=1,reasoning_effort=c['reasoning_effort'],enable_thinking=c['enable_thinking'])
            result=pipeline.run_person(row,arm,client,editor=False,narrative_seed=0,writer_style='swedish-guide-v1',
                work_assets=assets,life_material='concrete-notes',writer_brief='budget-canonical',
                recipe=pipeline.RELIGIOUS_PRACTICE_RECIPE,birth_chronology=True,history_reconditioning=contexts[key])
            assert result['base']==row['base'] and result['initial_components']==result['selected_components']==row['components']['assignments']
            result['matched_comparison']={'arm':key,'shared_sample_sha256':sha(RUN/'shared/sampled.json'),'same_statistical_draw':True}
            pipeline.write_fixed_json(target,result)
        except Exception as exc:error=str(exc)
        entry={'id':row['id'],'name':row['base']['name'],'arm':key,'started_utc':began,'finished_utc':utc(),
            'active_wall_seconds':round(time.perf_counter()-start,3),'status':'complete' if result is not None and error is None else 'failed','error':error}
        pipeline.write_fixed_json(timing,entry)
        print(json.dumps(entry,ensure_ascii=False),flush=True)
        return entry
    events=[]
    with ThreadPoolExecutor(max_workers=3) as pool:
        for i,row in enumerate(rows):
            keys=list(MODELS);keys=keys[i%3:]+keys[:i%3]
            jobs=[pool.submit(one,k,row) for k in keys]
            for job in as_completed(jobs):events.append(job.result())
    for key in MODELS:
        arm=RUN/'arms'/key
        profiles=[read(arm/'profiles'/(r['id']+'.json')) for r in rows if (arm/'profiles'/(r['id']+'.json')).exists()]
        (arm/'profiles.jsonl').write_text(''.join(json.dumps(p,ensure_ascii=False)+'\n' for p in profiles))
        pipeline.write_json(arm/'summary.json',{'expected':10,'completed':len(profiles),'jobs':[e for e in events if e['arm']==key]})
    pipeline.write_json(RUN/'run_summary.json',{'expected':30,'completed':sum(e['status'].startswith('complete') for e in events),'jobs':events,'finished_utc':utc()})

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('action',choices=['prepare','run']);a=ap.parse_args()
    prepare() if a.action=='prepare' else run()
