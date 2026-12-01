"""Reconstruct all completed profiles from frozen code using exact receipts, no API."""
import json,shutil
from pathlib import Path
import matched_three_models_run as run
from inference_client import GroundedClient
from rich_work import load_assets
from rich_recondition_integration import reconstruct
class OfflineClient(GroundedClient):
    def chat(self,*args,**kwargs):raise RuntimeError('OFFLINE REPLAY MISS: an exact archived request was not found; no inference is allowed')
class IndexedReplayRunner(run.ComparisonRunner):
    def matching_prior_receipt(self,person_id,stage,messages,temperature,max_tokens):
        number=len(list((self.output/'stages'/person_id).glob(stage+'.attempt*.json')))+1
        path=self.reuse_run/'stages'/person_id/(stage+'.attempt%d.json'%number)
        if not path.exists():return None
        saved=run.read(path);receipt=saved['receipt'];q=receipt['request']
        expected={'model':self.client.model,'messages':messages,'temperature':temperature,'max_tokens':max_tokens}
        if any(q.get(k)!=v for k,v in expected.items()) or not self.receipt_config_matches(receipt):return None
        if receipt.get('endpoint')!=self.client.url:return None
        return receipt,{'path':str(path.resolve()),'sha256':run.sha(path),'basis':'Exact request and corresponding original attempt ordinal; distinguish repeated identical stochastic requests.'}

def main():
    rows=run.frozen();run.pipeline.StageRunner=IndexedReplayRunner
    assets=load_assets(catalogue_path=run.RUN/'shared/prelife_work_inputs/catalogue.parquet',taxonomy_path=run.RUN/'shared/prelife_work_inputs/taxonomy.json')
    recovery=run.read(run.RUN/'recoveries/index.json') if (run.RUN/'recoveries/index.json').exists() else []
    entries=[]
    for key,c in run.MODELS.items():
        initial=run.RUN/'arms'/key
        context=reconstruct(initial,run.read(initial/'manifest.json'),run.read(initial/'registry.json'))
        for row in rows:
            source=initial
            for item in recovery:
                candidate=run.RUN/item['path']
                if item['arm']==key and (candidate/'profiles'/(row['id']+'.json')).exists():source=candidate
            original=source/'profiles'/(row['id']+'.json')
            if not original.exists():continue
            # Recovery runs may add a declared adapter; their own acceptance verifier handles that path.
            if source!=initial:continue
            output=run.RUN/'offline_replay_v2'/key
            output.mkdir(parents=True,exist_ok=True)
            if not (output/'sampled.json').exists():shutil.copy2(initial/'sampled.json',output/'sampled.json')
            proof=output/'proofs'/(row['id']+'.json')
            if proof.exists():
                e=run.read(proof);assert e['profile_sha256']==run.sha(original);entries.append(e);continue
            client=OfflineClient(c['model'],key_file='/Users/hugi/Desktop/inference-key.txt',reasoning_effort=c['reasoning_effort'],
              enable_thinking=c['enable_thinking'],timeout=600,max_transport_attempts=1)
            p=run.pipeline.run_person(row,output,client,editor=False,reuse_run=source,narrative_seed=0,
                writer_style='swedish-guide-v1',work_assets=assets,life_material='concrete-notes',writer_brief='budget-canonical',
                recipe=run.pipeline.RELIGIOUS_PRACTICE_RECIPE,birth_chronology=True,history_reconditioning=context)
            expected=run.read(original);expected.pop('matched_comparison',None)
            assert p==expected,[k for k in set(p)|set(expected) if p.get(k)!=expected.get(k)]
            e={'id':row['id'],'arm':key,'profile_sha256':run.sha(original),'all_profile_fields_reproduced':True,'exact_requests_replayed':True,'new_inference_calls':0}
            run.pipeline.write_fixed_json(proof,e);entries.append(e)
    run.pipeline.write_json(run.RUN/'offline_replay_verification.json',{'entries':entries,'verified_original_profiles':len(entries),'new_inference_calls':0})
    print(json.dumps({'verified_original_profiles':len(entries),'new_inference_calls':0}))
if __name__=='__main__':main()
