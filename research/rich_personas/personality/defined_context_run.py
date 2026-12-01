"""Paired life/writer diagnostic using actual production stages and frozen inputs."""

import sys
from pathlib import Path

# Explicit research entry point; archived modules are outside the current src tree.
sys.path[:0] = [str(Path(__file__).resolve().parents[3]),
                str(Path(__file__).resolve().parents[3] / "src")]
from experiments.archive import archive_source_hashes
import argparse
import copy
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor, as_completed

from inference_client import GroundedClient
from rich_family import family_diagnostics
from rich_material import choose_entrypoint, validate_material_annotations
from rich_origin_repair import repair_origin_labels
from experiments.archive.rich_personality_context import VERSION, replace_sketch
from rich_pipeline import (ASPECT_RECIPE, LIFE_SCHEMA_VERSION,
    ORIGIN_REPAIR_LIFE_VALIDATION_VERSION, StageRunner, cohort_summary, digest,
    life_field_diagnostics, source_code_hashes, validate_life,
    write_fixed_json, write_json, write_person_prose)
from rich_relationships import validate_interpretation
from rich_run_inputs import freeze_hashes, freeze_request_inputs, request_policy
from rich_salience import passage_selection

ROOT = Path(__file__).resolve().parents[3]
RECIPE = "defined-aspects-paired-life-diagnostic-0.1"
ARMS = ("sketch", "defined")


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def prepare(source, output):
    manifest = read(source / "manifest.json")
    assert manifest['recipe'] == ASPECT_RECIPE
    rows = read(source / "sampled.json")
    profiles = list(map(json.loads, (source / "profiles.jsonl").read_text().splitlines()))
    assert [r['id'] for r in rows] == [p['id'] for p in profiles]
    assert len(rows) == 3
    assert manifest['sample_sha256'] == digest(rows)
    source_hashes = {name: sha(source/name) for name in
                     ('manifest.json', 'sampled.json', 'profiles.jsonl', 'registry.json')}
    cases = []
    for row, profile in zip(rows, profiles):
        ident = row['id']
        relative = 'stages/' + ident + '/life.attempt1.json'
        source_hashes[relative] = sha(source/relative)
        envelope = read(source/relative)
        request = envelope['receipt']['request']
        assert sha_request(request) == envelope['receipt']['request_sha256']
        assert request['temperature'] == .7 and request['max_tokens'] == 8192
        assert request['model'] == manifest['model']
        assert [m['role'] for m in request['messages']] == ['system','user']
        system = request['messages'][0]['content']
        payload = json.loads(request['messages'][1]['content'])
        assert payload['temperament_tolkning'] == profile['temperament_tolkning']['skiss']
        assert payload['established_work'] == profile['established_work']
        scores = next(a['value'] for a in profile['selected_components']
                      if a['id'] == 'personality_bfas_aspects')
        direct_system, direct_payload = replace_sketch(system, payload, scores)
        assert {k:v for k,v in payload.items() if k != 'temperament_tolkning'} == {
            k:v for k,v in direct_payload.items() if k != 'personlighet_aspekter'}
        cases.append({'id': ident, 'row': row, 'source_profile': profile,
                      'arms': {'sketch': {'system':system, 'payload':payload},
                               'defined': {'system':direct_system, 'payload':direct_payload}}})
    hashes = archive_source_hashes(source_code_hashes())
    script = str(Path(__file__).relative_to(ROOT))
    hashes = {**hashes, script:sha(__file__),
              'research/rich_personas/personality/DEFINED_CONTEXT_PLAN_2026-11-29.md':
                sha(Path(__file__).with_name('DEFINED_CONTEXT_PLAN_2026-11-29.md'))}
    config = {'recipe': RECIPE, 'model': manifest['model'], 'baseline_run':str(source.resolve()),
              'source_hashes': source_hashes, 'source_code_hashes':hashes,
              'n':3, 'expected_n':3, 'seed':manifest['seed'],
              'narrative_seed':manifest['narrative_seed'],
              'source_development_selection':manifest['development_selection'],
              'arms': list(ARMS), 'cohort_role':'development', 'population_certified':False,
              'life_max_attempts':2, 'writer_max_attempts':1, 'max_tokens':8192,
              'temperature':.7, 'context_version':VERSION,
              'request_policy':request_policy(manifest['model']),
              'limits':'Three retained development people; no exportable production recipe. Classification, work and source sketches are reused inputs, not new inference.'}
    write_fixed_json(output/'manifest.json', config)
    write_fixed_json(output/'cases.json', cases)
    freeze_hashes(source, output/'source_snapshot', source_hashes)
    freeze_hashes(ROOT, output/'code_snapshot', hashes)
    for arm in ARMS:
        target = output/'arms'/arm
        write_fixed_json(target/'manifest.json', {**config, 'arm':arm,
            'writer_style':'swedish-guide-v1', 'life_material_mode':'concrete-notes',
            'development_selection':manifest['development_selection']})
        write_fixed_json(target/'sampled.json', rows)
        write_fixed_json(target/'registry.json', read(source/'registry.json'))
        freeze_request_inputs(target, config['request_policy'])
    return config, cases


