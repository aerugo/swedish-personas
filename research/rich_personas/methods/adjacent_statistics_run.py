"""Frozen frame-only writer experiment through the production writer API.

Preparation is offline. Run Martin once with --infer --preflight-only, inspect
his context receipt, then explicitly invoke --infer for the remaining people.
Terminal successes and failures are never regenerated in this run directory.
"""
import argparse
import copy
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
from inference_client import GroundedClient
from rich_pipeline import (RECIPE as PRODUCTION_RECIPE, cohort_summary, digest,
                           generation_contract, source_code_hashes, write_fixed_json,
                           write_json, write_person_prose, writer_contract)
from rich_styleguide import STYLE, build_payload, system_prompt
from rich_writer_interface import normalize_prose
from writer_brief_run import accepted_stage, copy_fixed, read_json, require, sha
from writer_demonstration_run import source_cases

BRIEF = 'adjacent'
RECIPE = 'rich-swedish-adjacent-statistics-writer-control-1.0'
BASELINE = ROOT / 'artifacts/rich/gemma_notes_work_v1_replay8'
PREFLIGHT_ID = '6ae817a8c3c32d8710723db306e19254'
CONTEXT_LIMIT = 32768
HELPERS = ('writer_demonstration_run.py', 'writer_brief_run.py')
DESIGN = Path(__file__).with_name('ADJACENT_STATISTICS_EXPERIMENT_2026-11-29.md')
SOURCE_QA = Path(__file__).with_name('adjacent_statistics_source_qa.json')


def projection(case):
    from rich_statistical_brief import build_brief, expand_statistics
    full = build_payload(case['base'], case['source_profile']['selected_components'],
        case['life_record'], case['anchors'], case['passages'],
        established_work=case['established_work'], entrypoint=case['entrypoint'], precise=True)
    require(digest(full) == digest(case['source_payload']), 'Full source payload changed: ' + case['id'])
    original = digest(full)
    brief = build_brief(full)
    require(digest(full) == original, 'Projection mutated its input')
    require(set(brief) == set(full), 'Frame-only projection changed payload roles')
    for key in full:
        if key != 'statistiska_ramar':
            require(digest(full[key]) == digest(brief[key]), 'Non-frame role changed: ' + key)
    require(digest(expand_statistics(brief)) == digest(full['statistiska_ramar']),
            'Statistical frame failed exact reconstruction')
    return brief


