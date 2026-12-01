"""Bind the reviewed integrated-cohort errors to their earliest saved stages."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / 'artifacts/rich/gemma_integrated30_fresh12_budget_recovered'
OUT = ROOT / 'artifacts/rich/integrated_error_trace_v1'
people = {p['base']['name']:p for p in map(json.loads,(RUN/'profiles.jsonl').read_text().splitlines())}
findings = []


def witness(name, note_ids, fields, source_ids):
    p=people[name];folder=RUN/'stages'/p['id']
    receipts={stage:json.loads((folder/(stage+'.attempt1.json')).read_text())
              for stage in ('life','prose')}
    payloads={stage:json.loads(envelope['receipt']['request']['messages'][1]['content'])
              for stage,envelope in receipts.items()}
    notes=[{'path':f'life_record.details[{i}]','value':d} for i,d in enumerate(p['life_record']['details']) if d['id'] in note_ids]
    visible=[{'path':f'berattelsematerial[{i}]','value':d} for i,d in enumerate(payloads['prose']['berattelsematerial']) if d['id'] in note_ids]
    assert [n['value']['text'] for n in notes]==[n['value']['text'] for n in visible]
    selection=[c for c in p['narrative_selection']['passages']['candidates'] if c['id'] in ['detail:'+d for d in note_ids]]
    return {'person_id':p['id'],'name':name,'age':p['base']['age'],
        'source_rows':[r for r in payloads['life']['components']['items'] if r['id'] in source_ids],
        'household':p['life_record']['household'],'family_accounting':p['life_record']['family_accounting'],
        'timeline':p['life_record']['timeline'],'life_notes':notes,'writer_notes':visible,
        'selection':selection,'finished_fields':{f:p['texts'][f] for f in fields},
        'bindings':{stage:{'path':str((folder/(stage+'.attempt1.json')).relative_to(ROOT)),
            'sha256':hashlib.sha256((folder/(stage+'.attempt1.json')).read_bytes()).hexdigest(),
            'request_sha256':r['receipt']['request_sha256']} for stage,r in receipts.items()}}


cases=[
 ('Adam Halling',['d02','d03'],['career_goals_and_ambitions'],['registered_own_child_count_group','som_reading_to_child'],
  'family_role','writer','The complete own-child record names daughter Linn. The note establishes reading to Linn\'s children. The writer calls Adam farfar, changing the maternal-side grandfather relationship, and omits the reading. All note text was present and d03 selected. No new son or other grandchild relationship was established.'),
 ('Christer Nilsson',['d01','d03'],['cultural_background'],['migration_residence_history'],
  'elapsed_time_and_unresolved_residence','writer_and_life',
  'Current age 62 and house-move age 53 imply roughly nine years, not the malformed trevton in final prose. Separately, young-adult arrival plus seven accumulated Swedish years already occurs in d01; multiple residence periods could explain it, but are not established. The source only assigns 5–9 accumulated years. The exact seven is fictional within that interval. Arithmetic alone cannot resolve the residence story.'),
 ('Olivia Söderlund',['d09'],['professional_persona','healthcare_persona'],['som_union_membership','volunteering_interest_union','health_anxiety_severity'],
  'alternative_explanation_and_clinical_scope','life_then_writer',
  'The life note proposes volunteering OR a short extra job as an explanation for membership. The writer selects volunteering as the cause. Membership and volunteering are compatible sampled facts; neither source establishes that causal story. This is an invented explanation, not proof the combination is impossible or a ban on ordinary fiction. The final healthcare text denies clinical anxiety; the assignment concerns reported symptoms, not clinical diagnosis. It does NOT give Olivia a positive anxiety diagnosis.'),
 ('Maria Wallin',['d05','d06'],['hobbies_and_interests','arts_persona'],['som_reading_to_child','som_drawing_painting'],
  'flattened_interaction','selection_and_writer',
  'Both complete notes reach the writer. Reading note d05 is protected and selected. The linked drawing reaction d06 is marked incidental, drawn at p=.2 and not selected; it has no dependency link to d05. The prose nevertheless includes drawing but separates it from the reading interruption. Selection may contribute; causation is not identified. This is an editorial loss, not a factual contradiction or a requirement to include every note.'),
]
for name,notes,fields,sources,kind,stage,interpretation in cases:
    findings.append({'kind':kind,'first_relevant_stage':stage,'interpretation':interpretation,
                     **witness(name,notes,fields,sources)})
OUT.mkdir(parents=True,exist_ok=True)
audit={'scope':'Nonblind source-to-note-to-selection-to-prose trace; no new inference, generated text edits or population conclusions.',
    'source_profiles_sha256':hashlib.sha256((RUN/'profiles.jsonl').read_bytes()).hexdigest(),
    'findings':findings,'decision':'Separate continuity arithmetic, invented explanation, measurement scope and editorial selection. Do not treat all four as factual errors or suppress compatible fiction.'}
(OUT/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'people':len(findings),'note_texts_present_exactly':sum(len(f['life_notes']) for f in findings),'new_inference':0}))
