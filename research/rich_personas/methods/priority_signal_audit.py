"""Verify which saved selection decisions actually reach the current writer."""

import sys
from pathlib import Path

# Explicit research entry point; archived modules are outside the current src tree.
sys.path[:0] = [str(Path(__file__).resolve().parents[3]),
                str(Path(__file__).resolve().parents[3] / "src")]
import copy
import hashlib
import json

ROOT=Path(__file__).resolve().parents[3]
from rich_styleguide import build_payload
from experiments.archive.rich_priority_view import build
from rich_writer_brief import build_brief

RUN=ROOT/'artifacts/rich/gemma_integrated30_fresh12_budget_recovered'
OUT=ROOT/'artifacts/rich/priority_signal_audit_v1'
profiles=list(map(json.loads,(RUN/'profiles.jsonl').read_text().splitlines()))
rows=[]
for p in profiles:
    folder=RUN/'stages'/p['id']
    saved=json.loads((folder/'prose.attempt1.json').read_text())['receipt']['request']
    payload=json.loads(saved['messages'][1]['content'])
    plans=p['narrative_selection'];plan=plans['passages']
    def full(passages):
        return build_payload(p['base'],p['selected_components'],p['life_record'],plans['anchors'],passages,
            established_work=p.get('established_work'),entrypoint=p['entrypoint_plan'],precise=True,
            scope_clarifications=True,relationship_context=p.get('relationship_context'))
    expected=full(plan)
    selection=json.loads((folder/'writer_budget_selection.json').read_text())
    if selection['selected']=='canonical':expected=build_brief(expected)
    assert expected==payload
    other=copy.deepcopy(plan)
    history=next(c for c in other['candidates'] if c['id']=='life:history')
    history['selected']=not history['selected']
    other['selected']=[copy.deepcopy(c) for c in other['candidates'] if c['selected']]
    assert full(plan)==full(other)
    original_view,_=build(payload,plan);changed_view,_=build(payload,other)
    assert original_view!=changed_view
    notes=[c for c in plan['candidates'] if c['id'].startswith('detail:')]
    rows.append({'id':p['id'],'name':p['base']['name'],'age':p['base']['age'],
        'notes':len(notes),'selected_notes':sum(c['selected'] for c in notes),
        'notes_with_dependencies':sum(bool(c['dependency_detail_ids']) for c in notes),
        'selected_history':not history['selected'],'factual_priority_rows':len(payload['prioriterade_uppgifter']),
        'detail_references_in_main_priorities':sum(bool(c.get('detail_ids')) for c in payload['prioriterade_uppgifter']),
        'history_selection_flip_changes_original_payload':False,
        'history_selection_flip_changes_proposed_view':True,
        'source_receipt_sha256':hashlib.sha256((folder/'prose.attempt1.json').read_bytes()).hexdigest()})
OUT.mkdir(parents=True,exist_ok=True)
audit={'scope':'Exact twelve-person data-flow audit; no inference or prose edits; no claim that priority shape caused literary quality.',
       'profiles_sha256':hashlib.sha256((RUN/'profiles.jsonl').read_bytes()).hexdigest(),'people':rows,
       'totals':{'people':len(rows),'notes':sum(r['notes'] for r in rows),'selected_notes':sum(r['selected_notes'] for r in rows),
                 'selected_histories':sum(r['selected_history'] for r in rows),'dead_history_selection_signals':len(rows)},
       'interpretation':'Note priority is represented by flags and ordering, but not the main priority list. History selection is a dead signal in this writer projection. The proposed view changes this interface, not the draw.'}
(OUT/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(audit['totals']))