def prepare(output, baseline=BASELINE):
    output, baseline = Path(output).resolve(), Path(baseline).resolve()
    require(output != baseline, 'Use a separate diagnostic directory')
    source_qa = read_json(SOURCE_QA)
    require(source_qa['status'] == 'passed' and source_qa['source_code_hashes'] == source_code_hashes(),
            'Offline source checks do not bind the current production code')
    previous, registry, cases, _, hashes = source_cases(baseline)
    require(len(cases) == 8 and cases[0]['id'] == PREFLIGHT_ID, 'Use the complete predeclared eight-person cohort')
    cfg = writer_contract(STYLE, integrated=True, brief=BRIEF)
    require(cfg['max_tokens'] == 8192 and cfg['temperature'] == 0.7, 'Fixed writer settings changed')
    require(cfg['prompt_sha256'] == previous['writer_contract']['prompt_sha256'], 'Style guide changed')
    checks = []
    for case in cases:
        case['payload'] = projection(case)
        full, brief = case['source_payload'], case['payload']
        checks.append({'id': case['id'], 'source_profile_sha256': digest(case['source_profile']),
            'source_payload_sha256': digest(full), 'new_payload_sha256': digest(brief),
            'source_user_message_sha256': hashlib.sha256(case['source_user_content'].encode()).hexdigest(),
            'non_frame_roles_unchanged': True, 'frame_exactly_reconstructable': True,
            'source_payload_characters': len(json.dumps(full, ensure_ascii=False)),
            'new_payload_characters': len(json.dumps(brief, ensure_ascii=False)),
            'source_frame_characters': len(json.dumps(full['statistiska_ramar'], ensure_ascii=False)),
            'new_frame_characters': len(json.dumps(brief['statistiska_ramar'], ensure_ascii=False)),
            'source_prompt_tokens': case['source_prompt_tokens']})
    helper_hashes = {name: sha(Path(__file__).with_name(name)) for name in HELPERS}
    manifest = {'recipe': RECIPE, 'production_recipe': PRODUCTION_RECIPE,
        'writer_style': STYLE, 'writer_brief': BRIEF, 'writer_contract': cfg,
        'generation_contract': generation_contract(STYLE, work_before_life=True,
            editorial_material=True, writer_brief=BRIEF),
        'source_generation_contract': previous['generation_contract'],
        'model': previous['model'], 'n': len(cases), 'expected_n': len(cases),
        'seed': previous['seed'], 'narrative_seed': previous['narrative_seed'],
        'max_tokens': 8192, 'temperature': 0.7, 'writer_max_attempts': 1,
        'stage_scope': 'writer_only', 'cohort_role': 'development', 'population_certified': False,
        'export_scope': 'Writer-only diagnostic; not an accepted complete-pipeline run.',
        'baseline_run': str(baseline), 'baseline_label': 'Historisk v1 · fullständigt underlag · 8192 svarstak',
        'baseline_profiles_sha256': hashes['profiles.jsonl'], 'source_input_hashes': hashes,
        'life_source_recipe': previous['recipe'], 'life_material_mode': previous['life_material_mode'],
        'source_prelife_work': previous['prelife_work'],
        'experiment_description': 'Endast statistiska_ramar grupperas i sammanhängande block med fullständiga tillämpliga regler intill observationerna. Alla andra underlagsdelar och stilguide v1 är exakt oförändrade.',
        'fixed_inputs': ['Alla åtta personer, komponenter, liv, familj, arbete, urval och ingångar',
            'Alla andra JSON-delar än statistiska_ramar', 'Exakt stilguide v1, modell, temperatur och svarstak8192'],
        'changed_inputs': ['Statistikramens förlustfria layout med intilliggande regler', 'Ett nytt stokastiskt skrivsvar per person'],
        'revision_policy': 'One response attempt per person; no schema repair, quality judge, ranking or upstream calls. Terminal failures remain terminal.',
        'limits': ['Historical baseline, not a fresh randomized control.', 'Eight reused development cases, not population validation.',
            'Original draft conflicts remain unchanged.', 'Frame reconstruction does not establish model obedience or literary quality.',
            'Historical source receipts are not counted as new inference.'],
        'cases_sha256': digest(cases), 'sample_sha256': digest([c['row'] for c in cases]),
        'registry_sha256': digest(registry), 'prompt_sha256': cfg['prompt_sha256'],
        'source_code_hashes': source_code_hashes(), 'runner_sha256': sha(Path(__file__)),
        'helper_hashes': helper_hashes, 'design_sha256': sha(DESIGN), 'source_qa_sha256': sha(SOURCE_QA),
        'preflight_person_id': PREFLIGHT_ID, 'known_context_limit': CONTEXT_LIMIT,
        'context_policy': 'Martin first and counted once. Remaining cases require his accepted stop response and explicit subsequent invocation; character sizes do not certify their token budgets.'}
    output.mkdir(parents=True, exist_ok=True)
    for name, data in [('manifest.json', manifest), ('cases.json', cases), ('registry.json', registry),
        ('sampled.json', [c['row'] for c in cases]), ('prompts.json', {'writer': system_prompt(STYLE)}),
        ('input_audit.json', {'cases_sha256': digest(cases), 'checks': checks, 'excluded_source_people': [],
            'scope': 'Exact source identity and full-frame reconstruction, not prose acceptance.'})]:
        write_fixed_json(output / name, data)
    for relative, expected in manifest['source_code_hashes'].items():
        copy_fixed(ROOT / relative, output / 'code_snapshot' / relative, expected)
    for path in (Path(__file__), DESIGN, SOURCE_QA, *(Path(__file__).with_name(n) for n in HELPERS)):
        copy_fixed(path, output / 'code_snapshot' / path.relative_to(ROOT), sha(path))
    for relative, expected in hashes.items():
        copy_fixed(baseline / relative, output / 'source_snapshot' / relative, expected)
    write_json(output / 'context_budget.json', context_budget(output))
    print(json.dumps({'prepared': len(cases), 'inference_calls': 0, 'preflight_person_id': PREFLIGHT_ID,
                      'max_tokens': 8192, 'writer_max_attempts': 1}))


