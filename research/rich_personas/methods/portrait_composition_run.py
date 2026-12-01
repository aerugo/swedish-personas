"""Three-person, four-arm portrait composition experiment; preparation is offline.

One response attempt per arm/person. Run --infer --preflight-only first, then
inspect the receipt before --infer. Existing successes and failures are terminal.
"""
import argparse
import copy
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
from inference_client import GroundedClient
from rich_pipeline import RECIPE as PRODUCTION_RECIPE, StageRunner, digest, source_code_hashes, write_fixed_json, write_json
from rich_styleguide import STYLE, system_prompt
from rich_writer_interface import FIELD_MAP, normalize_prose, validate_writer_output
from writer_brief_run import accepted_stage, copy_fixed, payload_for, read_json, require, sha
from writer_demonstration_run import source_cases

RECIPE = 'rich-swedish-portrait-composition-2x2-1.0'
MODEL = 'nvidia/google/gemma-4-31b-it'
MAX_TOKENS, TEMPERATURE, CONTEXT_LIMIT = 8192, 0.7, 32768
ARMS = ('control', 'reuse_permission', 'overview_last', 'combined')
IDS = ('6ae817a8c3c32d8710723db306e19254', 'a5e15371091a6fa53da2b57ed7183d46', '19a83db5769a9e637dd6ada04fcb4f97')
BASELINE = ROOT / 'artifacts/rich/gemma_notes_work_v1_replay8'
PLAN = Path(__file__).with_name('PORTRAIT_COMPOSITION_EXPERIMENT_2026-11-29.md')
HELPERS = ('writer_brief_run.py', 'writer_demonstration_run.py')
OLD = 'Porträtt ska inte referera\nde tio andra fälten. Fylligheten ska komma från nytt innehåll, inte upprepning.'
NEW = 'Porträtt får använda samma stoff som de andra fälten och utveckla sambanden\nmellan det. Undvik att upprepa meningar ordagrant.'
ORDER_INSTRUCTION = 'Skriv textfälten i JSON-exemplets ordning, med Porträtt sist.'


def prompts():
    original = system_prompt(STYLE)
    require(original.count(OLD) == 1, 'Expected exact original portrait instruction')
    prefix, template = original.rsplit('\n', 1)
    parsed = json.loads(template)
    require(list(parsed['texter']) == list(FIELD_MAP), 'Original template order changed')
    # Replace only the original first member; keep every other template byte.
    moved = template.replace('"Porträtt":"text",', '', 1).replace(
        '"Hälsa och omsorg":"text"}', '"Hälsa och omsorg":"text","Porträtt":"text"}', 1)
    require(json.loads(moved) == parsed and list(json.loads(moved)['texter']) == list(FIELD_MAP)[1:] + ['Porträtt'],
            'Overview-last must change only template key order')
    last = prefix + '\n' + ORDER_INSTRUCTION + '\n' + moved
    return {'control': original, 'reuse_permission': original.replace(OLD, NEW),
            'overview_last': last, 'combined': last.replace(OLD, NEW)}


def arm_manifest(previous, parent, arm):
    prompt = prompts()[arm]
    contract = copy.deepcopy(previous['writer_contract'])
    contract.update(style='research-portrait-composition-' + arm, version=RECIPE + '/' + arm,
                    prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest())
    generation = copy.deepcopy(previous['generation_contract'])
    generation.update(writer_style=contract['style'], writer_contract=contract, experimental_writer_only=True)
    return {'recipe': RECIPE, 'production_recipe': parent['production_recipe'], 'arm': arm,
            'model': MODEL, 'n': len(IDS), 'expected_n': len(IDS), 'stage_scope': 'writer_only',
            'writer_style': contract['style'], 'writer_brief': 'full', 'writer_contract': contract,
            'generation_contract': generation, 'source_generation_contract': previous['generation_contract'],
            'max_tokens': MAX_TOKENS, 'temperature': TEMPERATURE, 'writer_max_attempts': 1,
            'prompt_sha256': contract['prompt_sha256'], 'source_code_hashes': parent['source_code_hashes'],
            'baseline_run': parent['baseline_run'], 'baseline_profiles_sha256': parent['source_input_hashes']['profiles.jsonl'],
            'source_input_hashes': parent['source_input_hashes'], 'life_source_recipe': previous['recipe'],
            'cases_sha256': parent['cases_sha256'], 'sample_sha256': parent['sample_sha256'],
            'registry_sha256': parent['registry_sha256'], 'seed': previous['seed'], 'narrative_seed': previous['narrative_seed'],
            'population_certified': False, 'cohort_role': 'development',
            'export_scope': 'Research-only writer diagnostic; not a production mode or complete-pipeline export.',
            'expected_raw_field_order': list(FIELD_MAP)[1:] + ['Porträtt'] if arm in ('overview_last', 'combined') else list(FIELD_MAP),
            'order_adherence_policy': 'Record the received order; nonadherence does not trigger a retry.'}


