"""Six-person input-position diagnostic; offline preparation is the default.

One completed response per cell. Received failures and uncertain dispatches are
terminal. GroundedClient's existing, declared transport retries remain enabled.
"""

import sys
from pathlib import Path

# Explicit research entry point; archived modules are outside the current src tree.
sys.path[:0] = [str(Path(__file__).resolve().parents[3]),
                str(Path(__file__).resolve().parents[3] / "src")]
from experiments.archive import implementation_path
import argparse
import copy
import hashlib
import json
import re
import shutil
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[3]
from inference_client import GroundedClient, completion_failure
from experiments.archive.rich_material_position import ARMS, VERSION, request_variant
from rich_styleguide import SYSTEM
from rich_writer_interface import normalize_prose, validate_writer_output
from gemma_token_budget import asset_hashes, estimate_budget

MODEL, MAX_TOKENS, TEMPERATURE = 'nvidia/google/gemma-4-31b-it', 8192, 0.7
PLAN = Path(__file__).with_name('MATERIAL_POSITION_EXPERIMENT_2026-11-29.md')
RECENT = ROOT / 'artifacts/rich/gemma_continuous_life_v1_four/arms/notes'
BROAD = ROOT / 'artifacts/rich/gemma_styleguide_broad13'
CASE_SPECS = (
    (RECENT, '6ae817a8c3c32d8710723db306e19254'),
    (RECENT, 'b5aff478f73fa113f523f4fd1abc0d88'),
    (RECENT, 'efb5ebbcacb7983850909e61fd81a7e4'),
    (RECENT, '19a83db5769a9e637dd6ada04fcb4f97'),
    (BROAD, '87c54dce08bbb73fb8947b898931eeca'),
    (BROAD, 'ab6f0a5a34f59e1e407f6557309d0e2b'),
)
SCOPE = 'Writer-only development diagnostic; not population certified or a production export.'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def digest(value):
    # Preserve insertion order as part of this experiment's request identity.
    return hashlib.sha256(json.dumps(value, ensure_ascii=False).encode()).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text())


def write_json(path, value, fixed=False):
    path = Path(path)
    data = json.dumps(value, ensure_ascii=False, indent=2) + '\n'
    path.parent.mkdir(parents=True, exist_ok=True)
    if fixed and path.exists():
        require(path.read_text() == data, 'Frozen file changed: ' + str(path))
        return
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(data)
    temporary.replace(path)


def parse_result(text):
    text = text.strip()
    if text.startswith('```'):
        text = re.sub(r'^```(?:json)?\s*', '', text, flags=re.I)
        text = re.sub(r'\s*```$', '', text)

    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, 'Duplicate response key: ' + key)
            result[key] = value
        return result

    value = json.loads(text, object_pairs_hook=unique)
    errors = validate_writer_output(value)
    require(not errors, '; '.join(errors))
    return value


def verify_transport(receipt, request):
    require(receipt['request'] == request and digest(receipt['request']) == digest(request),
            'Actual request differs from frozen request')
    require(receipt['model'] == MODEL and receipt['request_sha256'] == digest(request), 'Request/model hash differs')
    require(json.loads(receipt['raw_response']) == receipt['response'], 'Parsed and raw response differ')
    response = receipt['response']
    require(receipt['usage'] == response.get('usage', {}), 'Receipt usage differs from response')
    message = response.get('choices', [{}])[0].get('message', {})
    require(receipt['text'] == message.get('content'), 'Receipt final text differs from response')


def accepted_result(envelope, accepted, request):
    receipt = envelope['receipt']
    verify_transport(receipt, request)
    require(not completion_failure(receipt), completion_failure(receipt) or '')
    require(receipt['response']['choices'][0]['finish_reason'] == 'stop', 'Response did not finish normally')
    raw = parse_result(receipt['text'])
    require(accepted['result'] == raw, 'Accepted result differs from response')
    return raw


