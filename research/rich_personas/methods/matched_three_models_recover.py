"""Bounded same-model schema recovery, using the original statistical draw."""
import argparse,copy,json,shutil,time
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
import matched_three_models_run as run
from rich_pipeline import parse_json
from rich_work import load_assets
from rich_recondition_integration import reconstruct
from inference_client import GroundedClient

RECOVERY=run.RUN/'recoveries/schema1'
POLICY='matched-compact-schema-recovery-0.1'

def family_diagnostics(life,base):
    if not isinstance(life,dict):return {}
    members=life.get('household',{}).get('members',[]);account=life.get('family_accounting',{})
    holes=[];births=[];byid={m.get('id'):m for m in members if isinstance(m,dict)}
    for i,m in enumerate(members):
        if not isinstance(m,dict):continue
        for flag,field in [('own_children_complete','registered_own_child'),('resident_children_complete','household_child_position')]:
            if account.get(flag) is True and m.get(field) is None:
                holes.append({'path':'household.members[%d].%s'%(i,field),'member_id':m.get('id'),
                  'relation':m.get('relation'),'co_resident':m.get('co_resident'),'declared_complete':flag,
                  'problem':'Klassningen är null samtidigt som motsvarande förteckning förklaras fullständig.'})
    for i,t in enumerate(life.get('timeline',[])):
        f=t.get('family_event') or {};m=byid.get(f.get('person_id'),{})
        if f.get('type')=='birth' and type(base.get('age')) is int and type(m.get('age')) is int:
            expected=base['age']-m['age'];actual=t.get('age')
            if type(actual) is int and abs(actual-expected)>1:
                births.append({'path':'timeline[%d].age'%i,'person_id':m.get('id'),'recorded':actual,
                  'main_person_current_age':base['age'],'family_member_current_age':m['age'],
                  'age_at_birth_from_subtraction':expected,'birthday_tolerance_years':1})
    return {'unresolved_boolean_fields':holes,'inconsistent_birth_ages':births,
            'scope':'Mekaniska schema- och aritmetikdiagnoser. Inga biografiska fakta är omskrivna.'}
