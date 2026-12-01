"""Reproduce final recovered profiles from exact archived requests, with no network calls."""
import importlib,json,shutil
import matched_three_models_run as run
from matched_three_models_replay import OfflineClient,IndexedReplayRunner
from rich_work import load_assets
from rich_recondition_integration import reconstruct

def replay_runner(module,receipt_source):
    class RecoveryReplayRunner(module.RecoveryRunner):
        def matching_prior_receipt(self,person_id,stage,messages,temperature,max_tokens):
            previous=self.reuse_run;self.reuse_run=receipt_source
            try:return IndexedReplayRunner.matching_prior_receipt(self,person_id,stage,messages,temperature,max_tokens)
            finally:self.reuse_run=previous
    return RecoveryReplayRunner

def main():
    rows=run.frozen();index=run.read(run.RUN/'recoveries/index.json')
    assets=load_assets(catalogue_path=run.RUN/'shared/prelife_work_inputs/catalogue.parquet',taxonomy_path=run.RUN/'shared/prelife_work_inputs/taxonomy.json')
    entries=[];chosen={}
    for item in index:
        folder=run.RUN/item['path']
        for row in rows:
            if (folder/'profiles'/(row['id']+'.json')).exists():chosen[(row['id'],item['arm'])]=item
    for (ident,key),item in chosen.items():
        row=next(r for r in rows if r['id']==ident);c=run.MODELS[key]
        phase=item['path'].split('/')[1];number=int(phase.removeprefix('schema'))
        module=importlib.import_module('matched_three_models_recover'+('' if number==1 else str(number)))
        source=run.RUN/item['path'];initial=run.RUN/'arms'/key
        assert run.sha(module.__file__)==run.sha(source.parent/'recovery_code.py')
        run.pipeline.StageRunner=replay_runner(module,source)
        context=reconstruct(initial,run.read(initial/'manifest.json'),run.read(initial/'registry.json'))
        original=source/'profiles'/(ident+'.json');output=run.RUN/'offline_recovery_replay_v2'/phase/key
        output.mkdir(parents=True,exist_ok=True)
        if not (output/'sampled.json').exists():shutil.copy2(initial/'sampled.json',output/'sampled.json')
        proof=output/'proofs'/(ident+'.json')
        if proof.exists():
            e=run.read(proof);assert e['profile_sha256']==run.sha(original);entries.append(e);continue
        client=OfflineClient(c['model'],key_file='/Users/hugi/Desktop/inference-key.txt',reasoning_effort=c['reasoning_effort'],
              enable_thinking=c['enable_thinking'],timeout=600,max_transport_attempts=1)
        p=run.pipeline.run_person(row,output,client,editor=False,narrative_seed=0,
                writer_style='swedish-guide-v1',work_assets=assets,life_material='concrete-notes',writer_brief='budget-canonical',
                recipe=run.pipeline.RELIGIOUS_PRACTICE_RECIPE,birth_chronology=True,history_reconditioning=context)
        expected=run.read(original);expected.pop('matched_comparison',None)
        assert p==expected,[k for k in set(p)|set(expected) if p.get(k)!=expected.get(k)]
        e={'id':ident,'arm':key,'phase':phase,'profile_sha256':run.sha(original),'all_profile_fields_reproduced':True,'exact_requests_replayed':True,'new_inference_calls':0}
        run.pipeline.write_fixed_json(proof,e);entries.append(e)
    run.pipeline.write_json(run.RUN/'offline_recovery_replay_verification.json',{'entries':entries,'verified_recovered_profiles':len(entries),'new_inference_calls':0})
    print(json.dumps({'verified_recovered_profiles':len(entries),'new_inference_calls':0}))
if __name__=='__main__':main()