def load_source(run, ident):
    paths = {'profile.json': run / 'profiles' / (ident + '.json'),
             'prose.attempt1.json': run / 'stages' / ident / 'prose.attempt1.json',
             'prose.json': run / 'stages' / ident / 'prose.json'}
    profile, envelope, accepted = (read_json(paths[n]) for n in paths)
    request = envelope['receipt']['request']
    require(profile['id'] == ident, 'Source person differs')
    require({k: v for k, v in request.items() if k != 'messages'} == {
        'model': MODEL, 'temperature': TEMPERATURE, 'max_tokens': MAX_TOKENS, 'stream': False},
        'Historical generation settings differ')
    require(request['messages'][0] == {'role': 'system', 'content': SYSTEM}, 'Historical v1 guide differs')
    request_variant(request, 'control')
    raw = accepted_result(envelope, accepted, request)
    require(all(profile[k] == v for k, v in normalize_prose(raw).items()), 'Source profile differs from accepted output')
    case = {'id': ident, 'name': profile['base']['name'], 'source_run': str(run),
            'source_profile': profile, 'source_request': request,
            'source_files': {name: {'path': str(path), 'sha256': sha(path)} for name, path in paths.items()},
            'cohort_role': 'Development case; previously generated, not untouched holdout.',
            'source_prompt_tokens': envelope['receipt']['usage'].get('prompt_tokens')}
    return case, paths


def helper_hashes():
    paths = [Path(__file__), PLAN, *(implementation_path(name) for name in (
        'rich_material_position.py', 'rich_writer_interface.py', 'inference_client.py', 'rich_styleguide.py'))]
    return {**{str(p.relative_to(ROOT)): sha(p) for p in paths}, **asset_hashes()}


def prepare(output):
    output = Path(output).resolve()
    summary = read_json(output / 'summary.json') if (output / 'summary.json').exists() else {}
    require(not any(output.glob('arms/*/stages/*/dispatch.json')) and
            not any(output.glob('arms/*/stages/*/prose*.json')) and
            not any(output.glob('arms/*/profiles/*.json')) and
            not summary.get('completed_cells') and not summary.get('failed_cells'),
            'Preparation cannot overwrite a run with dispatches, responses or terminal results')
    require(len(CASE_SPECS) == 6 and tuple(ARMS) == ('control', 'material_last'), 'Unexpected study design')
    cases, snapshots = [], {}
    for run, ident in CASE_SPECS:
        require(output != run and run not in output.parents, 'Use a separate diagnostic directory')
        case, paths = load_source(run, ident)
        cases.append(case)
        snapshots[ident] = paths
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / 'cases.json', cases, fixed=True)
    frozen, budgets = {'cases.json': sha(output / 'cases.json')}, []
    for case in cases:
        for name, source in snapshots[case['id']].items():
            destination = output / 'source_snapshot' / case['id'] / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            if destination.exists():
                require(sha(destination) == sha(source), 'Source snapshot changed')
            else:
                shutil.copyfile(source, destination)
            frozen[str(destination.relative_to(output))] = sha(destination)
        for arm in ARMS:
            request = request_variant(case['source_request'], arm)
            destination = output / 'requests' / arm / (case['id'] + '.json')
            write_json(destination, request, fixed=True)
            frozen[str(destination.relative_to(output))] = sha(destination)
            budget = estimate_budget(request['messages'], max_tokens=MAX_TOKENS)
            require(budget['dispatch_allowed'], 'Offline context gate failed: ' + case['name'] + '/' + arm)
            budgets.append({'arm': arm, 'id': case['id'], **budget})
    helpers = helper_hashes()
    for relative, expected in helpers.items():
        destination = output / 'code_snapshot' / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists():
            require(sha(destination) == expected, 'Code snapshot changed')
        else:
            shutil.copyfile(ROOT / relative, destination)
        frozen[str(destination.relative_to(output))] = expected
    manifest = {'version': VERSION, 'model': MODEL, 'arms': list(ARMS), 'n': 6, 'planned_response_n': 12,
                'max_tokens': MAX_TOKENS, 'temperature': TEMPERATURE, 'max_concurrency': 2,
                'max_completed_responses_per_cell': 1, 'max_transport_attempts_per_cell': 3,
                'source_files': frozen, 'helper_hashes': helpers,
                'submission_order': [{'id': c['id'], 'arm': a} for c in cases for a in ARMS],
                'export_scope': SCOPE, 'cohort_role': 'development', 'population_certified': False,
                'context_budget': budgets,
                'retry_policy': 'No format, quality or completion retry. Existing HTTP/network transport retries only. Received orphan and uncertain dispatch are terminal; their unreceived usage is unknown.',
                'comparison_limit': 'One stochastic output per cell; two source cohorts with different fixed material versions, paired within each person.'}
    write_json(output / 'manifest.json', manifest, fixed=True)
    write_outputs(output, manifest, cases, {}, {})
    print(json.dumps({'prepared': len(cases), 'planned_responses': 12, 'inference_calls': 0}))