def prepare(output, baseline=BASELINE):
    output, baseline = Path(output).resolve(), Path(baseline).resolve()
    require(output != baseline and baseline not in output.parents, 'Use a separate research run directory')
    require(PLAN.exists(), 'Predeclared experiment plan must exist before preparation')
    source_code_hashes.cache_clear()
    previous, registry, all_cases, all_checks, source_hashes = source_cases(baseline)
    require(previous['model'] == MODEL and previous['writer_contract']['max_tokens'] == MAX_TOKENS,
            'Historical model/output budget differs')
    by_id = {c['id']: c for c in all_cases}
    cases = [by_id[ident] for ident in IDS]
    require(all(c['source_prompt_tokens'] + MAX_TOKENS <= CONTEXT_LIMIT for c in cases), 'Historical request exceeds known context window')
    helper_hashes = {name: sha(Path(__file__).with_name(name)) for name in HELPERS}
    parent = {'recipe': RECIPE, 'production_recipe': PRODUCTION_RECIPE, 'model': MODEL,
        'n': len(IDS), 'source_n': len(all_cases), 'planned_response_n': len(IDS) * len(ARMS),
        'arms': list(ARMS), 'cohort_ids': list(IDS), 'stage_scope': 'writer_only',
        'baseline_run': str(baseline), 'max_tokens': MAX_TOKENS, 'temperature': TEMPERATURE,
        'writer_max_attempts': 1, 'known_context_limit': CONTEXT_LIMIT,
        'preflight_arm': 'control', 'preflight_person_id': IDS[0],
        'submission_order': [{'arm': arm, 'id': ident} for ident in IDS for arm in ARMS],
        'cases_sha256': digest(cases), 'sample_sha256': digest([c['row'] for c in cases]),
        'registry_sha256': digest(registry), 'source_input_hashes': source_hashes,
        'source_code_hashes': source_code_hashes(), 'runner_sha256': sha(Path(__file__)),
        'helper_hashes': helper_hashes, 'plan_sha256': sha(PLAN),
        'prompt_sha256': {arm: hashlib.sha256(prompt.encode()).hexdigest() for arm, prompt in prompts().items()},
        'policy': 'Twelve response attempts maximum: one per arm/person, fresh control included. No upstream/judge/quality-repair calls. Failures, received orphan attempts and uncertain interrupted dispatches are terminal. Existing transport retries may occur on network/HTTP errors.',
        'comparison_scope': 'Three predeclared development cases and one stochastic response per cell; no population or effect-size claim.'}
    output.mkdir(parents=True, exist_ok=True)
    for name, value in (('manifest.json', parent), ('cases.json', cases), ('registry.json', registry),
                        ('sampled.json', [c['row'] for c in cases]), ('prompts.json', prompts())):
        write_fixed_json(output / name, value)
    audit = {'cases_sha256': digest(cases), 'checks': [c for c in all_checks if c['id'] in IDS],
             'included_ids': list(IDS), 'excluded_source_people': [c['id'] for c in all_cases if c['id'] not in IDS],
             'exclusion_reason': 'Predeclared three-case composition diagnostic, not output-quality selection.',
             'scope': 'Original complete user messages and fixed inputs preserved in all four arms.'}
    write_fixed_json(output / 'input_audit.json', audit)
    for arm, prompt in prompts().items():
        run = output / 'arms' / arm
        for name, value in (('manifest.json', arm_manifest(previous, parent, arm)), ('cases.json', cases),
            ('prompts.json', {'writer': prompt}), ('registry.json', registry), ('sampled.json', [c['row'] for c in cases]),
            ('input_audit.json', audit)):
            write_fixed_json(run / name, value)
    for relative, expected in parent['source_code_hashes'].items():
        copy_fixed(ROOT / relative, output / 'code_snapshot' / relative, expected)
    for path in (Path(__file__), PLAN, *(Path(__file__).with_name(n) for n in HELPERS)):
        copy_fixed(path, output / 'code_snapshot' / path.relative_to(ROOT), sha(path))
    for relative, expected in source_hashes.items():
        copy_fixed(baseline / relative, output / 'source_snapshot' / relative, expected)
    write_json(output / 'context_budget.json', context_budget(output))
    print(json.dumps({'prepared': len(cases), 'arms': list(ARMS), 'planned_responses': 12, 'inference_calls': 0}))