def sha_request(request):
    return hashlib.sha256(json.dumps(request,ensure_ascii=False).encode()).hexdigest()


def infer(output, config, cases, key_file):
    def pair(case_index, case):
        # Independent runs; alternate start order without selecting results.
        order = ARMS if case_index % 2 == 0 else ARMS[::-1]
        results = {}
        for arm in order:
            target = output/'arms'/arm
            client = GroundedClient(config['model'], key_file=key_file, timeout=240)
            row, prior = case['row'], case['source_profile']
            selected = prior['selected_components']
            work = prior['established_work']
            relationship = prior['relationship_context']
            anchors = prior['narrative_selection']['anchors']
            stage_input = case['arms'][arm]
            def check(value):
                return (validate_life(value, row, selected, schema_version=LIFE_SCHEMA_VERSION,
                    context_references=True, established_work=work,
                    require_timeline_shape=True, require_source_origins=True)
                    + validate_material_annotations(value)
                    + validate_interpretation(value, relationship))
            try:
                life = StageRunner(target, client, recipe=ASPECT_RECIPE).run(
                    row['id'], 'life', stage_input['system'], stage_input['payload'], check,
                    temperature=.7, max_tokens=8192, max_attempts=2,
                    validation_policy=ORIGIN_REPAIR_LIFE_VALIDATION_VERSION,
                    normalize=lambda value: repair_origin_labels(value, selected))
                passages = passage_selection(row['id'], life, anchors,
                                             variant_seed=config['narrative_seed'])
                entrypoint = choose_entrypoint(life, row['id'], config['narrative_seed'])
                prose = write_person_prose(row, selected, life, target, client,
                    narrative_seed=config['narrative_seed'], writer_style='swedish-guide-v1',
                    anchors=anchors, passages=passages, established_work=work,
                    entrypoint=entrypoint, precise=True, relationship_context=True,
                    recipe=ASPECT_RECIPE, writer_max_attempts=1)
                profile = {**copy.deepcopy(prior), **prose, 'recipe':RECIPE,
                    'life_record':life, 'life_audit':None,
                    'life_field_diagnostics':life_field_diagnostics(life),
                    'family_diagnostics':family_diagnostics(life,row['base'],selected,require_timeline_shape=True),
                    'entrypoint_plan':entrypoint, 'assessment_status':'unreviewed',
                    'experimental_life_interface':arm,
                    'stage_lineage':{'source_profile_run':config['baseline_run'],
                        'new_life_and_prose':str(target.resolve()),
                        'reused':'base, components, classifier/editor outcome, work, anchor priorities, control sketch'},
                    'diagnostic_not_production_recipe':True}
                if arm == 'defined':
                    profile.pop('temperament_tolkning', None)
                    profile['personlighet_aspekter'] = stage_input['payload']['personlighet_aspekter']
                    profile['generation_contract']['temperament'] = VERSION
                write_fixed_json(target/'profiles'/(row['id']+'.json'), profile)
                results[arm] = {'id':row['id'],'completed':True}
            except Exception as error:
                failure = {'id':row['id'],'completed':False,'error':str(error)}
                write_json(target/'failures'/(row['id']+'.json'), failure)
                results[arm] = failure
            print(json.dumps({'name':row['base']['name'],'arm':arm,**results[arm]},ensure_ascii=False),flush=True)
        return results

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures=[pool.submit(pair,i,c) for i,c in enumerate(cases)]
        for future in as_completed(futures):
            future.result()
    summary={}
    for arm in ARMS:
        target=output/'arms'/arm
        profiles=[read(target/'profiles'/(c['id']+'.json')) for c in cases
                  if (target/'profiles'/(c['id']+'.json')).exists()]
        failures=[read(target/'failures'/(c['id']+'.json')) for c in cases
                  if (target/'failures'/(c['id']+'.json')).exists()]
        (target/'profiles.jsonl').write_text(''.join(json.dumps(p,ensure_ascii=False)+'\n' for p in profiles))
        write_json(target/'failures.json', failures)
        summary[arm]={**cohort_summary(profiles),'recipe':RECIPE,'expected_n':3,
                      'fully_completed_n':len(profiles),'all_people_accounted_for':len(profiles)+len(failures)==3}
        write_json(target/'summary.json', summary[arm])
    write_json(output/'summary.json',summary)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--source',type=Path,required=True)
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--key-file')
    ap.add_argument('--infer',action='store_true')
    args=ap.parse_args()
    config,cases=prepare(args.source,args.output)
    print(json.dumps({'prepared':len(cases),'arms':ARMS,'new_inference':args.infer}),flush=True)
    if args.infer:
        if not args.key_file: ap.error('--infer requires --key-file')
        infer(args.output,config,cases,args.key_file)


if __name__=='__main__':
    main()
