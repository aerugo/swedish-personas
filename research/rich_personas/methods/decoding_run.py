"""Offline-first four-person temperature/thinking factorial writer diagnostic."""

import sys
from pathlib import Path

# Explicit research entry point; archived modules are outside the current src tree.
sys.path[:0] = [str(Path(__file__).resolve().parents[3]),
                str(Path(__file__).resolve().parents[3] / "src")]
from experiments.archive import implementation_path
import argparse
import copy
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone

from material_position_run import (
    ROOT, MODEL, MAX_TOKENS, GroundedClient, accepted_result, completion_failure,
    digest, load_source, normalize_prose, parse_result, read_json, require, sha,
    verify_transport, write_json,
)
from gemma_token_budget import asset_hashes, tokenizer_and_template

VERSION = 'writer-decoding-factorial-0.1'
ARMS = ('control', 'temperature_1', 'thinking', 'thinking_temperature_1')
TEMPERATURES = {'control': 0.7, 'temperature_1': 1.0, 'thinking': 0.7, 'thinking_temperature_1': 1.0}
THINKING = {'control': False, 'temperature_1': False, 'thinking': True, 'thinking_temperature_1': True}
PLAN = Path(__file__).with_name('DECODING_EXPERIMENT_2026-11-29.md')
PREFERRED = ROOT / 'artifacts/rich/gemma_styleguide_v1_8k'
CURRENT = ROOT / 'artifacts/rich/gemma_material_position_v1_six/arms/control'
CASE_SPECS = (
    (PREFERRED, '095f7fa94d2cfc625caef9e793c87902'),
    (CURRENT, 'efb5ebbcacb7983850909e61fd81a7e4'),
    (CURRENT, '87c54dce08bbb73fb8947b898931eeca'),
    (CURRENT, 'ab6f0a5a34f59e1e407f6557309d0e2b'),
)
SCOPE = 'Research-only paired writer diagnostic; not production acceptance or canonical export.'


def request_variant(request, arm):
    require(arm in ARMS, 'Unknown decoding arm')
    require(request.get('temperature') == 0.7, 'Source writer must use temperature 0.7')
    require('chat_template_kwargs' not in request and 'reasoning_effort' not in request,
            'Source mode must be the archived unspecified default')
    result = copy.deepcopy(request)
    result['temperature'] = TEMPERATURES[arm]
    result['chat_template_kwargs'] = {'enable_thinking': THINKING[arm]}
    return result


def submission_order(cases):
    return [{'id': c['id'], 'arm': a} for index, c in enumerate(cases)
            for a in ARMS[index:] + ARMS[:index]]


def estimate_request_budget(request):
    tokenizer, template, config = tokenizer_and_template()
    thinking = request['chat_template_kwargs']['enable_thinking']
    rendered = template.render(**{**config, 'messages': request['messages'], 'tools': None,
                                 'add_generation_prompt': True, 'enable_thinking': thinking})
    local = len(tokenizer.encode(rendered, add_special_tokens=False).ids)
    estimate = local + 1
    headroom = 32768 - MAX_TOKENS - estimate
    return {'method': 'pinned-gemma4-template-explicit-mode-plus-offset-1', 'enable_thinking': thinking,
            'local_template_tokens': local, 'calibrated_provider_offset': 1,
            'estimated_prompt_tokens': estimate, 'max_tokens': MAX_TOKENS, 'context_limit': 32768,
            'estimated_headroom': headroom, 'safety_reserve': 64, 'dispatch_allowed': headroom >= 64,
            'provider_exact': False,
            'limitation': 'Historical direct-mode calibration and one short explicit-mode pair match offset1. This is not broad thinking-mode calibration or a server guarantee. Provider usage is authoritative.'}