class RecoveryRunner(run.ComparisonRunner):
    def __init__(self,output,client,reuse_run=None,recipe=run.pipeline.RECIPE):
        arm=next(k for k,v in run.MODELS.items() if v['model']==client.model)
        super().__init__(output,client,reuse_run=run.RUN/'arms'/arm,recipe=recipe)
    def matching_prior_receipt(self,person_id,stage,messages,temperature,max_tokens):
        number=len(list((self.output/'stages'/person_id).glob(stage+'.attempt*.json')))+1
        path=self.reuse_run/'stages'/person_id/(stage+'.attempt%d.json'%number)
        if not path.exists():return None
        saved=run.read(path);receipt=saved['receipt'];q=receipt['request']
        expected={'model':self.client.model,'messages':messages,'temperature':temperature,'max_tokens':max_tokens}
        if any(q.get(k)!=v for k,v in expected.items()) or not self.receipt_config_matches(receipt):return None
        if receipt.get('endpoint')!=self.client.url:return None
        return receipt,{'path':str(path.resolve()),'sha256':run.sha(path),'basis':'Exact request and corresponding original attempt ordinal; distinguish repeated identical stochastic requests.'}
    def run(self,person_id,stage,system,payload,validate,temperature=.7,max_tokens=6000,
            max_attempts=3,validation_policy=None,normalize=None):
        source=self.reuse_run/'stages'/person_id
        failed=list(sorted(source.glob(stage+'.attempt*.json')))
        if failed and not (source/(stage+'.json')).exists():
            receipt=run.read(failed[-1])['receipt']
            try:
                previous=parse_json(receipt['text'])
                normalized=normalize(previous)[0] if normalize else previous
                errors=validate(normalized)
            except Exception as exc:previous=receipt.get('text');errors=[str(exc)]
            if stage=='life':
                row=next(r for r in run.read(self.output/'sampled.json') if r['id']==person_id)
                focus=[a for a in row['components']['assignments'] if any(s in a['id'] for s in ['child','household','housing','family'])]
                focus=[{k:v for k,v in a.items() if k in ['id','value','value_sv','origin','label_sv','notes']} for a in focus]
                compact={'recovery_policy':POLICY,'recovery_code_sha256':run.sha(__file__),
                    'instruction':'Rätta det tidigare livsunderlagets konkreta schema- och familjeräkningsfel. Behåll fungerande text och fakta. Ändra bara vad som krävs för överensstämmelse med fasta uppgifter och schema. Returnera hela korrigerade livsobjektet, inte patchar eller förklaringar.',
                    'fixed_base':payload.get('base'),'fixed_family_components':focus,
                    'all_component_references':[{'id':a['id'],'origin':a.get('origin'),'value':a['value']} for a in row['components']['assignments']],
                    'previous_life':previous,'validation_errors':errors,
                    'family_schema_diagnostics':family_diagnostics(previous,row['base']),
                    'clarifications':[
                      'registered_own_child gäller huvudpersonens egna registrerade barn. Föräldrar och syskon är inte huvudpersonens egna barn.',
                      'household_child_position=true kräver co_resident=true. Ett samplat exakt antal boende i barnställning måste motsvaras av just så många boende personer. Även vuxna kan ha barnställning.',
                      'När own_children_complete eller resident_children_complete är true får motsvarande klassning inte vara null för relevanta medlemmar. Vid exakt samplat antal kan complete inte sättas false för att kringgå räkningen.',
                      'Self är aldrig sitt eget barn; bevara huvudpersonens samplade ålder och hushållsställning.',
                      'timeline[i].age är huvudpersonens ålder när händelsen inträffade. Vid en annan persons födelse är den åldern huvudpersonens nuvarande ålder minus den födda personens nuvarande ålder, med ett års tolerans för födelsedagar. Använd inte barnets nuvarande ålder som händelseålder. Behåll fasta åldrar och rätta den motsägande tidslinjeuppgiften.',
                      'Lägg source-id i component_ids för statistiska grundfakta. Specifika utbildningsinriktningar, sjukdomar och andra betydande nya val är modellantaganden om källan inte fastställer dem.',
                      'Komponentreferenser använder exakt id från all_component_references, utan ett tillagt base:-prefix. base:-referenser gäller bara verkliga grundfält. Behåll fungerande hänvisningar.',
                      'major_attributes.origin tillåter endast empirical_assignment, model_plausibility_edit, model_prior_assignment eller derived. fictional_elaboration används i details, inte som ursprung för en betydande ny egenskap; en sådan modelltillagd egenskap är model_prior_assignment.'
                    ]}
                payload=compact
            else:
                payload={'recovery_policy':POLICY,'recovery_code_sha256':run.sha(__file__),'original_request':payload,
                    'previous_response':previous,'validation_errors':errors,
                    'instruction':'Rätta endast angivna schemafel. Bevara samplade fakta och fungerande text. Returnera komplett JSON enligt ursprungskontraktet.'}
            run.pipeline.write_fixed_json(self.output/'stages'/person_id/(stage+'.recovery_input.json'),{
                'policy':POLICY,'original_failed_attempt':str(failed[-1].resolve()),'sha256':run.sha(failed[-1]),
                'errors':errors,'changed_request':True,'preserve_sampled_facts':True,'payload_sha256':run.pipeline.digest(payload)})
        return super().run(person_id,stage,system,payload,validate,temperature,max_tokens,max_attempts,validation_policy,normalize)