def context_budget(output):
    output = Path(output)
    cases, manifest = read_json(output / 'cases.json'), read_json(output / 'manifest.json')
    rows = []
    for case in cases:
        path = output / 'stages' / case['id'] / 'prose.attempt1.json'
        row = {'id': case['id'], 'name': case['base']['name'], 'source_prompt_tokens': case['source_prompt_tokens'],
               'source_user_characters': len(case['source_user_content']),
               'projected_user_characters': len(json.dumps(case['payload'], ensure_ascii=False)),
               'actual_prompt_tokens': None, 'fits_observed_limit': None}
        if path.exists():
            receipt = read_json(path)['receipt']
            require(receipt['request']['messages'] == [{'role': 'system', 'content': system_prompt(STYLE)},
                    {'role': 'user', 'content': json.dumps(case['payload'], ensure_ascii=False)}], 'Unexpected diagnostic request')
            require(receipt['request']['max_tokens'] == 8192, 'Output allowance changed')
            tokens = receipt.get('usage', {}).get('prompt_tokens')
            require(type(tokens) is int and tokens > 0, 'Missing actual input usage')
            row.update(actual_prompt_tokens=tokens, requested_total=tokens + 8192,
                       headroom=CONTEXT_LIMIT - tokens - 8192, fits_observed_limit=tokens + 8192 <= CONTEXT_LIMIT,
                       finish_reason=receipt['response']['choices'][0]['finish_reason'], receipt_sha256=sha(path))
        rows.append(row)
    first = next(r for r in rows if r['id'] == manifest['preflight_person_id'])
    passed = bool(first['fits_observed_limit'] and first.get('finish_reason') == 'stop' and
                  (output / 'stages' / first['id'] / 'prose.json').exists())
    return {'known_context_limit': CONTEXT_LIMIT, 'output_allowance': 8192, 'cases': rows,
        'preflight_person_id': manifest['preflight_person_id'], 'preflight_passed': passed,
        'scope': 'Provider counts are exact only for received responses. Characters and historical counts are not certification of other projected token counts.'}


def frozen_inputs(output):
    manifest, cases = read_json(output / 'manifest.json'), read_json(output / 'cases.json')
    require(source_code_hashes() == manifest['source_code_hashes'], 'Frozen production source changed')
    require(sha(Path(__file__)) == manifest['runner_sha256'], 'Frozen runner changed')
    require(sha(DESIGN) == manifest['design_sha256'], 'Frozen experiment design changed')
    require(sha(SOURCE_QA) == manifest['source_qa_sha256'], 'Frozen source QA changed')
    for name, expected in manifest['helper_hashes'].items():
        require(sha(Path(__file__).with_name(name)) == expected, 'Frozen helper changed: ' + name)
    require(digest(cases) == manifest['cases_sha256'], 'Frozen cases changed')
    require(digest(read_json(output / 'registry.json')) == manifest['registry_sha256'], 'Frozen registry changed')
    require(digest(read_json(output / 'sampled.json')) == manifest['sample_sha256'], 'Frozen sample changed')
    require(read_json(output / 'prompts.json') == {'writer': system_prompt(STYLE)}, 'Frozen guide changed')
    require(writer_contract(STYLE, integrated=True, brief=BRIEF) == manifest['writer_contract'], 'Writer contract changed')
    for relative, expected in manifest['source_input_hashes'].items():
        require(sha(output / 'source_snapshot' / relative) == expected, 'Source snapshot changed: ' + relative)
    code_hashes = {**manifest['source_code_hashes'],
        str(Path(__file__).relative_to(ROOT)): manifest['runner_sha256'],
        str(DESIGN.relative_to(ROOT)): manifest['design_sha256'],
        str(SOURCE_QA.relative_to(ROOT)): manifest['source_qa_sha256'],
        **{str(Path(__file__).with_name(name).relative_to(ROOT)): expected
           for name, expected in manifest['helper_hashes'].items()}}
    for relative, expected in code_hashes.items():
        require(sha(output / 'code_snapshot' / relative) == expected, 'Code snapshot changed: ' + relative)
    for case in cases:
        require(digest(projection(case)) == digest(case['payload']), 'Projected case changed: ' + case['id'])
    return manifest, cases


