"""Reconstruct frozen inputs, action compilation and final writer requests."""
import argparse
import json
from action_material_run import frozen, summarize, converted, read, sha, ARMS, SOURCE, guide
from rich_request_representation import payload_text
from rich_material import choose_entrypoint
from rich_pipeline import parse_json
from pathlib import Path


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--run',type=Path,required=True);a=parser.parse_args()
    _,cases=frozen(a.run);summary=summarize(a.run)
    originals={c['id']:c for c in read(SOURCE/'cases.json')};checks=[];outputs=[]
    for c in cases:
        old=originals[c['id']];p=c['source_profile']
        assert p==old['source_profile'] and c['row']==old['row'] and c['fixed_core']==old['fixed_core']
        for arm in ARMS:
            actual=c['payloads'][arm];original=old['payload']
            allowed={'temperament_tolkning','personlighet_aspekter','reference_catalog','material_contract'}
            assert {k:v for k,v in actual.items() if k not in allowed} == {
                k:v for k,v in original.items() if k not in allowed}
            aspects=next(x['value'] for x in p['selected_components'] if x['id']=='personality_bfas_aspects')
            assert {x['id']:x['poang'] for x in actual['personlighet_aspekter']['aspekter']}==aspects
            checks.append('Complete shared facts/core/work and ten aspects preserved: '+arm+'/'+c['id'])
            folder=a.run/'arms'/arm/'stages'/c['id'];path=a.run/'arms'/arm/'profiles'/(c['id']+'.json')
            if not path.exists():continue
            profile=read(path);raw=parse_json(read(folder/'life.attempt1.json')['receipt']['text'])
            notes,receipt,life=converted(raw,c,arm)
            assert raw==read(folder/'life.json')['result'] and receipt==read(folder/'material_adapter.json')
            assert life==profile['life_record'] and choose_entrypoint(life,c['id'],0)==profile['entrypoint_plan']
            plan=profile['narrative_selection']
            expected=guide.build_payload(profile['base'],profile['selected_components'],life,plan['anchors'],
                plan['passages'],established_work=profile['established_work'],entrypoint=profile['entrypoint_plan'],
                precise=True,scope_clarifications=True,relationship_context=profile['relationship_context'])
            request=read(folder/'prose.attempt1.json')['receipt']['request']
            assert request['messages']==[{'role':'system','content':guide.SYSTEM},
                                         {'role':'user','content':payload_text(expected)}]
            assert len(profile['texts'])==11 and all(profile['texts'].values())
            outputs.append({'id':c['id'],'arm':arm,'profile_sha256':sha(path),'fields':11,'lists':2,
                'notes':len(notes['details']),'sequence_count':sum(m['kind']=='sequence' for m in raw.get('material',[])),
                'step_count':sum(len(m.get('steps',[])) for m in raw.get('material',[])),
                'reference_changes':len(receipt['reference_changes']),
                'major_attribute_additions':raw['major_attribute_additions'],
                'words':sum(len(text.split()) for text in profile['texts'].values())})
            checks.append('Exact raw/compiled life, opening, full writer request and final fields: '+arm+'/'+c['id'])
    result={'checks':checks,'outputs':outputs,'usage':summary['usage'],
            'unknown_dispatches':summary['unknown_dispatches'],
            'fields':sum(x['fields'] for x in outputs),'lists':sum(x['lists'] for x in outputs),
            'scope':'Mechanical reconstruction only; no claim of correct fictional meaning, good Swedish or population realism.'}
    (a.run/'execution_verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'checks':len(checks),'profiles':len(outputs),'fields':result['fields'],'lists':result['lists']}))


if __name__=='__main__':main()
