"""Offline proof of a narrow provenance-label repair on Christina's failed raw life."""
import copy
import hashlib
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'src'))
from rich_pipeline import parse_json,validate_life,LIFE_SCHEMA_VERSION
from rich_material import validate_material_annotations
from rich_reliability import empirical_origin_errors
RUN=ROOT/'artifacts/rich/gemma_reliability24_fresh3'
IDENT='4a0f78ffe9f663070735f6108e3c4fde'

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def digest(v):return hashlib.sha256(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def main():
    rawpath=RUN/'stages'/IDENT/'life.attempt1.json'
    raw=json.loads(rawpath.read_text())['receipt']['text']
    life=parse_json(raw)
    row=next(r for r in json.loads((RUN/'sampled.json').read_text()) if r['id']==IDENT)
    candidates=json.loads((RUN/'stages'/IDENT/'candidates.json').read_text())
    assignments=candidates[candidates['selected']]
    origins={c['id']:c.get('origin') for c in assignments}
    def errors(value):
        return validate_life(value,row,assignments,schema_version=LIFE_SCHEMA_VERSION,
            context_references=True,require_timeline_shape=True,require_source_origins=True)+validate_material_annotations(value)
    before=errors(life)
    assert len(before)==1 and 'personal_religious_affiliation' in before[0] and 'empirical_assignment cannot promote' in before[0],before
    repaired=copy.deepcopy(life);changes=[]
    for i,item in enumerate(repaired['major_attributes']):
        if item.get('origin')!='empirical_assignment':continue
        bad={ident:origins[ident] for ident in item.get('component_ids',[])
             if origins.get(ident) in {'model_prior_assignment','model_plausibility_edit','derived'}}
        if not bad:continue
        old={'origin':item['origin'],'reason':item['reason']}
        item['origin']='model_prior_assignment'
        item['reason']=item['reason'].rstrip()+ ' Ursprungsnormalisering: '+', '.join(k+'='+v for k,v in sorted(bad.items()))+'; komponentvärden och sakuppgift oförändrade.'
        changes.append({'major_attribute_index':i,'attribute':item['attribute'],'component_origins':bad,'before':old,
                        'after':{'origin':item['origin'],'reason':item['reason']}})
    assert len(changes)==1
    after=errors(repaired);assert not after,after
    restored=copy.deepcopy(repaired)
    for change in changes:
        i=change['major_attribute_index'];restored['major_attributes'][i].update(change['before'])
    assert restored==life
    result={'status':'offline_prototype_only','person_id':IDENT,'source_receipt_sha256':sha(rawpath),
            'original_life_sha256':digest(life),'repaired_life_sha256':digest(repaired),
            'before_errors':before,'after_errors':after,'changes':changes,
            'facts_and_all_other_life_content_unchanged':True,'inference_dispatched':False,
            'claim':'The first complete raw life can be made schema-valid by a recorded origin/reason metadata correction alone. No change to the failed 0.24 run or profile is implied.',
            'repaired_life':repaired}
    target=RUN/'christina_origin_repair_prototype.json';target.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'passed':True,'changed_ledger_entries':len(changes),'all_other_content_unchanged':True,'new_inference':False}))
if __name__=='__main__':main()