def frozen_inputs(output):
    output = Path(output)
    manifest, cases = read_json(output / 'manifest.json'), read_json(output / 'cases.json')
    require(manifest['version'] == VERSION and manifest['arms'] == list(ARMS) and manifest['n'] == 6 and
            manifest['planned_response_n'] == 12 and manifest['max_concurrency'] == 2 and
            manifest['max_completed_responses_per_cell'] == 1 and manifest['max_transport_attempts_per_cell'] == 3,
            'Frozen study design differs')
    require([c['id'] for c in cases] == [i for _, i in CASE_SPECS] and manifest['model'] == MODEL and
            manifest['max_tokens'] == MAX_TOKENS and manifest['temperature'] == TEMPERATURE, 'Frozen cohort/settings differ')
    require(manifest['helper_hashes'] == helper_hashes(), 'Relevant helper or plan changed after freeze')
    require(manifest['submission_order'] == [{'id': c['id'], 'arm': a} for c in cases for a in ARMS], 'Submission order differs')
    for relative, expected in manifest['source_files'].items():
        require(sha(output / relative) == expected, 'Frozen input changed: ' + relative)
    for case in cases:
        folder = output / 'source_snapshot' / case['id']
        require(read_json(folder / 'profile.json') == case['source_profile'], 'Frozen profile mismatch')
        envelope, accepted = read_json(folder / 'prose.attempt1.json'), read_json(folder / 'prose.json')
        accepted_result(envelope, accepted, case['source_request'])
        for name, metadata in case['source_files'].items():
            require(sha(folder / name) == metadata['sha256'], 'Source lineage hash differs')
        for arm in ARMS:
            request = read_json(output / 'requests' / arm / (case['id'] + '.json'))
            require(digest(request) == digest(request_variant(case['source_request'], arm)), 'Frozen arm request differs')
    return manifest, cases


def profile_for(case, raw, arm):
    result = {**copy.deepcopy(case['source_profile']), **normalize_prose(raw)}
    result.update(recipe=VERSION, experiment_arm=arm, stage_scope='writer_only', assessment_status='unreviewed',
                  population_certified=False, export_scope=SCOPE,
                  material_position_diagnostic={'version': VERSION, 'raw_field_order': list(raw['texter']),
                      'source_run': case['source_run'], 'source_profile_sha256': case['source_files']['profile.json']['sha256'],
                      'source_request_sha256': digest(case['source_request'])})
    return result


def verify_receipt(output, case, arm):
    folder = Path(output) / 'arms' / arm / 'stages' / case['id']
    envelope, accepted = read_json(folder / 'prose.attempt1.json'), read_json(folder / 'prose.json')
    request = request_variant(case['source_request'], arm)
    require(envelope['input_sha256'] == accepted['input_sha256'] == digest(request), 'Stage request signature differs')
    require(envelope['messages_sha256'] == digest(request['messages']), 'Message signature differs')
    require(accepted['validation_attempts'] == [{'attempt': 1, 'errors': []}], 'Unexpected response attempts')
    raw = accepted_result(envelope, accepted, request)
    marker = read_json(folder / 'dispatch.json')
    require(marker['request_sha256'] == digest(request), 'Dispatch request differs')
    return raw, envelope['receipt']