def infer(output, key_file, workers=2, preflight_only=False):
    output = Path(output).resolve()
    manifest, cases = frozen_inputs(output)
    budget = context_budget(output)
    write_json(output / 'context_budget.json', budget)
    if not preflight_only:
        require(budget['preflight_passed'], 'Complete and inspect --preflight-only before the remaining batch')
    chosen = [c for c in cases if c['id'] == PREFLIGHT_ID] if preflight_only else cases
    completed = {c['id']: read_json(output / 'profiles' / (c['id'] + '.json')) for c in cases
                 if (output / 'profiles' / (c['id'] + '.json')).exists()}
    failures = {p['id']: p for p in read_json(output / 'failures.json')} if (output / 'failures.json').exists() else {}
    require(not (set(failures) & set(completed)), 'Person has both a completed profile and terminal failure')
    require(set(failures) <= {c['id'] for c in cases}, 'Failure is outside the declared cohort')
    for case in cases:
        ident = case['id']
        if ident in completed:
            saved, receipt = accepted_stage(output, ident, 'prose')
            require(normalize_prose(saved['result']) == {k: completed[ident][k] for k in
                ('texts', 'skills_and_expertise_list', 'hobbies_and_interests_list')}, 'Completed profile differs from its receipt: ' + ident)
            require(receipt['request']['messages'][1]['content'] == json.dumps(case['payload'], ensure_ascii=False),
                    'Completed receipt differs from frozen input: ' + ident)
            for key in ('id', 'base', 'initial_components', 'selected_components', 'life_record',
                        'work_record', 'established_work', 'entrypoint_plan', 'narrative_selection'):
                require(completed[ident].get(key) == case['source_profile'].get(key), 'Completed fixed input changed: ' + key)
            require(completed[ident]['generation_contract'] == manifest['generation_contract'], 'Completed generation contract changed')
            require(completed[ident]['writer_contract'] == manifest['writer_contract'], 'Completed writer contract changed')
        elif ident not in failures and not (output / 'stages' / ident / 'prose.json').exists():
            received = sorted((output / 'stages' / ident).glob('prose.attempt*.json'))
            if received:
                failures[ident] = {'id': ident, 'name': case['base']['name'],
                    'error': 'Received response has no accepted stage; preserved as terminal after interrupted or failed processing.',
                    'received_attempts': [str(p.relative_to(output)) for p in received]}

    def save():
        profiles = [completed[c['id']] for c in cases if c['id'] in completed]
        failure_rows = [failures[c['id']] for c in cases if c['id'] in failures]
        (output / 'profiles.jsonl').write_text(''.join(json.dumps(p, ensure_ascii=False) + '\n' for p in profiles))
        write_json(output / 'failures.json', failure_rows)
        write_json(output / 'summary.json', {**cohort_summary(profiles), 'expected_n': len(cases),
            'fully_completed_n': len(profiles), 'failures': failure_rows, 'stage_scope': 'writer_only'})
        write_json(output / 'context_budget.json', context_budget(output))

    def one(case):
        prior = case['source_profile']
        result = write_person_prose(case['row'], prior['selected_components'], case['life_record'], output,
            client, narrative_seed=manifest['narrative_seed'], writer_style=STYLE, writer_brief=BRIEF,
            writer_max_attempts=1, reuse_run=None, anchors=case['anchors'], passages=case['passages'],
            established_work=case['established_work'], entrypoint=case['entrypoint'], precise=True)
        profile = {**copy.deepcopy(prior), **result, 'recipe': RECIPE, 'writer_brief': BRIEF,
            'stage_scope': 'writer_only', 'assessment_status': 'unreviewed', 'population_certified': False,
            'export_scope': manifest['export_scope'],
            'stage_lineage': {'upstream': manifest['baseline_run'], 'source_profile_sha256': digest(prior), 'writer': str(output)}}
        require(profile['generation_contract'] == manifest['generation_contract'], 'Generated contract differs')
        _, receipt = accepted_stage(output, case['id'], 'prose')
        require(receipt['request']['messages'][1]['content'] == json.dumps(case['payload'], ensure_ascii=False),
                'Actual writer input differs from frozen projection')
        write_fixed_json(output / 'profiles' / (case['id'] + '.json'), profile)
        return profile

    # An interrupted valid stage may resume from its saved receipt. A logged
    # failure is terminal; no new response is issued for that person on restart.
    pending_cases = [c for c in chosen if c['id'] not in completed and c['id'] not in failures]
    client = GroundedClient(manifest['model'], key_file=key_file, timeout=240) if pending_cases else None
    with ThreadPoolExecutor(max_workers=workers) as pool:
        pending = {pool.submit(one, case): case for case in pending_cases}
        for future in as_completed(pending):
            case = pending[future]
            try:
                completed[case['id']] = future.result()
                print(json.dumps({'completed': len(completed), 'name': case['base']['name']}), flush=True)
            except Exception as error:
                failure = {'id': case['id'], 'name': case['base']['name'], 'error': str(error)}
                failures[case['id']] = failure
                with (output / 'failure_events.jsonl').open('a') as f:
                    f.write(json.dumps(failure, ensure_ascii=False) + '\n')
                print(json.dumps(failure), flush=True)
            save()
    save()
    if failures:
        raise SystemExit(1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--baseline', type=Path, default=BASELINE)
    parser.add_argument('--infer', action='store_true')
    parser.add_argument('--preflight-only', action='store_true')
    parser.add_argument('--key-file')
    parser.add_argument('--workers', type=int, default=2)
    args = parser.parse_args()
    if args.workers < 1:
        parser.error('workers must be positive')
    if args.preflight_only and not args.infer:
        parser.error('--preflight-only requires --infer')
    if args.infer:
        infer(args.output, args.key_file, args.workers, args.preflight_only)
    else:
        prepare(args.output, args.baseline)