def prepare():
    assert (run.RUN/'run_summary.json').exists(),'Wait for initial batch to reach terminal status.'
    rows=run.frozen();assert not RECOVERY.exists()
    jobs=[];index=[]
    for key in run.MODELS:
        initial=run.RUN/'arms'/key
        failed=[r['id'] for r in rows if not (initial/'profiles'/(r['id']+'.json')).exists()]
        if not failed:continue
        for ident in failed:
            for dispatch in (initial/'stages'/ident).glob('*.dispatch*.json'):
                if dispatch.with_name(dispatch.name.replace('.dispatch','.attempt')).exists():continue
                failure=dispatch.with_name(dispatch.name.replace('.dispatch','.failure'))
                assert failure.exists(), 'Unknown dispatch outcome: do not automatically repeat.'
                error=run.read(failure).get('error','')
                assert error.startswith('Inference failed: '), 'Review terminal failure before another call.'
                statuses=json.loads(error[len('Inference failed: '):])
                assert statuses and all(type(x.get('status')) is int and x['status'] in [429,500,502,503,504] for x in statuses), 'Transport uncertainty requires separate review.'
        target=RECOVERY/key
        shutil.copytree(initial,target,ignore=shutil.ignore_patterns('stages','timings','profiles','profiles.jsonl','summary.json'))
        m=run.read(target/'manifest.json');m['schema_recovery']={'policy':POLICY,'source_run':str(initial.resolve()),'script_sha256':run.sha(__file__),
            'people':failed,'new_calls':'Only missing stages; exact successful upstream requests replayed. Three bounded schema attempts.',
            'sample_replacements':False,'handwritten_prose_changes':False}
        run.pipeline.write_json(target/'manifest.json',m)
        index.append({'arm':key,'path':str(target.relative_to(run.RUN)),'policy':POLICY,'source':str(initial.resolve()),'people':failed,'script_sha256':run.sha(__file__)})
        jobs.extend({'arm':key,'id':i} for i in failed)
    run.pipeline.write_fixed_json(run.RUN/'recoveries/index.json',index)
    run.pipeline.write_fixed_json(RECOVERY/'jobs.json',jobs)
    shutil.copy2(__file__,RECOVERY/'recovery_code.py')
    print(json.dumps({'recover_jobs':len(jobs),'jobs':jobs}))

def main():
    rows=run.frozen();run.pipeline.StageRunner=RecoveryRunner
    jobs=run.read(RECOVERY/'jobs.json');results=[]
    assets=load_assets(catalogue_path=run.RUN/'shared/prelife_work_inputs/catalogue.parquet',taxonomy_path=run.RUN/'shared/prelife_work_inputs/taxonomy.json')
    contexts={k:reconstruct(run.RUN/'arms'/k,run.read(run.RUN/'arms'/k/'manifest.json'),run.read(run.RUN/'arms'/k/'registry.json')) for k in run.MODELS}
    def one(j):
        key=j['arm'];row=next(r for r in rows if r['id']==j['id']);target=RECOVERY/key
        profilepath=target/'profiles'/(row['id']+'.json');timing=target/'timings'/(row['id']+'.json')
        if profilepath.exists():return run.read(timing)
        assert not timing.exists(),'Preserve terminal recovery outcome.'
        start=time.perf_counter();began=run.utc();result=None;error=None
        run.pipeline.write_fixed_json(target/'timings'/(row['id']+'.start.json'),{'started_utc':began,'id':row['id'],'arm':key})
        try:
            c=run.MODELS[key];client=GroundedClient(c['model'],key_file='/Users/hugi/Desktop/inference-key.txt',timeout=600,
                    max_transport_attempts=1,reasoning_effort=c['reasoning_effort'],enable_thinking=c['enable_thinking'])
            result=run.pipeline.run_person(row,target,client,editor=False,narrative_seed=0,writer_style='swedish-guide-v1',
                work_assets=assets,life_material='concrete-notes',writer_brief='budget-canonical',
                recipe=run.pipeline.RELIGIOUS_PRACTICE_RECIPE,birth_chronology=True,history_reconditioning=contexts[key])
            assert result['base']==row['base'] and result['initial_components']==result['selected_components']==row['components']['assignments']
            result['matched_comparison']={'arm':key,'shared_sample_sha256':run.sha(run.RUN/'shared/sampled.json'),'same_statistical_draw':True,'recovery':POLICY}
            run.pipeline.write_fixed_json(profilepath,result)
        except Exception as exc:error=str(exc)
        r={'id':row['id'],'name':row['base']['name'],'arm':key,'started_utc':began,'finished_utc':run.utc(),
            'active_wall_seconds':round(time.perf_counter()-start,3),'status':'complete' if result is not None and error is None else 'failed','error':error}
        run.pipeline.write_fixed_json(timing,r);print(json.dumps(r,ensure_ascii=False),flush=True);return r
    # Same per-model concurrency ceiling: one job at a time; arms can proceed independently.
    def arm_jobs(key):return [one(j) for j in jobs if j['arm']==key]
    with ThreadPoolExecutor(max_workers=3) as pool:
        for f in as_completed([pool.submit(arm_jobs,k) for k in run.MODELS]):results+=f.result()
    run.pipeline.write_json(RECOVERY/'summary.json',{'jobs':results,'completed':sum(r['status']=='complete' for r in results),'expected':len(jobs)})
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('action',choices=['prepare','run']);a=ap.parse_args()
    prepare() if a.action=='prepare' else main()
