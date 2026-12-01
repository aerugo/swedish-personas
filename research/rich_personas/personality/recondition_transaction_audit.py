"""Frozen synthetic interventions; no LLM or Swedish validity claim."""
import copy
import hashlib
import json
import random
import statistics
import sys
from collections import Counter
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'src'))
from rich_crime_history import PARENT,FRAUD
from rich_personality_history_integration import prepare,history_bundle
from rich_personality_joint import JointPersonalitySampler,digest
from rich_personality_joint_state import marginal_specification
from rich_personality_recondition import HistoryEditTransaction,VERSION,PERSONALITY
from rich_pipeline import sample_rich,HISTORY_PERSONALITY_RECIPE,source_code_hashes,write_fixed_json

RUN=ROOT/'artifacts/rich/recondition_transaction128_v1'
PLAN=Path(__file__).with_name('RECONDITION_TRANSACTION_PLAN_2026-11-29.md')


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def write_lines(p,rows):
    raw=''.join(json.dumps(r,ensure_ascii=False,allow_nan=False)+'\n' for r in rows)
    if p.exists():assert p.read_text()==raw
    else:p.write_text(raw)


def proposal(pairs,classification='incoherent'):
    return {'classification':classification,
            'reason':'Constructed intervention to test transaction mechanics; not an LLM plausibility finding.',
            'edits':[{'id':i,'value':v,'reason':'Deliberate numerical stress intervention, not empirical evidence.',
                      'basis':'model_judgment'} for i,v in pairs]}


def values(assignments):return {a['id']:a['value'] for a in assignments}


def distribution(records):
    if not records:return {'n':0}
    out={'n':len(records),'parent_yes':sum(r[PARENT]=='yes' for r in records),
         'subset_yes':sum(r[FRAUD]=='yes' for r in records)}
    out['parent_rate']=out['parent_yes']/out['n'];out['subset_rate']=out['subset_yes']/out['n']
    out['means']={group:{k:statistics.mean(r[group][k] for r in records) for k in records[0][group]}
                  for group in PERSONALITY}
    return out


