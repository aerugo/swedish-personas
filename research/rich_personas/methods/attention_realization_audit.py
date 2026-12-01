"""Freeze concrete attention/realization evidence; no automated literary rating."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'artifacts/rich/attention_realization_trace_v1'
def read(path):return json.loads(path.read_text())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def run():
    if OUT.exists():raise ValueError('Preserve existing audit')
    measurement=ROOT/'artifacts/rich/gemma_measurement_contract_pair3_v2'
    sources={};rows=[];eva=[]
    for branch in ['control','typed','completion/control','completion/typed']:
        for path in sorted((measurement/branch/'profiles').glob('*.json')):
            p=read(path);payload_path=measurement/branch/'stages'/p['id']/'writer_payload.json';w=read(payload_path)
            for source in [path,payload_path]:sources[str(source.relative_to(ROOT))]=sha(source)
            rows.append({'id':p['id'],'name':p['base']['name'],'arm':p['experimental_arm'],
                'life_notes':len(p['life_record']['details']),'writer_notes':len(w['berattelsematerial']),
                'priority_notes':sum(d['prioriterad'] for d in w['berattelsematerial']),
                'selected_anchors':len(w['prioriterade_uppgifter'])})
            if p['id']=='18cb8dc014de407e2d3c8324623e6e65' and p['experimental_arm']=='typed':
                for ident in ['d05','d06']:
                    d=next(d for d in w['berattelsematerial'] if d['id']==ident)
                    original=next(d for d in p['life_record']['details'] if d['id']==ident)
                    assert d['text']==original['text'] and d['prioriterad'] is True
                    eva.append({'id':ident,'text':d['text'],'writer_priority':True,
                        'life_json_path':'/life_record/details/'+str(p['life_record']['details'].index(original)),
                        'writer_json_path':'/berattelsematerial/'+str(w['berattelsematerial'].index(d)),
                        'final_outcome':'Not meaningfully realized in the final portrait, per complete editorial reading; this is an authored judgment, not a string-based semantic classifier.'})
    authored=ROOT/'artifacts/rich/gemma_enriched_material_pair3/cases.json';cases=read(authored)
    sources[str(authored.relative_to(ROOT))]=sha(authored);edits=[]
    for c in cases:
        before={d['id']:d for d in c['payloads']['control']['berattelsematerial']}
        after={d['id']:d for d in c['payloads']['enriched']['berattelsematerial']}
        for change in c['changes']:
            ident=change['id'];assert change['old_text']==before[ident]['text'];assert change['new_text']==after[ident]['text']
            assert before[ident]['prioriterad']==after[ident]['prioriterad']
            edits.append({'person_id':c['id'],'detail_id':ident,'writer_priority':after[ident]['prioriterad'],**change})
    assert len(edits)==15 and len(rows)==6 and len(eva)==2
    preferred=ROOT/'artifacts/rich/gemma_styleguide_v1_8k/profiles.jsonl'
    sources[str(preferred.relative_to(ROOT))]=sha(preferred)
    positives=[]
    for p in map(json.loads,preferred.read_text().splitlines()):
        keys=['arts_persona','persona'] if p['base']['name']=='Stig Nilsson' else ['cultural_background','professional_persona']
        for key in keys:positives.append({'id':p['id'],'name':p['base']['name'],'field':key,'text':p['texts'][key],
            'scope':'User-preferred direction with known flaws; not an error-free gold standard.'})
    OUT.mkdir(parents=True)
    for name,obj in [('verification.json',{'source_hashes':sources,'pairs':3,'selected_authored_edits':15,
        'all_eva_focus_notes_reached_writer_as_priorities':True,'new_inference_calls':0,
        'claim_scope':'Mechanical input/preservation checks. Interpretive conclusions remain editorial.'}),
        ('attention.json',rows),('eva_priority_loss.json',eva),('authored_edits.json',edits),('preferred_examples.json',positives)]:
        (OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'portraits':len(rows),'authored_edits':len(edits),'eva_prioritized_notes':len(eva),'preferred_fields':len(positives)}))

if __name__=='__main__':run()