def write_outputs(output, manifest, cases, completed, failures):
    totals = {'responses': 0, 'prompt_tokens': 0, 'completion_tokens': 0, 'total_tokens': 0,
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
            contexts.append({'id': path.parent.name, 'arm': arm, 'receipt_sha256': sha(path),
                             'provider_prompt_tokens': values.get('prompt_tokens'),
                             'headroom': 32768 - MAX_TOKENS - values['prompt_tokens'] if type(values.get('prompt_tokens')) is int else None})
    write_json(output / 'summary.json', {'planned_response_n': 12, 'completed_cells': len(completed),
        'failed_cells': len(failures), 'pending_cells': 12 - len(completed) - len(failures),
        'unknown_dispatches': sum(bool(f.get('dispatched')) and not f.get('received_response') for f in failures.values()),
        'new_writer_usage': totals, 'context_observations': contexts,
        'scope': 'New completed writer responses only. Historical snapshots excluded. Unreceived requests may have unknown usage.'})


def infer(output, key_file=None, workers=2):
    require(type(workers) is int and 1 <= workers <= 2, 'Use one or two concurrent requests')
    output = Path(output).resolve()
    manifest, cases = frozen_inputs(output)
    completed, failures = {}, {}
    for arm in ARMS:
        run = output / 'arms' / arm
        old_failures = read_json(run / 'failures.json') if (run / 'failures.json').exists() else []
        require(len({f['id'] for f in old_failures}) == len(old_failures) and
                {f['id'] for f in old_failures} <= {c['id'] for c in cases}, 'Invalid terminal failure set')
        failures.update({(arm, f['id']): f for f in old_failures})
        for case in cases:
            folder, key = run / 'stages' / case['id'], (arm, case['id'])
            profile_path = run / 'profiles' / (case['id'] + '.json')
            require(len(list(folder.glob('prose.attempt*.json'))) <= 1, 'Unexpected extra response')
            if (folder / 'prose.json').exists():
                require(key not in failures, 'Accepted output also marked failed')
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
    write_outputs(output, manifest, cases, completed, failures)
    pending = [(a, c) for c in cases for a in ARMS if (a, c['id']) not in completed and (a, c['id']) not in failures]
    client = GroundedClient(MODEL, key_file=key_file, timeout=240) if pending else None

    def one(arm, case):
        folder = output / 'arms' / arm / 'stages' / case['id']
        request = request_variant(case['source_request'], arm)
        budget = estimate_budget(request['messages'], max_tokens=MAX_TOKENS)
        write_json(folder / 'context_budget.json', budget, fixed=True)
        require(budget['dispatch_allowed'], 'Offline context gate failed before dispatch')
        marker = {'id': case['id'], 'arm': arm, 'request_sha256': digest(request),
                  'dispatched_utc': datetime.now(timezone.utc).isoformat()}
        # Exclusive marker prevents a second process from dispatching this cell.
        with (folder / 'dispatch.json').open('x') as handle:
            handle.write(json.dumps(marker, ensure_ascii=False, indent=2) + '\n')
        receipt = client.chat(request['messages'], temperature=TEMPERATURE, max_tokens=MAX_TOKENS)
        envelope = {'input_sha256': digest(request), 'messages_sha256': digest(request['messages']), 'receipt': receipt}
        write_json(folder / 'prose.attempt1.json', envelope, fixed=True)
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
                           'dispatched': (folder / 'dispatch.json').exists(),
                           'received_response': (folder / 'prose.attempt1.json').exists()}
                failures[(arm, case['id'])] = failure
                print(json.dumps(failure, ensure_ascii=False), flush=True)
            write_outputs(output, manifest, cases, completed, failures)
    if failures:
        raise SystemExit(1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--prepare', action='store_true', help='Explicit offline preparation (also the default)')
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