def helper_hashes():
    paths = [Path(__file__), PLAN, Path(__file__).with_name('material_position_run.py')]
    paths += [implementation_path(name) for name in (
        'inference_client.py', 'rich_writer_interface.py', 'rich_styleguide.py', 'rich_material_position.py')]
    return {**{str(p.relative_to(ROOT)): sha(p) for p in paths}, **asset_hashes()}


def copy_fixed(source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        require(sha(source) == sha(destination), 'Frozen snapshot differs: ' + str(destination))
    else:
        destination.write_bytes(source.read_bytes())


def prepare(output):
    output = Path(output).resolve()
    summary = read_json(output / 'summary.json') if (output / 'summary.json').exists() else {}
    require(not any(output.glob('arms/*/stages/*/dispatch.json')) and
            not any(output.glob('arms/*/stages/*/prose*.json')) and
            not any(output.glob('arms/*/profiles/*.json')) and
            not summary.get('completed_cells') and not summary.get('failed_cells'),
            'Preparation cannot overwrite terminal results or prior dispatches')
    cases, frozen, budgets = [], {}, []
    for run, ident in CASE_SPECS:
        require(output != run and run not in output.parents, 'Use a separate diagnostic directory')
        case, paths = load_source(run, ident)
        cases.append(case)
        for name, source in paths.items():
            destination = output / 'source_snapshot' / ident / name
            copy_fixed(source, destination)
            frozen[str(destination.relative_to(output))] = sha(destination)
        for arm in ARMS:
            request = request_variant(case['source_request'], arm)
            path = output / 'requests' / arm / (ident + '.json')
            write_json(path, request, fixed=True)
            frozen[str(path.relative_to(output))] = sha(path)
            budget = estimate_request_budget(request)
            require(budget['dispatch_allowed'], 'Offline context gate failed: ' + case['name'])
            budgets.append({'id': ident, 'arm': arm, **budget})
    write_json(output / 'cases.json', cases, fixed=True)
    frozen['cases.json'] = sha(output / 'cases.json')
    calibration = []
    probe = ROOT / 'artifacts/rich/gemma_explicit_mode_probe_v1'
    for mode in ('false', 'true'):
        source = probe / mode / 'receipt.json'
        receipt = read_json(source)
        budget = estimate_request_budget(receipt['request'])
        observed = receipt['response']['usage']['prompt_tokens']
        destination = output / 'capability_snapshot' / mode / 'receipt.json'
        copy_fixed(source, destination)
        frozen[str(destination.relative_to(output))] = sha(destination)
        calibration.append({'mode': mode, 'source': str(source.relative_to(ROOT)), 'source_sha256': sha(source),
                            'local_template_tokens': budget['local_template_tokens'],
                            'provider_prompt_tokens': observed, 'observed_offset': observed - budget['local_template_tokens'],
                            'scope': 'One short capability request, not a representative context calibration.'})
    helpers = helper_hashes()
    for relative, expected in helpers.items():
        destination = output / 'code_snapshot' / relative
        copy_fixed(ROOT / relative, destination)
        frozen[str(destination.relative_to(output))] = expected
    manifest = {'version': VERSION, 'model': MODEL, 'arms': list(ARMS), 'temperatures': TEMPERATURES,
                'enable_thinking': THINKING,
                'n': 4, 'planned_response_n': 16, 'max_tokens': MAX_TOKENS, 'max_concurrency': 2,
                'max_completed_responses_per_cell': 1, 'max_transport_attempts_per_cell': 3,
                'source_files': frozen, 'helper_hashes': helpers, 'context_budget': budgets,
                'mode_template_checks': calibration,
                'submission_order': submission_order(cases), 'export_scope': SCOPE,
                'cohort_role': 'development', 'population_certified': False,
                'policy': 'Only temperature and explicit thinking flag vary factorially. No response/format/quality retries; eligible transport retries remain. Received orphans and uncertain dispatches are terminal.',
                'advance_criterion': 'A fixed configuration requires whole-portrait gain in at least3/4 with no substantial Stig/child regression or new consequential source contradiction. Compare each factor at fixed levels of the other; no person-specific arm selection. Confirmation only.'}
    write_json(output / 'manifest.json', manifest, fixed=True)
    write_outputs(output, cases, {}, {})
    print(json.dumps({'prepared': 4, 'planned_responses': 16, 'inference_calls': 0}))


def frozen_inputs(output):
    output = Path(output)
    manifest, cases = read_json(output / 'manifest.json'), read_json(output / 'cases.json')
    require(manifest['version'] == VERSION and manifest['model'] == MODEL and manifest['arms'] == list(ARMS) and
            manifest['temperatures'] == TEMPERATURES and manifest['enable_thinking'] == THINKING and
            manifest['n'] == 4 and manifest['planned_response_n'] == 16 and
            manifest['max_tokens'] == MAX_TOKENS and manifest['max_concurrency'] == 2 and
            manifest['max_completed_responses_per_cell'] == 1 and manifest['max_transport_attempts_per_cell'] == 3,
            'Frozen design or settings changed')
    require([c['id'] for c in cases] == [i for _, i in CASE_SPECS] and
            manifest['submission_order'] == submission_order(cases), 'Frozen cohort/order changed')
    require(manifest['helper_hashes'] == helper_hashes(), 'Relevant helper or protocol changed')
    for relative, expected in manifest['source_files'].items():
        require(sha(output / relative) == expected, 'Frozen input changed: ' + relative)
    for case in cases:
        folder = output / 'source_snapshot' / case['id']
        require(read_json(folder / 'profile.json') == case['source_profile'], 'Source profile differs')
        raw = accepted_result(read_json(folder / 'prose.attempt1.json'), read_json(folder / 'prose.json'), case['source_request'])
        require(all(case['source_profile'][k] == v for k, v in normalize_prose(raw).items()), 'Source profile/result mismatch')
        for name, metadata in case['source_files'].items():
            require(sha(folder / name) == metadata['sha256'], 'Source lineage hash differs')
        for arm in ARMS:
            actual = read_json(output / 'requests' / arm / (case['id'] + '.json'))
            require(digest(actual) == digest(request_variant(case['source_request'], arm)), 'Frozen request differs')
    return manifest, cases


def profile_for(case, raw, arm):
    result = {**copy.deepcopy(case['source_profile']), **normalize_prose(raw)}
    original_contract = copy.deepcopy(case['source_profile'].get('writer_contract'))
    result.update(recipe=VERSION, experiment_arm=arm, stage_scope='writer_only', assessment_status='unreviewed',
                  population_certified=False, export_scope=SCOPE,
                  source_writer_contract=original_contract,
                  source_generation_contract=copy.deepcopy(case['source_profile'].get('generation_contract')),
                  writer_contract={'version': VERSION, 'style': 'swedish-guide-v1', 'temperature': TEMPERATURES[arm],
                                   'enable_thinking': THINKING[arm], 'max_tokens': MAX_TOKENS,
                                   'max_completed_responses': 1, 'research_only': True},
                  generation_contract={'version': VERSION, 'stage_scope': 'writer_only', 'experimental': True},
                  decoding_diagnostic={'temperature': TEMPERATURES[arm], 'enable_thinking': THINKING[arm],
                                       'raw_field_order': list(raw['texter'])},
                  stage_lineage={'source_run': case['source_run'],
                      'source_profile_sha256': case['source_files']['profile.json']['sha256'],
                      'source_request_sha256': digest(case['source_request']), 'writer_arm': arm})
    return result


def verify_receipt(output, case, arm):
    folder = Path(output) / 'arms' / arm / 'stages' / case['id']
    envelope, accepted = read_json(folder / 'prose.attempt1.json'), read_json(folder / 'prose.json')
    request = request_variant(case['source_request'], arm)
    require(envelope['input_sha256'] == accepted['input_sha256'] == digest(request), 'Stage request signature differs')
    require(envelope['messages_sha256'] == digest(request['messages']), 'Message signature differs')
    require(accepted['validation_attempts'] == [{'attempt': 1, 'errors': []}], 'Unexpected response attempts')
    require(read_json(folder / 'dispatch.json')['request_sha256'] == digest(request), 'Dispatch request differs')
    return accepted_result(envelope, accepted, request), envelope['receipt']


def write_outputs(output, cases, completed, failures):
    totals = {'responses': 0, 'prompt_tokens': 0, 'completion_tokens': 0, 'total_tokens': 0,
              'reported_reasoning_tokens': 0, 'responses_without_reasoning_usage': 0,
              'responses_without_complete_usage': 0, 'recorded_transport_errors': 0}
    contexts = []
    for arm in ARMS:
        run = output / 'arms' / arm
        run.mkdir(parents=True, exist_ok=True)
        profiles = [completed[(arm, c['id'])] for c in cases if (arm, c['id']) in completed]
        (run / 'profiles.jsonl').write_text(''.join(json.dumps(p, ensure_ascii=False) + '\n' for p in profiles))
        write_json(run / 'failures.json', [failures[(arm, c['id'])] for c in cases if (arm, c['id']) in failures])
        for path in sorted((run / 'stages').glob('*/prose.attempt1.json')):
            receipt = read_json(path)['receipt']
            values = receipt.get('usage') or {}
            totals['responses'] += 1
            totals['recorded_transport_errors'] += len(receipt.get('transport_errors', []))
            totals['responses_without_complete_usage'] += not all(type(values.get(k)) is int for k in ('prompt_tokens', 'completion_tokens', 'total_tokens'))
            for key in ('prompt_tokens', 'completion_tokens', 'total_tokens'):
                if type(values.get(key)) is int:
                    totals[key] += values[key]
            reasoning = (values.get('completion_tokens_details') or {}).get('reasoning_tokens')
            if type(reasoning) is int:
                totals['reported_reasoning_tokens'] += reasoning
            else:
                totals['responses_without_reasoning_usage'] += 1
            contexts.append({'id': path.parent.name, 'arm': arm, 'receipt_sha256': sha(path),
                'requested_enable_thinking': THINKING[arm], 'reported_reasoning_tokens': reasoning,
                'provider_prompt_tokens': values.get('prompt_tokens'),
                'headroom': 32768 - MAX_TOKENS - values['prompt_tokens'] if type(values.get('prompt_tokens')) is int else None})
    write_json(output / 'summary.json', {'planned_response_n': 16, 'completed_cells': len(completed),
        'failed_cells': len(failures), 'pending_cells': 16 - len(completed) - len(failures),
        'unknown_dispatches': sum(bool(f.get('dispatched')) and not f.get('received_response') for f in failures.values()),
        'new_writer_usage': totals, 'context_observations': contexts,
        'scope': 'New completed responses only; historical receipts excluded and unreceived usage unknown.'})


def infer(output, key_file=None, workers=2):
    require(type(workers) is int and 1 <= workers <= 2, 'Use one or two concurrent requests')
    output = Path(output).resolve()
    manifest, cases = frozen_inputs(output)
    completed, failures = {}, {}
    for arm in ARMS:
        run = output / 'arms' / arm
        old = read_json(run / 'failures.json') if (run / 'failures.json').exists() else []
        require(len({f['id'] for f in old}) == len(old) and {f['id'] for f in old} <= {c['id'] for c in cases}, 'Invalid failure set')
        failures.update({(arm, f['id']): f for f in old})
        for case in cases:
            folder, key = run / 'stages' / case['id'], (arm, case['id'])
            profile_path = run / 'profiles' / (case['id'] + '.json')
            require(len(list(folder.glob('prose.attempt*.json'))) <= 1, 'Unexpected extra response')
            if (folder / 'prose.json').exists():
                require(key not in failures, 'Accepted stage conflicts with terminal failure')
                raw, _ = verify_receipt(output, case, arm)
                profile = profile_for(case, raw, arm)
                write_json(profile_path, profile, fixed=True)
                completed[key] = profile
            else:
                require(not profile_path.exists(), 'Profile lacks accepted response')
                received, dispatched = (folder / 'prose.attempt1.json').exists(), (folder / 'dispatch.json').exists()
                if key not in failures and (received or dispatched):
                    failures[key] = {'id': case['id'], 'arm': arm, 'name': case['name'],
                        'error': 'Interrupted response or uncertain dispatch is terminal; never requeried.',
                        'received_response': received, 'dispatched': dispatched}
    write_outputs(output, cases, completed, failures)
    by_id = {c['id']: c for c in cases}
    pending = [(d['arm'], by_id[d['id']]) for d in manifest['submission_order']
               if (d['arm'], d['id']) not in completed and (d['arm'], d['id']) not in failures]
    clients = {mode: GroundedClient(MODEL, key_file=key_file, timeout=240, enable_thinking=mode)
               for mode in {THINKING[arm] for arm, _ in pending}}

    def one(arm, case):
        folder = output / 'arms' / arm / 'stages' / case['id']
        request = request_variant(case['source_request'], arm)
        budget = estimate_request_budget(request)
        write_json(folder / 'context_budget.json', budget, fixed=True)
        require(budget['dispatch_allowed'], 'Offline context gate failed before dispatch')
        marker = {'id': case['id'], 'arm': arm, 'request_sha256': digest(request),
                  'dispatched_utc': datetime.now(timezone.utc).isoformat()}
        with (folder / 'dispatch.json').open('x') as handle:
            handle.write(json.dumps(marker, ensure_ascii=False, indent=2) + '\n')
        receipt = clients[THINKING[arm]].chat(request['messages'], temperature=TEMPERATURES[arm], max_tokens=MAX_TOKENS)
        write_json(folder / 'prose.attempt1.json', {'input_sha256': digest(request),
            'messages_sha256': digest(request['messages']), 'receipt': receipt}, fixed=True)
        verify_transport(receipt, request)
        require(not completion_failure(receipt), completion_failure(receipt) or '')
        require(receipt['response']['choices'][0]['finish_reason'] == 'stop', 'Incomplete response')
        raw = parse_result(receipt['text'])
        write_json(folder / 'prose.json', {'input_sha256': digest(request), 'model': MODEL, 'result': raw,
            'validation_attempts': [{'attempt': 1, 'errors': []}]}, fixed=True)
        profile = profile_for(case, raw, arm)
        write_json(output / 'arms' / arm / 'profiles' / (case['id'] + '.json'), profile, fixed=True)
        return profile

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(one, a, c): (a, c) for a, c in pending}
        for future in as_completed(futures):
            arm, case = futures[future]
            try:
                completed[(arm, case['id'])] = future.result()
                print(json.dumps({'arm': arm, 'name': case['name'], 'completed_cells': len(completed)}), flush=True)
            except Exception as error:
                folder = output / 'arms' / arm / 'stages' / case['id']
                failure = {'id': case['id'], 'arm': arm, 'name': case['name'], 'error': str(error),
                    'dispatched': (folder / 'dispatch.json').exists(), 'received_response': (folder / 'prose.attempt1.json').exists()}
                failures[(arm, case['id'])] = failure
                print(json.dumps(failure, ensure_ascii=False), flush=True)
            write_outputs(output, cases, completed, failures)
    if failures:
        raise SystemExit(1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--prepare', action='store_true')
    parser.add_argument('--infer', action='store_true')
    parser.add_argument('--key-file')
    parser.add_argument('--workers', type=int, default=2)
    args = parser.parse_args()
    if args.prepare and args.infer:
        parser.error('--prepare and --infer are mutually exclusive')
    if args.infer:
        infer(args.output, args.key_file, args.workers)
    else:
        prepare(args.output)