def frozen_inputs(output):
    parent, cases = read_json(output / 'manifest.json'), read_json(output / 'cases.json')
    source_code_hashes.cache_clear()
    require(parent['recipe'] == RECIPE and parent['model'] == MODEL and parent['production_recipe'] == PRODUCTION_RECIPE,
            'Declared research recipe changed')
    require(parent['arms'] == list(ARMS) and parent['cohort_ids'] == list(IDS) and [c['id'] for c in cases] == list(IDS),
            'Frozen experimental design changed')
    require(parent['submission_order'] == [{'arm': arm, 'id': ident} for ident in IDS for arm in ARMS] and
            parent['planned_response_n'] == 12 and parent['preflight_arm'] == 'control' and parent['preflight_person_id'] == IDS[0],
            'Frozen submission/preflight policy changed')
    require(parent['max_tokens'] == MAX_TOKENS and parent['temperature'] == TEMPERATURE and parent['writer_max_attempts'] == 1,
            'Frozen inference settings changed')
    require(source_code_hashes() == parent['source_code_hashes'], 'Frozen production code changed')
    require(sha(Path(__file__)) == parent['runner_sha256'] and sha(PLAN) == parent['plan_sha256'], 'Frozen runner or plan changed')
    require(digest(cases) == parent['cases_sha256'], 'Frozen cases changed')
    require(digest(read_json(output / 'sampled.json')) == parent['sample_sha256'], 'Frozen sample changed')
    require(digest(read_json(output / 'registry.json')) == parent['registry_sha256'], 'Frozen registry changed')
    require(read_json(output / 'prompts.json') == prompts(), 'Frozen prompts changed')
    code = {**parent['source_code_hashes'], str(Path(__file__).relative_to(ROOT)): parent['runner_sha256'],
            str(PLAN.relative_to(ROOT)): parent['plan_sha256']}
    for name, expected in parent['helper_hashes'].items():
        helper = Path(__file__).with_name(name)
        require(sha(helper) == expected, 'Frozen helper changed: ' + name)
        code[str(helper.relative_to(ROOT))] = expected
    for relative, expected in code.items():
        require(sha(output / 'code_snapshot' / relative) == expected, 'Frozen code snapshot changed: ' + relative)
    for relative, expected in parent['source_input_hashes'].items():
        require(sha(output / 'source_snapshot' / relative) == expected, 'Frozen historical source changed: ' + relative)
    previous = read_json(output / 'source_snapshot/manifest.json')
    for case in cases:
        require(payload_for(case, canonical=False) == case['source_payload'] == case['payload'], 'Source payload changed: ' + case['id'])
        require(json.dumps(case['payload'], ensure_ascii=False) == case['source_user_content'], 'Source user bytes changed: ' + case['id'])
        require(case['source_profile'] == read_json(output / 'source_snapshot/profiles' / (case['id'] + '.json')),
                'Source profile changed: ' + case['id'])
    manifests = {}
    for arm in ARMS:
        run = output / 'arms' / arm
        manifests[arm] = read_json(run / 'manifest.json')
        require(manifests[arm] == arm_manifest(previous, parent, arm), 'Frozen arm manifest changed: ' + arm)
        for name in ('cases.json', 'registry.json', 'sampled.json'):
            require(read_json(run / name) == read_json(output / name), 'Arm differs from frozen parent: ' + name)
        require(read_json(run / 'prompts.json') == {'writer': prompts()[arm]}, 'Wrong arm prompt: ' + arm)
    return parent, cases, manifests


