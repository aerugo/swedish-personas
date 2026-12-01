"""Reconstruct all saved requests and complete outputs without inference."""

import sys
from pathlib import Path

# Explicit research entry point; archived modules are outside the current src tree.
sys.path[:0] = [str(Path(__file__).resolve().parents[3]),
                str(Path(__file__).resolve().parents[3] / "src")]
import argparse
import hashlib
import json
from material_model_run import ARMS, MODELS, frozen, read, messages
import rich_pipeline as pipeline
from experiments.archive import rich_life_account as material
import rich_styleguide as guide
from rich_request_representation import payload_text
from rich_writer_interface import normalize_prose


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--run',type=Path,required=True);a=ap.parse_args();r=a.run
    m,cases=frozen(r); checks=[];attempts=[];profiles=[];source=[]
    for c in cases:
        p=c['source_profile'];id=c['id']
        aspects=next(x for x in p['selected_components'] if x['id']=='personality_bfas_aspects')
        # Preserve the exact complete serialized projection; do not infer hidden
        # personality values from the descriptive sketch.
        orig=read(r/'source_snapshot'/'stages'/id/'life.attempt1.json')['receipt']['request']
        original=json.loads(orig['messages'][1]['content'])
        assert {k:v for k,v in c['payload'].items() if k!='fixed_core'}==original
        assert len(aspects['value'])==10 and c['fixed_core']=={k:p['life_record'][k] for k in material.CORE_KEYS}
        checks.append('All original statistical, personality and work life inputs retained: '+id)
        source.append({'id':id,'ten_aspect_scores':aspects['value'],
                       'personality_joint_receipt_sha256':pipeline.digest(p['personality_joint_receipt']),
                       'original_life_input_sha256':pipeline.digest(original)})
        for arm in ARMS:
            run=r/'arms'/arm;folder=run/'stages'/id
            for stage in ('life','prose'):
                path=folder/(stage+'.attempt1.json')
                if not path.exists():continue
                e=read(path);pipeline.StageRunner.validate_saved_attempt(folder,id,stage,1,e,require=True)
                rec=e['receipt'];request=rec['request'];accepted=folder/(stage+'.json')
                if stage=='life':assert request['messages']==messages(c)
                if accepted.exists():assert read(accepted)['result']==pipeline.parse_json(rec['text'])
                expected={'enable_thinking':False} if arm=='qwen' and stage=='life' else None
                assert request.get('chat_template_kwargs')==expected
                attempts.append({'id':id,'arm':arm,'stage':stage,'sha256':sha(path),
                                 'model':request['model'],'reported_model':rec['response'].get('model'),
                                 'usage':rec['usage'],'finish_reason':rec['response']['choices'][0]['finish_reason']})
            path=run/'profiles'/(id+'.json')
            if not path.exists():continue
            output=read(path);life=material.assemble_life(c['fixed_core'],read(folder/'life.json')['result'],'notes')
            assert output['life_record']==life
            assert output['base']==p['base'] and output['selected_components']==p['selected_components']
            assert output['established_work']==p['established_work']
            assert output['personality_joint_receipt']==p['personality_joint_receipt']
            plan=output['narrative_selection']
            expected_payload=guide.build_payload(output['base'],output['selected_components'],life,
                plan['anchors'],plan['passages'],established_work=output['established_work'],
                entrypoint=output['entrypoint_plan'],precise=True,scope_clarifications=True,
                relationship_context=output['relationship_context'])
            writer=read(folder/'prose.attempt1.json')['receipt']['request']
            assert writer['model']==MODELS['gemma']
            assert writer['messages']==[{'role':'system','content':guide.SYSTEM},{'role':'user','content':payload_text(expected_payload)}]
            normalized=normalize_prose(read(folder/'prose.json')['result'])
            assert all(output[k]==v for k,v in normalized.items())
            assert len(output['texts'])==11 and all(output['texts'].values())
            profiles.append({'id':id,'arm':arm,'sha256':sha(path),'fields':11,'lists':2,
                             'life_notes':len(life['details']),'major_attribute_additions':read(folder/'life.json')['result']['major_attribute_additions']})
            checks.append('Life assembly, exact Gemma writer payload and normalized fields: '+arm+'/'+id)
    summary=read(r/'summary.json')
    assert len(attempts)==summary['usage']['responses']
    result={'checks':checks,'source_personality_inputs':source,'attempts':attempts,'complete_profiles':profiles,
            'fields':sum(p['fields'] for p in profiles),'lists':sum(p['lists'] for p in profiles),
            'unknown_dispatches':summary['unknown_dispatches'],
            'scope':'Mechanical reconstruction only; no claim to Swedish quality, truth of fictional elaboration or validity of transported personality links.'}
    (r/'execution_verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'checks':len(checks),'attempts':len(attempts),'profiles':len(profiles),'fields':result['fields'],'lists':result['lists']}))


if __name__=='__main__':main()