def main():
    RUN.mkdir(parents=True,exist_ok=True)
    rows,registry=sample_rich(128,2026112998,recipe=HISTORY_PERSONALITY_RECIPE,persist_joint_state=True)
    hashes=source_code_hashes()
    extras={str(p.relative_to(ROOT)):sha(p) for p in (Path(__file__),PLAN)}
    write_fixed_json(RUN/'manifest.json',{'version':VERSION,'n':128,'seed':2026112998,
        'recipe':HISTORY_PERSONALITY_RECIPE,'rows_sha256':digest(rows),'registry_sha256':digest(registry),
        'code_sha256':hashes,'extra_sha256':extras,'inference_calls':0,'production_active':False,
        'scope':'Constructed numerical interventions; not model decisions, representative validity, or literary evidence.'})
    write_fixed_json(RUN/'registry.json',registry);write_lines(RUN/'rows.jsonl',rows)
    for name,expected in {**hashes,**extras}.items():
        p=RUN/'code_snapshot'/name;p.parent.mkdir(parents=True,exist_ok=True)
        data=(ROOT/name).read_bytes();assert hashlib.sha256(data).hexdigest()==expected
        if p.exists():assert p.read_bytes()==data
        else:p.write_bytes(data)
    module=registry['personality_joint_module']
    joint=JointPersonalitySampler(module['target_weights'],strength=1,target_scope=module['target']['target_scope'])
    api=HistoryEditTransaction(prepare(joint,copy.deepcopy(registry)))
    before_sha=digest(rows);rng=random.getstate()
    linked=[r for r in rows if r['components']['personality_history_receipt']['status']=='conditioned_research']
    skipped=[{'id':r['id'],'receipt':r['components']['personality_history_receipt']} for r in rows if r not in linked]
    populations={'before':[],'no_action':[],'parent_flip':[],'subset_before':[],'subset_flip':[]}
    evidence=[];changed_latent=0;changed_aspects=0;subset_count=0
    for row in linked:
        old=values(row['components']['assignments']);populations['before'].append(old)
        flip=[(PARENT,'no' if old[PARENT]=='yes' else 'yes')]
        if old[FRAUD]=='yes':flip.append((FRAUD,'no'))
        scenarios=[('no_action',{'score':4},proposal([],classification='unusual_credible')),
                   ('parent_flip',{'score':1},proposal(flip))]
        if old[PARENT]=='yes':
            scenarios.append(('subset_flip',{'score':1},proposal([(FRAUD,'no' if old[FRAUD]=='yes' else 'yes')])))
            populations['subset_before'].append(old)
        for name,assessment,edit in scenarios:
            tx=api.apply(row,assessment,edit)
            assert api.restore(json.loads(json.dumps(tx)),row,assessment,edit)==tx
            new=values(tx['selected_components']);populations[name].append(new)
            assert not(new[FRAUD]=='yes' and new[PARENT]!='yes')
            assert len(new['personality_big_five'])==5 and len(new['personality_bfas_aspects'])==10
            if name=='no_action':assert tx['selected_components']==row['components']['assignments']
            else:
                calc=tx['conditioning_calculation'];source=history_bundle(row['components']['assignments'])
                assert marginal_specification(calc['history_input'])==marginal_specification(source)
                assert all('draw' not in a and 'probabilities' not in a['distribution'] for a in calc['history_input']['assignments'])
                edited={e['id'] for e in edit['edits']}
                old_by_id={a['id']:a for a in row['components']['assignments']}
                for a in tx['selected_components']:
                    if a['id'] not in PERSONALITY|edited:assert a==old_by_id[a['id']]
                    if a['id'] in edited:assert a['origin']=='model_plausibility_edit'
                if name=='parent_flip':
                    changed_latent+=any(tx['changes']['latent_domains'])
                    changed_aspects+=any(tx['changes']['aspects'].values())
                else:
                    subset_count+=1
                    assert not any(tx['changes']['latent_domains']) and not any(tx['changes']['aspects'].values())
            path=RUN/'transactions'/name/(row['id']+'.json');write_fixed_json(path,tx)
            evidence.append({'id':row['id'],'scenario':name,'assessment':assessment,'proposal':edit,
                             'path':str(path.relative_to(RUN)),'sha256':sha(path)})
    assert digest(rows)==before_sha and random.getstate()==rng
    for name,expected in {**hashes,**extras}.items():assert sha(ROOT/name)==sha(RUN/'code_snapshot'/name)==expected
    summary={'passed':True,'n':len(rows),'linked':len(linked),'outside_scope':len(skipped),
        'fallback_counts':dict(Counter(x['receipt'].get('reason',x['receipt']['status']) for x in skipped)),
        'transactions':len(evidence),'no_action_exact':len(linked),'parent_flip_latent_changed':changed_latent,
        'parent_flip_any_aspect_changed':changed_aspects,'subset_only_scores_exact':subset_count,
        'populations':{k:distribution(v) for k,v in populations.items()},
        'source_and_unrelated_values_preserved':True,'original_rows_unchanged':True,'global_rng_unchanged':True,
        'inference_calls':0,'production_active':False,'runtime_export_integration':False,
        'interpretation':'Reconditioning repairs conditional consistency. Constructed edit rates distort margins; this does not certify an actual edit policy or prose.'}
    write_fixed_json(RUN/'summary.json',summary);write_fixed_json(RUN/'transactions.json',evidence)
    write_fixed_json(RUN/'outside_scope.json',skipped)
    print(json.dumps({k:v for k,v in summary.items() if k not in ('populations','fallback_counts')},ensure_ascii=False))
    print(json.dumps({k:{j:v for j,v in p.items() if j!='means'} for k,p in summary['populations'].items()}))


if __name__=='__main__':main()