def verify_receipt(case, run, manifest):
    saved, receipt = accepted_stage(run, case['id'], 'prose')
    request = {'model': MODEL, 'messages': [{'role': 'system', 'content': prompts()[manifest['arm']]},
        {'role': 'user', 'content': case['source_user_content']}], 'temperature': TEMPERATURE,
        'max_tokens': MAX_TOKENS, 'stream': False}
    require(receipt['request'] == request and receipt['model'] == MODEL, 'Actual request differs from frozen arm')
    require(saved['validation_attempts'] == [{'attempt': 1, 'errors': []}], 'Expected one successful response attempt')
    require(receipt['response']['choices'][0]['finish_reason'] == 'stop', 'Expected a complete stop response')
    envelope = read_json(run / 'stages' / case['id'] / 'prose.attempt1.json')
    signature = {'recipe': manifest['production_recipe'], 'model': MODEL, 'system': request['messages'][0]['content'],
        'payload': case['payload'], 'temperature': TEMPERATURE, 'max_tokens': MAX_TOKENS, 'max_attempts': 1,
        'code_sha256': digest(manifest['source_code_hashes'])}
    require(saved['input_sha256'] == envelope['input_sha256'] == digest(signature), 'Stage signature differs')
    require(envelope['messages_sha256'] == digest(request['messages']) and 'reused_from' not in envelope, 'Writer receipt is not this fresh request')
    for name, expected in (('writer_contract', manifest['writer_contract']), ('narrative_anchors', case['anchors']),
                           ('narrative_passages', case['passages']), ('narrative_entrypoint', case['entrypoint'])):
        require(read_json(run / 'stages' / case['id'] / (name + '.json')) == expected, 'Saved writer sidecar changed: ' + name)
    return saved['result'], receipt


def profile_for(case, raw, run, manifest):
    actual = list(raw['texter'])
    return {**copy.deepcopy(case['source_profile']), **normalize_prose(raw), 'recipe': RECIPE,
        'writer_style': manifest['writer_style'], 'writer_brief': 'full', 'writer_contract': manifest['writer_contract'],
        'generation_contract': manifest['generation_contract'], 'stage_scope': 'writer_only', 'experiment_arm': manifest['arm'],
        'assessment_status': 'unreviewed', 'population_certified': False, 'export_scope': manifest['export_scope'],
        'composition_diagnostic': {'raw_field_order': actual, 'expected_field_order': manifest['expected_raw_field_order'],
            'order_adhered': actual == manifest['expected_raw_field_order'], 'nonadherence_triggers_retry': False},
        'stage_lineage': {'upstream': manifest['baseline_run'], 'source_profile_sha256': digest(case['source_profile']), 'writer': str(run)}}


