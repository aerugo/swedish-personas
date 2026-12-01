"""Verify and describe the user-requested, unselected twenty-person checkpoint."""
import collections
import hashlib
import json
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
from rich_export import export_run
from grounded_population import FIELDS

ORIGINAL = ROOT / 'artifacts/rich/gemma_current30_fresh20'
RUN = ROOT / 'artifacts/rich/gemma_current30_fresh20_verified'
PHASES=[ORIGINAL, ROOT/'artifacts/rich/gemma_current30_fresh20_completed',
        ROOT/'artifacts/rich/gemma_current30_fresh20_delivery',
        ROOT/'artifacts/rich/gemma_current30_fresh20_final', RUN]
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
read = lambda p: json.loads(p.read_text())

def write(name, obj):
    (RUN/name).write_text(json.dumps(obj, ensure_ascii=False, indent=2)+'\n')

m = read(RUN/'manifest.json')
rows = read(RUN/'sampled.json')
profiles = [json.loads(s) for s in (RUN/'profiles.jsonl').read_text().splitlines() if s.strip()]
assert len(rows) == len(profiles) == 20
assert [p['id'] for p in profiles] == [p['id'] for p in rows]
original_manifest=read(ORIGINAL/'manifest.json')
assert original_manifest['fresh_inference'] and original_manifest['reuse_run'] is None
assert 'development_selection' not in m and 'development_selection' not in original_manifest
assert rows==read(ORIGINAL/'sampled.json')
changed_code={name for name,h in m['source_code_hashes'].items()
              if original_manifest['source_code_hashes'].get(name)!=h}
assert changed_code=={'src/rich_origin_repair.py','src/rich_birth_chronology.py'}
assert m['source_input_hashes']==original_manifest['source_input_hashes']
original_profiles=[json.loads(s) for s in (ORIGINAL/'profiles.jsonl').read_text().splitlines() if s.strip()]
for phase in PHASES[:-1]:
    assert read(phase/'sampled.json')==rows
    phase_hashes=read(phase/'manifest.json')['source_code_hashes']
    assert set(phase_hashes)==set(m['source_code_hashes'])
    assert {name for name,h in phase_hashes.items() if original_manifest['source_code_hashes'][name]!=h} <= changed_code
    for old in [json.loads(s) for s in (phase/'profiles.jsonl').read_text().splitlines() if s.strip()]:
        current=next(p for p in profiles if p['id']==old['id'])
        for key in ('base','initial_components','selected_components','life_record','texts',
                    'skills_and_expertise_list','hobbies_and_interests_list','work_record'):
            assert current[key]==old[key], (str(phase),old['id'],key)
assert not read(RUN/'failures.json')
for key, folder in [('source_code_hashes','code_snapshot'),('source_input_hashes','source_inputs')]:
    for name, digest in m[key].items():
        assert sha(ROOT/name) == digest, name
        assert sha(RUN/folder/name) == digest, name
for p in profiles:
    assert set(p['texts']) == set(FIELDS)
    assert all(isinstance(t,str) and t.strip() for t in p['texts'].values())
    assert all(isinstance(p[k],list) for k in ('skills_and_expertise_list','hobbies_and_interests_list'))
    assert p == read(RUN/'profiles'/(p['id']+'.json'))

(RUN/'development_export').mkdir(exist_ok=True)
exp = export_run(RUN,RUN/'development_export/personas.parquet',allow_development=True)
assert exp['rows'] == 20 and exp['dropped_records'] == 0
calls = []
for path in sorted((RUN/'stages').glob('*/*.attempt*.json')):
    a=read(path); receipt=a.get('receipt',{})
    response=receipt.get('response',{})
    finish=[c.get('finish_reason') for c in response.get('choices',[])]
    stage=path.name.split('.')[0]
    attempt_number=int(path.stem.split('attempt')[1])
    cache_path=path.with_name(stage+'.json')
    validations=read(cache_path).get('validation_attempts',[]) if cache_path.exists() else []
    validation=next((v for v in validations if v['attempt']==attempt_number),{})
    calls.append({'id':path.parent.name,'stage':path.name.split('.')[0],
                  'attempt':attempt_number,
                  'path':str(path.relative_to(RUN)),'sha256':sha(path),
                  'usage':receipt.get('usage',{}),'finish_reasons':finish,
                  'validation_errors':validation.get('errors',[]),
                  'normalization':validation.get('normalization',[]),
                  'reused_from':a.get('reused_from'),
                  'transport_errors':receipt.get('transport_errors',[])})
pending=[str(p.relative_to(RUN)) for p in (RUN/'stages').glob('*/*.dispatch*.json')
         if not p.with_name(p.name.replace('.dispatch','.attempt')).exists()]
assert not pending
# Count fresh provider calls across original and recovery, including rejected
# first life responses, while excluding exact-response replays.
fresh_calls=[]
for folder in PHASES:
    for path in sorted((folder/'stages').glob('*/*.attempt*.json')):
        a=read(path)
        if a.get('reused_from'):continue
        receipt=a['receipt']
        fresh_calls.append({'path':str(path.relative_to(ROOT)), 'sha256':sha(path),
                            'stage':path.name.split('.')[0], 'usage':receipt.get('usage',{}),
                            'attempt':int(path.stem.split('attempt')[1]),
                            'response_id':receipt.get('response',{}).get('id'),
                            'request_sha256':receipt.get('request_sha256')})
