"""Third bounded recovery: enable reasoning for the failed Nemotron life repair."""
import argparse,json,shutil
import matched_three_models_run as run
import matched_three_models_recover as prior
from rich_pipeline import parse_json
SOURCE=run.RUN/'recoveries/schema2'
RECOVERY=run.RUN/'recoveries/schema3'
POLICY='matched-household-repair-thinking-0.3'

class RecoveryRunner(run.ComparisonRunner):
    def __init__(self,output,client,reuse_run=None,recipe=run.pipeline.RECIPE):
        arm=next(k for k,v in run.MODELS.items() if v['model']==client.model)
        super().__init__(output,client,reuse_run=SOURCE/arm,recipe=recipe)
    matching_prior_receipt=prior.RecoveryRunner.matching_prior_receipt
    def run(self,person_id,stage,system,payload,validate,temperature=.7,max_tokens=6000,
            max_attempts=3,validation_policy=None,normalize=None):
        source=self.reuse_run/'stages'/person_id
        failed=sorted(source.glob(stage+'.attempt*.json'))
        if failed and not (source/(stage+'.json')).exists():
            previous=parse_json(run.read(failed[-1])['receipt']['text'])
            normalized=normalize(previous)[0] if normalize else previous
            errors=validate(normalized)
            row=next(r for r in run.read(self.output/'sampled.json') if r['id']==person_id)
            family_ids={'household_person_position','household_resident_child_count_group','registered_own_child_count_group','child_registered_family_type'}
            fixed_family=[{k:v for k,v in a.items() if k in ['id','value','value_sv','origin']} for a in row['components']['assignments'] if a['id'] in family_ids]
            payload={'recovery_policy':POLICY,'recovery_code_sha256':run.sha(__file__),
                'instruction':'Det tidigare livsunderlaget innehåller modellpåhitt som krockar med samplade hushållsfakta. Rätta modellen, inte den statistiska dragningen. Föregående fiktiva anhörigas åldrar, boende och flyttberättelser är INTE fasta fakta. De får ändras för att uppfylla hushållsuppgifterna. Uppdatera då både hushåll, tidslinje, attribut och anteckningar så att inga gamla motsägelser finns kvar. Returnera hela korrigerade livsobjektet enligt ursprungsschemat.',
                'fixed_base':payload.get('base'),'fixed_family_constraints':fixed_family,
                'all_component_references':[{'id':a['id'],'origin':a.get('origin'),'value':a['value']} for a in row['components']['assignments']],
                'previous_life':previous,'validation_errors':errors,
                'family_schema_diagnostics':prior.family_diagnostics(previous,row['base']),
                'interpretation':[
                    'M1B betyder exakt en faktiskt boende person i barnställning. Ett barn som bor på annan adress räknas inte som boende. En make/maka i gift par är inte själv barnet.',
                    'SBMB25 betyder sammanboende med barn i åldern 0–24 år. Det samplade hushållet får inte skrivas om till ett par utan hemmaboende barn. Barnställning kan gälla en ung vuxen.',
                    'registered_own_child_count_group gäller huvudpersonens egna barn oavsett adress. Det är ett annat mått än antalet barn i hushållet.',
                    'Välj själv en sammanhängande fiktiv familj som uppfyller de fasta uppgifterna. Ingen viss ny ålder, person eller förklaring föreskrivs. Bevara övriga fungerande personliga detaljer.'
                ]}
            run.pipeline.write_fixed_json(self.output/'stages'/person_id/(stage+'.recovery_input.json'),{
                'policy':POLICY,'original_failed_attempt':str(failed[-1].resolve()),'sha256':run.sha(failed[-1]),
                'errors':errors,'changed_request':True,'preserve_sampled_facts':True,'payload_sha256':run.pipeline.digest(payload)})
        previous_thinking=self.client.enable_thinking
        if stage=='life':
            self.client.enable_thinking=True
            run.pipeline.write_fixed_json(self.output/'stages'/person_id/'life.thinking_override.json',{
                'policy':POLICY,'before':previous_thinking,'enable_thinking':True,
                'scope':'Failed life-record repair only; temperament, work and prose retain original settings.',
                'code_sha256':run.sha(__file__)})
        try:return super().run(person_id,stage,system,payload,validate,temperature,max_tokens,max_attempts,validation_policy,normalize)
        finally:self.client.enable_thinking=previous_thinking

def prepare(arm):
    run.frozen();assert not RECOVERY.exists()
    prior_jobs=[j for j in run.read(SOURCE/'jobs.json') if j['arm']==arm]
    assert prior_jobs
    failed=[]
    for j in prior_jobs:
        t=SOURCE/arm/'timings'/(j['id']+'.json')
        assert t.exists(),'Wait for every prior job for this model to finish.'
        state=run.read(t)
        if state['status']=='failed':
            assert state['error'].startswith('life failed:'),'Only explicit schema failures are in this recovery phase.'
            failed.append(j)
    assert failed
    source=SOURCE/arm;target=RECOVERY/arm
    shutil.copytree(source,target,ignore=shutil.ignore_patterns('stages','timings','profiles','profiles.jsonl','summary.json'))
    m=run.read(target/'manifest.json');m['schema_recovery']={'policy':POLICY,'source_run':str(source.resolve()),'script_sha256':run.sha(__file__),
        'people':[j['id'] for j in failed],'sample_replacements':False,'handwritten_prose_changes':False,'life_model_options':{'enable_thinking':True}}
    run.pipeline.write_json(target/'manifest.json',m)
    index=run.read(run.RUN/'recoveries/index.json')
    index.append({'arm':arm,'path':str(target.relative_to(run.RUN)),'policy':POLICY,'source':str(source.resolve()),
        'people':[j['id'] for j in failed],'script_sha256':run.sha(__file__),'life_model_options':{'enable_thinking':True}})
    run.pipeline.write_json(run.RUN/'recoveries/index.json',index)
    run.pipeline.write_fixed_json(RECOVERY/'jobs.json',failed);shutil.copy2(__file__,RECOVERY/'recovery_code.py')
    print(json.dumps({'recover_jobs':len(failed),'jobs':failed}))

def main():
    assert run.sha(__file__)==run.sha(RECOVERY/'recovery_code.py')
    prior.RECOVERY=RECOVERY;prior.POLICY=POLICY;prior.RecoveryRunner=RecoveryRunner
    prior.main()
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('action',choices=['prepare','run']);ap.add_argument('--arm',default='nemotron');a=ap.parse_args()
    prepare(a.arm) if a.action=='prepare' else main()