def context_budget(output):
    cases = read_json(output / 'cases.json')
    rows = []
    for arm in ARMS:
        run = output / 'arms' / arm
        for case in cases:
            path = run / 'stages' / case['id'] / 'prose.attempt1.json'
            row = {'arm': arm, 'id': case['id'], 'historical_prompt_tokens': case['source_prompt_tokens'],
                   'actual_prompt_tokens': None, 'headroom': None, 'accepted': False}
            if path.exists():
                receipt = read_json(path)['receipt']
                count = (receipt.get('usage') or {}).get('prompt_tokens')
                row.update(receipt_sha256=sha(path), finish_reason=receipt.get('response', {}).get('choices', [{}])[0].get('finish_reason'))
                if type(count) is int:
                    row.update(actual_prompt_tokens=count, headroom=CONTEXT_LIMIT - MAX_TOKENS - count)
                row['accepted'] = (path.parent / 'prose.json').exists()
            rows.append(row)
    first = next(r for r in rows if r['arm'] == 'control' and r['id'] == IDS[0])
    passed = bool(first['accepted'] and first.get('finish_reason') == 'stop' and type(first['actual_prompt_tokens']) is int
                  and first['actual_prompt_tokens'] > 0 and type(first['headroom']) is int and first['headroom'] >= 0)
    return {'preflight_arm': 'control', 'preflight_person_id': IDS[0], 'preflight_passed': passed,
            'known_context_limit': CONTEXT_LIMIT, 'output_allowance': MAX_TOKENS, 'cases': rows,
            'limit': 'The control preflight is one of twelve responses. Only received server counts are exact; its success does not certify other request token counts.'}


def write_outputs(output, cases, completed, failures):
    totals = {'responses': 0, 'prompt_tokens': 0, 'completion_tokens': 0, 'total_tokens': 0,
              'responses_without_complete_usage': 0, 'recorded_transport_errors': 0}
    for arm in ARMS:
        run = output / 'arms' / arm
        profiles = [completed[(arm, c['id'])] for c in cases if (arm, c['id']) in completed]
        failed = [failures[(arm, c['id'])] for c in cases if (arm, c['id']) in failures]
        (run / 'profiles.jsonl').write_text(''.join(json.dumps(p, ensure_ascii=False) + '\n' for p in profiles))
        write_json(run / 'failures.json', failed)
        usage = dict.fromkeys(totals, 0)
        for path in sorted((run / 'stages').glob('*/prose.attempt*.json')):
            receipt = read_json(path)['receipt']
            usage['responses'] += 1
            values = receipt.get('usage') or {}
            usage['responses_without_complete_usage'] += not all(type(values.get(k)) is int for k in ('prompt_tokens', 'completion_tokens', 'total_tokens'))
            usage['recorded_transport_errors'] += len(receipt.get('transport_errors', []))
            for key in ('prompt_tokens', 'completion_tokens', 'total_tokens'):
                if type(values.get(key)) is int:
                    usage[key] += values[key]
        for key in totals:
            totals[key] += usage[key]
        write_json(run / 'summary.json', {'arm': arm, 'expected_n': len(cases), 'fully_completed_n': len(profiles),
            'failures': failed, 'pending_ids': [c['id'] for c in cases if (arm, c['id']) not in completed and (arm, c['id']) not in failures],
            'order_adhered_n': sum(p['composition_diagnostic']['order_adhered'] for p in profiles), 'new_writer_usage': usage})
    write_json(output / 'context_budget.json', context_budget(output))
    write_json(output / 'summary.json', {'planned_response_n': 12, 'completed_cells': len(completed),
        'failed_cells': len(failures), 'pending_cells': 12 - len(completed) - len(failures), 'new_writer_usage': totals,
        'scope': 'New writer responses only; source snapshots and unreceived transport work excluded.'})


