"""Exact state/replay comparison against the earlier two-order cohort."""
import copy
import hashlib
import itertools
import json
import random
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
from grounded_population import PopulationSampler
from rich_crime_history import CrimeHistorySampler, PARENT, FRAUD
from rich_personality import TRAITS
from rich_personality_history import HistoryPersonalitySampler
from rich_personality_history_integration import ASSUMPTIONS, EFFECT_ID, history_bundle
from rich_personality_joint import JointPersonalitySampler, digest
from rich_personality_joint_state import JointHistoryState, marginal_specification, VERSION
from rich_personality_target import from_population_sampler
from rich_pipeline import sample_rich, HISTORY_PERSONALITY_RECIPE

HERE = Path(__file__).parent
PRIOR = ROOT / 'artifacts/rich/history_route_numeric_v1'
OUT = ROOT / 'artifacts/rich/joint_state_v1_py313'
N = 512


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n')


def main():
    if OUT.exists():
        raise ValueError('Preserve prior run; output already exists')
    OUT.mkdir(parents=True)
    started = time.monotonic()
    prior = read(PRIOR / 'manifest.json')
    # The old cohort remains immutable. Verify its archived inputs and current
    # corresponding files; new independent modules do not invalidate its ledger.
    for relative, expected in prior['frozen_sha256'].items():
        assert sha(ROOT / relative) == sha(PRIOR / 'snapshot' / relative) == expected, relative
    frozen_paths = list((ROOT/'src').glob('*.py')) + [Path(__file__),
        HERE/'JOINT_STATE_PLAN_2026-11-29.md', ROOT/'tests/test_rich_personality_joint_state.py']
    frozen = {str(p.relative_to(ROOT)):sha(p) for p in frozen_paths}
    for path in frozen_paths:
        target = OUT/'snapshot'/path.relative_to(ROOT)
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(path.read_bytes())
    manifest = {'version':VERSION,'status':'running','eligible_prefix':N,
        'prior_manifest_sha256':sha(PRIOR/'manifest.json'),
        'prior_cohort_sha256':sha(PRIOR/'cohort.jsonl'),
        'prior_frozen_sha256':prior['frozen_sha256'], 'frozen_sha256':frozen,
        'scenarios':prior['scenarios'],'seed':prior['seed'],
        'runtime':sys.version,'inference_calls':0,'production_active':False}
    write(OUT/'manifest.json',manifest)
    pop = PopulationSampler()
    weights, target = from_population_sampler(pop)
    joint = JointPersonalitySampler(weights,strength=1,target_scope=target['target_scope'])
    assert joint.receipt == prior['occupation_receipt']
    crime = CrimeHistorySampler(transport='nearest_cohort')
    assert crime.registry_metadata() == prior['history_adapter']
    mappings = read(HERE/'history_measurement_mappings_2026-11-29.json')['mappings']
    apis = {}
    for name,(mapping,strength) in prior['scenarios'].items():
        sampler = HistoryPersonalitySampler(joint,mappings[mapping],
            coefficient=prior['coefficient']['b_log_odds'],strength=strength,
            effect_source=EFFECT_ID,assumptions=ASSUMPTIONS)
        apis[name] = JointHistoryState(sampler)
    specimens, counts = [], Counter()
    max_public_gap = 0
    with (PRIOR/'cohort.jsonl').open() as source, (OUT/'checks.jsonl').open('w') as checks, (OUT/'inputs.jsonl').open('w') as inputs:
        for index,line in enumerate(itertools.islice(source,N)):
            old = json.loads(line)
            base = pop.sample_one(prior['seed'],old['base_index'])
            hist = crime.sample(base,random.Random(f"route-fixed-history:{prior['seed']}:{base['uuid']}"))
            before = digest([base,hist])
            assert base['uuid'] == old['uuid'] and before == old['fixed_sha256']
            spec = marginal_specification(hist)
            legacy = {k:v for k,v in spec.items() if k not in ('version','source_frame')}
            assert digest(legacy) == old['specification_sha256']
            inputs.write(json.dumps({'base_index':old['base_index'],'base':base,'history':hist},ensure_ascii=False)+'\n')
            for name,api in apis.items():
                for route in ('forward','reverse'):
                    state = (api.new(base,prior['seed'],spec) if route=='forward'
                             else api.fixed(base,prior['seed'],hist))
                    anchors = {'specification':spec} if route=='forward' else {'fixed_history':hist}
                    restored = api.restore(json.loads(json.dumps(state,allow_nan=False)),base,prior['seed'],**anchors)
                    assert digest(restored)==digest(state)
                    ref=old['scenarios'][name][route]
                    assert state['latent_domains']==ref['domains']
                    assert [state['public_domain_scores'][t] for t in TRAITS]==ref['scores']
                    assert int(state['outcomes'][PARENT]['value']=='yes')==ref['history']
                    assert int(state['outcomes'][FRAUD]['value']=='yes')==ref['fraud']
                    assert state['parent_likelihood_at_domains']==ref['probability']
                    assert state['route_receipt'].get('proposals',0)==ref['proposals']
                    assert len(state['aspect_receipt']['scores'])==10
                    assert state['outcomes'][FRAUD]['value']!='yes' or state['outcomes'][PARENT]['value']=='yes'
                    rounded_z=[(state['public_domain_scores'][t]-50)/10 for t in TRAITS]
                    _,link=api._context(base,prior['seed'],spec)
                    gap=abs(state['parent_likelihood_at_domains']-link.probability(rounded_z))
                    max_public_gap=max(max_public_gap,gap)
                    counts['states']+=1
                    counts['states_with_clipped_domain']+=int(any(abs(d)>3 for d in state['latent_domains']))
                    counts['exact_round_trips']+=1
                    counts['exact_archived_matches']+=1
                    checks.write(json.dumps({'uuid':base['uuid'],'scenario':name,'route':route,
                        'state_sha256':state['state_sha256'],'public_score_likelihood_gap':gap,
                        'archived_match':True,'round_trip':True},ensure_ascii=False)+'\n')
                    if index<4:
                        specimens.append({'base_index':old['base_index'],'scenario':name,'state':state})
            assert digest([base,hist])==before
            if (index+1)%128==0:
                print(json.dumps({'eligible':index+1,'states':counts['states'],'seconds':round(time.monotonic()-started,1)}),flush=True)
    assert counts['states']==N*len(apis)*2
    write(OUT/'specimens.json',specimens)
    # Read actual saved JSON specimens back from disk and reconstruct once more.
    input_rows={r['base_index']:r for r in map(json.loads,(OUT/'inputs.jsonl').read_text().splitlines())}
    for item in read(OUT/'specimens.json'):
        row=input_rows[item['base_index']]; state=item['state']
        anchors=({'fixed_history':row['history']} if state['route']=='fixed_history' else
                 {'specification':marginal_specification(row['history'])})
        apis[item['scenario']].restore(state,row['base'],prior['seed'],**anchors)
    # Verify the real generation bundle adapter independently of the old route audit.
    rows,registry=sample_rich(64,2026112998,recipe=HISTORY_PERSONALITY_RECIPE)
    row_hash=digest(rows)
    generation_counts=Counter(); generation=[]
    for row in rows:
        status=row['components']['personality_history_receipt']['status']
        generation_counts[status]+=1
        if status=='conditioned_research':
            state=apis['kandler_reference'].from_generation_row(row)
            generation.append({'id':row['id'],'row_sha256':digest(row),'state':state})
    assert digest(rows)==row_hash
    write(OUT/'generation_states.json',generation)
    result={'status':'pass','eligible_prefix':N,'scenarios':len(apis),'counts':dict(counts),
        'full_specimens_reloaded':len(specimens),'generation_rows':len(rows),
        'generation_statuses':dict(generation_counts),'recovered_generation_states':len(generation),
        'generation_rows_sha256_before_and_after':row_hash,
        'maximum_probability_error_if_public_scores_were_used':max_public_gap,
        'fixed_input_changes':0,'inference_calls':0,'production_active':False,
        'elapsed_seconds':time.monotonic()-started,
        'limits':['Only the existing one-history/parent-subset model is covered.',
                  'Exact numerical compatibility is not empirical Swedish validation.',
                  'Aspect bridge still uses rounded domains, as in the existing recipe.',
                  'New state/forward outcomes are not activated in production generation/export.']}
    write(OUT/'results.json',result)
    manifest.update(status='complete',artifact_sha256={p.name:sha(p) for p in OUT.iterdir() if p.is_file() and p.name!='manifest.json'})
    write(OUT/'manifest.json',manifest)
    print(json.dumps(result),flush=True)


if __name__=='__main__':
    try:
        main()
    except Exception as error:
        if OUT.exists():
            write(OUT/'failure.json',{'type':type(error).__name__,'message':str(error)})
        raise