provider_ids=[c['response_id'] for c in fresh_calls if c['response_id']]
assert len(provider_ids)==len(set(provider_ids))
usage={k:sum(c['usage'].get(k,0) or 0 for c in fresh_calls) for k in ('prompt_tokens','completion_tokens','total_tokens')}
words=[sum(len(t.split()) for t in p['texts'].values()) for p in profiles]
briefs=collections.Counter(read(p)['selected'] for p in (RUN/'stages').glob('*/writer_budget_selection.json'))
traits=[]
for p in profiles:
    c={c['id']:c for c in p['selected_components']}
    traits.append({'id':p['id'],'age':p['base']['age'],
                   'domains':len(c.get('personality_big_five',{}).get('value',{})),
                   'aspects':len(c.get('personality_bfas_aspects',{}).get('value',{}))})
    if p['base']['age']<16:assert traits[-1]['domains']==traits[-1]['aspects']==0
    else:assert traits[-1]['domains']==5 and traits[-1]['aspects']==10
terms={
 'precision':r'\bprecision\b','ordning':r'\bordning\b','struktur (word stem)':r'\bstruktur\w*',
 'lugn (word stem)':r'\blugn\w*','balans (word stem)':r'\bbalans\w*',
 'återhämtning (word stem)':r'\båterhämt\w*','besitter':r'\bbesitter\b',
 'woodworking vocabulary':r'\b(?:träslöjd\w*|träarbete\w*|snickeri\w*|snickra\w*)'}
lexical=[]
for label,pattern in terms.items():
    counts=[len(re.findall(pattern,' '.join(p['texts'].values()),re.I)) for p in profiles]
    lexical.append({'term':label,'regex':pattern,'people':sum(n>0 for n in counts),
                    'occurrences':sum(counts),'ids':[p['id'] for p,n in zip(profiles,counts) if n]})
openings={field:[{'id':p['id'],'name':p['base']['name'],'opening':re.split(r'(?<=[.!?])\s+',p['texts'][field])[0]} for p in profiles]
          for field in ('persona','cultural_background','skills_and_expertise','healthcare_persona')}
evidence={
 'scope':'Fresh unselected development sample; actual current generator; no causal improvement or population acceptance claim.',
 'manifest_sha256':sha(RUN/'manifest.json'),'profiles_jsonl_sha256':sha(RUN/'profiles.jsonl'),
 'model':m['model'],'recipe':m['recipe'],'seed':m['seed'],
 'all_sampled_ids_preserved_in_order':True,'people':20,'fields':220,'lists':40,
 'age_range':[min(p['base']['age'] for p in profiles),max(p['base']['age'] for p in profiles)],
 'words':{'min':min(words),'median':statistics.median(words),'max':max(words),'total':sum(words)},
 'classifier_scores':dict(collections.Counter(p['believability']['score'] for p in profiles)),
 'editor_calls':sum(c['stage']=='editor' for c in calls),'review_calls':sum(c['stage']=='review' for c in calls),
 'requests':calls,'fresh_provider_calls':fresh_calls,'usage':usage,'request_count':len(fresh_calls),
 'stages':dict(collections.Counter(c['stage'] for c in calls)),
 'retry_request_count':sum(c['attempt']>1 for c in fresh_calls),
 'pending_dispatches':pending,
 'recovery':{'original_complete':len(original_profiles),'original_failures':read(ORIGINAL/'failures.json'),
             'earlier_complete_texts_lists_life_work_and_facts_unchanged':True,
             'original_profiles_sha256':sha(ORIGINAL/'profiles.jsonl'),
             'source_code_changes':sorted(changed_code),
             'repair_preflight_sha256':sha(RUN/'repair_preflight.json'),
             'source_inputs_unchanged':True,
             'replayed_receipts':sum(bool(c['reused_from']) for c in calls),
             'new_recovery_calls':sum(not c['path'].startswith(str(ORIGINAL.relative_to(ROOT))+'/') for c in fresh_calls),
             'rounds':len(PHASES)-2,
             'final_verification_replay_new_calls':sum(not c['reused_from'] for c in calls),
             'phase_summaries':[{'path':str(p.relative_to(ROOT)),
                                 'complete':read(p/'summary.json')['fully_completed_n'],
                                 'failures':read(p/'failures.json'),
                                 'profiles_sha256':sha(p/'profiles.jsonl')} for p in PHASES]},
 'writer_briefs':dict(briefs),'personality_coverage':traits,
 'component_edit_count':sum(p['initial_components']!=p['selected_components'] for p in profiles),
 'source_code_files_verified':len(m['source_code_hashes']),
 'source_input_files_verified':len(m['source_input_hashes']),
 'export':{k:exp[k] for k in ('rows','dropped_records','work_profile_count','export_status','acceptance_issues')},
 'export_files_verified':len(exp['output_sha256']),
 'experimental_realizations_library_active':False,'manual_prose_edits':False,'production_active':False}
write('execution_evidence.json',evidence)
write('lexical_diagnostics.json',{'scope':'Descriptive exact word/stem counts in twenty texts, not automatic quality judgments, personality prevalence or semantic motive detection.',
                               'profiles_jsonl_sha256':sha(RUN/'profiles.jsonl'),'terms':lexical,'openings':openings})
print(json.dumps({k:evidence[k] for k in ('people','words','classifier_scores','request_count','usage','retry_request_count','writer_briefs','export')},ensure_ascii=False))