def infer(output, key_file=None, workers=3, preflight_only=False):
    require(type(workers) is int and 1 <= workers <= 3, 'Use one to three workers')
    output = Path(output).resolve()
    parent, cases, manifests = frozen_inputs(output)
    completed, failures = {}, {}
    for arm in ARMS:
        run = output / 'arms' / arm
        path = run / 'failures.json'
        old_failures = read_json(path) if path.exists() else []
        require(len({f['id'] for f in old_failures}) == len(old_failures) and {f['id'] for f in old_failures} <= set(IDS), 'Invalid saved failure set')
        failures.update({(arm, f['id']): f for f in old_failures})
        for case in cases:
            key, folder = (arm, case['id']), run / 'stages' / case['id']
            profile_path = run / 'profiles' / (case['id'] + '.json')
            require(len(list(folder.glob('prose.attempt*.json'))) <= 1, 'Unexpected extra response attempt')
            if (folder / 'prose.json').exists():
                require(key not in failures, 'Accepted stage conflicts with terminal failure')
                raw, _ = verify_receipt(case, run, manifests[arm])
                profile = profile_for(case, raw, run, manifests[arm])
                write_fixed_json(profile_path, profile)
                completed[key] = profile
            else:
                require(not profile_path.exists(), 'Profile lacks accepted raw stage')
                if key not in failures and (list(folder.glob('prose.attempt*.json')) or (folder / 'dispatch.json').exists()):
                    failures[key] = {'id': case['id'], 'arm': arm, 'name': case['base']['name'],
                        'error': 'Interrupted received response or uncertain dispatch lacks an accepted stage; terminal, never requeried.',
                        'received_response': bool(list(folder.glob('prose.attempt*.json')))}
    write_outputs(output, cases, completed, failures)
    if not preflight_only:
        require(context_budget(output)['preflight_passed'], 'Inspect the successful Martin control --preflight-only before the remaining batch')
    selected = [('control', cases[0])] if preflight_only else [(arm, case) for case in cases for arm in ARMS]
    pending = [(arm, case) for arm, case in selected if (arm, case['id']) not in completed and (arm, case['id']) not in failures]
    client = GroundedClient(MODEL, key_file=key_file, timeout=240) if pending else None

    def one(arm, case):
        run, manifest = output / 'arms' / arm, manifests[arm]
        folder = run / 'stages' / case['id']
        for name, value in (('writer_contract', manifest['writer_contract']), ('narrative_anchors', case['anchors']),
                            ('narrative_passages', case['passages']), ('narrative_entrypoint', case['entrypoint'])):
            write_fixed_json(folder / (name + '.json'), value)
        write_fixed_json(folder / 'dispatch.json', {'id': case['id'], 'arm': arm,
            'prompt_sha256': manifest['prompt_sha256'], 'payload_sha256': digest(case['payload']),
            'dispatched_utc': datetime.now(timezone.utc).isoformat(),
            'policy': 'Created before inference. An interrupted dispatch without accepted stage is terminal and has unknown completion status.'})
        raw = StageRunner(run, client).run(case['id'], 'prose', prompts()[arm], case['payload'], validate_writer_output,
            temperature=TEMPERATURE, max_tokens=MAX_TOKENS, max_attempts=1)
        archived, _ = verify_receipt(case, run, manifest)
        require(archived == raw, 'Returned response differs from archived stage')
        profile = profile_for(case, raw, run, manifest)
        write_fixed_json(run / 'profiles' / (case['id'] + '.json'), profile)
        return profile

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(one, arm, case): (arm, case) for arm, case in pending}
        for future in as_completed(futures):
            arm, case = futures[future]
            try:
                completed[(arm, case['id'])] = future.result()
                print(json.dumps({'arm': arm, 'name': case['base']['name'], 'completed_cells': len(completed)}), flush=True)
            except Exception as error:
                failure = {'id': case['id'], 'arm': arm, 'name': case['base']['name'], 'error': str(error)}
                failures[(arm, case['id'])] = failure
                with (output / 'failure_events.jsonl').open('a') as log:
                    log.write(json.dumps(failure, ensure_ascii=False) + '\n')
                print(json.dumps(failure), flush=True)
            write_outputs(output, cases, completed, failures)
    write_outputs(output, cases, completed, failures)
    if failures:
        raise SystemExit(1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--baseline', type=Path, default=BASELINE)
    parser.add_argument('--infer', action='store_true')
    parser.add_argument('--preflight-only', action='store_true')
    parser.add_argument('--key-file')
    parser.add_argument('--workers', type=int, default=3)
    args = parser.parse_args()
    if args.preflight_only and not args.infer:
        parser.error('--preflight-only requires --infer')
    if args.infer:
        infer(args.output, args.key_file, args.workers, args.preflight_only)
    else:
        prepare(args.output, args.baseline)
