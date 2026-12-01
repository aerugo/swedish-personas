"""Read-only execution audit of a targeted recipe 0.20 development cohort.

Run after the generating invocation has terminated (default), or pass
--in-progress so a dispatch awaiting a receipt is never called terminal unknown.
Only --output is written; no inference, regeneration or source changes occur.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
from rich_pipeline import StageRunner, digest, parse_json
from rich_run_inputs import validate_request_inputs, validate_source_inputs
from rich_writer_interface import normalize_prose
from rich_work import load_frozen_assets
import rich_export as export
import rich_pipeline as pipeline
import rich_styleguide as styleguide
from rich_request_representation import payload_text, assistant_text
from rich_context import VERSION_SCOPE, project_components
from rich_family import TIMELINE_PROMPT_VERSION
from rich_practices import INTERACTIONS_VERSION, choose_practices, prompt_practices, FROZEN_PATH

VERSION = 'interaction20-execution-audit-0.2'
REPLAY_BASELINE = ROOT / 'artifacts/rich/gemma_practice19_check'
ATTEMPT = re.compile(r'(.+)\.attempt([1-9][0-9]*)\.json$')
GUARD = re.compile(r'(.+)\.(budget|dispatch|failure)([1-9][0-9]*)\.json$')
LISTS = ('skills_and_expertise_list', 'hobbies_and_interests_list')


def audit(run, *, in_progress=False):
    run = Path(run).resolve()
    bindings, issues, replay_bindings = {}, [], {}

    def raw(path):
        path = Path(path)
        data = path.read_bytes()
        relative = str(path.relative_to(run))
        hashed = hashlib.sha256(data).hexdigest()
        if relative in bindings and bindings[relative] != hashed:
            raise ValueError('Input changed during audit: ' + relative)
        bindings[relative] = hashed
        return data

    def read(path):
        return json.loads(raw(path))

    def check(ok, message):
        if not ok:
            issues.append(message)

    def verify(call, label):
        try:
            return call()
        except (ValueError, KeyError, TypeError, OSError, IndexError) as error:
            issues.append(label + ': ' + str(error))
            return None

    def index(rows, label):
        out = {}
        for row in rows:
            ident = row.get('id')
            if not isinstance(ident, str) or not re.fullmatch(r'[A-Za-z0-9_-]+', ident):
                raise ValueError('Unsafe or absent ID: ' + label)
            if ident in out:
                raise ValueError('Duplicate ID: ' + label + '/' + ident)
            out[ident] = row
        return out

    manifest, sampled, registry = (read(run / name) for name in ('manifest.json', 'sampled.json', 'registry.json'))
    if manifest.get('recipe') != 'rich-swedish-development-0.20':
        raise ValueError('This targeted-development auditor requires recipe0.20')
    if not in_progress and not all((run / name).exists() for name in ('summary.json', 'profiles.jsonl', 'failures.json')):
        raise ValueError('Final audit requires finished invocation ledgers; use --in-progress while generating')
    declared_replay = manifest.get('reuse_run')
    check(isinstance(declared_replay, str) and Path(declared_replay).resolve() == REPLAY_BASELINE.resolve()
          and manifest.get('fresh_inference') is False, 'Run does not declare the fixed recipe0.19 exact-request replay')
    check(digest(sampled) == manifest.get('sample_sha256'), 'Sample hash differs from manifest')
    check(digest(registry) == manifest.get('registry_sha256'), 'Registry hash differs from manifest')
    samples = index(sampled, 'sample')
    check(type(manifest.get('n')) is int and len(samples) == manifest['n'], 'Sample count differs from manifest')
    selection = manifest.get('development_selection')
    if not isinstance(selection, dict):
        raise ValueError('Missing declared targeted-development selection')
    check(manifest.get('cohort_role') == 'development', 'Selected cohort is not development only')
    check(selection.get('version') == 'targeted-development-selection-0.1', 'Unsupported selection declaration')
    indices, pool_size = selection.get('indices'), selection.get('source_pool_size')
    check(type(pool_size) is int and pool_size > 0 and isinstance(indices, list)
          and len(indices) == len(samples) and all(type(i) is int and 0 <= i < pool_size for i in indices)
          and len(set(indices)) == len(indices), 'Invalid selected source-pool indices/count')
    check(selection.get('selected_ids') == list(samples), 'Selected IDs/order differ from sampled cohort')
    check(isinstance(selection.get('full_pool_sha256'), str)
          and re.fullmatch(r'[0-9a-f]{64}', selection['full_pool_sha256']) is not None,
          'Missing declared full-pool digest')
    check(selection.get('purpose') == 'Explicit targeted development; not a representative validation sample',
          'Selection purpose does not declare its population limitation')
    check(manifest.get('population_certified') is not True, 'Targeted manifest claims population certification')
    check(manifest.get('writer_style') == styleguide.STYLE and manifest.get('writer_brief', 'full') == 'full',
          'Run does not use the original v1 guide with the full writer payload')
    contract = manifest.get('generation_contract', {})
    practice_mode = 'everyday_practices' in contract
    check(practice_mode and contract.get('everyday_practices') == INTERACTIONS_VERSION,
          'Interaction20 requires the explicit interaction-material contract')
    library = verify(lambda: export._practice_library(run, manifest), 'Frozen practice library')
    if practice_mode:
        check(contract.get('everyday_practices') == INTERACTIONS_VERSION,
              'Optional practice contract differs from supported version')
        raw(run / FROZEN_PATH)
    integrated = 'work' in contract or 'life_material' in contract
    expected_writer = pipeline.writer_contract(styleguide.STYLE, integrated=integrated, brief='full')
    check(manifest.get('writer_contract') == expected_writer, 'Manifest differs from original v1 writer contract')
    check(contract.get('life_validation') == 'context-references-timeline-0.2', 'Strict timeline validation not declared')
    check(contract.get('context') == VERSION_SCOPE, 'Source scope0.4 not declared')
    check(contract.get('life_prompt') == TIMELINE_PROMPT_VERSION, 'Explicit timeline prompt not declared')
    check(manifest.get('review_model') is None, 'Run declares additional diagnostic model calls')
    protocol = read(run / 'protocol.json')
    for key in ('recipe', 'generation_contract', 'writer_contract', 'source_code_hashes'):
        check(protocol.get(key) == manifest.get(key), 'Protocol and manifest differ: ' + key)
    check(protocol.get('ids') == list(samples) and protocol.get('indices') == selection.get('indices'),
          'Protocol selected cohort differs')
    for relative, expected in protocol.get('input_hashes', {}).items():
        path = (run / relative).resolve()
        if not path.is_relative_to(run):
            raise ValueError('Protocol input path escapes run')
        check(hashlib.sha256(raw(path)).hexdigest() == expected, 'Protocol input changed: ' + relative)
    representation = verify(lambda: export._request_representation(manifest), 'Export request representation')
    if representation is None:
        raise ValueError('No valid recipe0.20 request representation')
    required_helpers = {'src/' + name for name in ('rich_export.py', 'rich_pipeline.py', 'rich_run_inputs.py',
        'rich_request_representation.py', 'rich_request_budget.py', 'rich_family.py', 'rich_styleguide.py',
        'rich_writer_interface.py', 'rich_work.py', 'rich_context.py')}
    if practice_mode:
        required_helpers.add('src/rich_practices.py')
    check(required_helpers <= set(manifest.get('source_code_hashes', {})), 'Frozen helper inventory is incomplete')
    for name, expected in manifest.get('source_code_hashes', {}).items():
        path = (run / 'code_snapshot' / name).resolve()
        if not path.is_relative_to(run / 'code_snapshot'):
            raise ValueError('Code path escapes snapshot')
        check(hashlib.sha256(raw(path)).hexdigest() == expected, 'Frozen code changed: ' + name)
        current = (ROOT / name).resolve()
        if not current.is_relative_to(ROOT / 'src'):
            raise ValueError('Current helper path escapes src')
        check(hashlib.sha256(current.read_bytes()).hexdigest() == expected,
              'Audit helper differs from frozen source: ' + name)
    verify(lambda: validate_request_inputs(run, manifest), 'Frozen request assets')
    verify(lambda: validate_source_inputs(run, manifest, registry), 'Frozen statistical sources')
    work_assets = None
    if 'prelife_work' in manifest:
        work_assets = verify(lambda: load_frozen_assets(run, manifest['prelife_work']), 'Frozen work inputs')
    for directory in ('request_budget_inputs', 'source_inputs', 'prelife_work_inputs'):
        for path in sorted((run / directory).rglob('*')):
            if path.is_file():
                raw(path)

    def request_signature(request, stage, label):
        messages = request.get('messages', [])
        expected_model = manifest.get('review_model') if stage.startswith(('life_audit', 'independent_review')) else manifest.get('model')
        if (not isinstance(messages, list) or len(messages) < 2 or
                messages[0].get('role') != 'system' or messages[1].get('role') != 'user'):
            raise ValueError('Missing initial system/user messages: ' + label)
        payload = json.loads(messages[1]['content'])
        if stage != 'life':
            check('everyday_practices' not in payload,
                  'Procedural material leaked into a non-life request: ' + label)
        check(messages[1]['content'] == payload_text(payload, version=representation),
              'Initial user JSON differs from declared compact representation: ' + label)
        signature = {'recipe': manifest['recipe'], 'model': expected_model,
            'system': messages[0]['content'], 'payload': payload,
            'temperature': request.get('temperature'), 'max_tokens': request.get('max_tokens'),
            'max_attempts': 1 if stage == 'believability' else 4 if stage == 'work' else 3,
            'request_representation': representation, 'code_sha256': digest(manifest['source_code_hashes'])}
        config = {key: request[key] for key in ('reasoning_effort', 'chat_template_kwargs') if key in request}
        if config:
            signature['request_config'] = config
        if stage == 'prose':
            check(messages[0]['content'] == styleguide.SYSTEM, 'Writer system is not the exact original v1 guide: ' + label)
            check(request.get('temperature') == expected_writer['temperature']
                  and request.get('max_tokens') == expected_writer['max_tokens'],
                  'Writer settings differ from the original v1 contract: ' + label)
        elif stage == 'life':
            check(messages[0]['content'] == pipeline.life_system(
                    editorial_material='life_material' in contract, work_before_life='work' in contract,
                    explicit_timeline=True), 'Life prompt differs from explicit family example: ' + label)
            check(request.get('temperature') == 0.7 and request.get('max_tokens') == 8192,
                  'Life settings differ from frozen protocol: ' + label)
        check(stage in {'believability', 'editor', 'work', 'life', 'prose'},
              'Undeclared extra inference stage: ' + label)
        check(not config, 'Request unexpectedly changes reasoning configuration: ' + label)
        return signature

    scope_requests = []
    practice_requests = []

    def validate_scope_request(request, documents, ident, stage, label):
        if stage not in {'work', 'life', 'prose'}:
            return
        payload = json.loads(request['messages'][1]['content'])
        selected = documents['candidates.json']['edited']
        base = samples[ident]['base']
        if stage == 'life':
            if practice_mode:
                plan = choose_practices(base, selected, ident, manifest['narrative_seed'], library,
                                        interactions=True)
                actual_plan = documents.get('practice_selection.json')
                same_plan = digest(actual_plan) == digest(plan)
                same_payload = digest(payload.get('everyday_practices')) == digest(prompt_practices(plan))
                check(same_plan, 'Saved practice selection differs from frozen library/inputs: ' + label)
                check(same_payload, 'Actual life practice payload differs from logged selection: ' + label)
                practice_requests.append({'id':ident, 'receipt':label, 'status':plan['status'],
                    'selected_card_ids':[card['id'] for card in plan['selected']],
                    'interaction_suggestions':[{'card_id':card['id'], 'optional_interaction':card.get('optional_interaction')}
                                              for card in plan['selected']],
                    'exact_frozen_plan':same_plan, 'exact_prompt_projection':same_payload,
                    'selection_is_population_assignment':False})
            else:
                check('everyday_practices' not in payload and 'practice_selection.json' not in documents,
                      'Disabled run carries undeclared practice material: ' + label)
        expected = project_components(selected, base['grounded_dossier']['population_reference_year'],
                                      precise=True, scope_clarifications=True)
        if stage == 'prose':
            projected = dict(payload['statistiska_ramar'])
            projected['items'] = projected.pop('innehall') + projected.pop('endast_kontroll')
            actual_base = payload['givna_forhallanden']['base']
        else:
            projected = payload['components']
            actual_base = payload['base']
        # The writer's content/control split is allowed to change item order only.
        actual_items = {row['id']: row for row in projected['items']}
        expected_items = {row['id']: row for row in expected['items']}
        same = (len(actual_items) == len(projected['items'])
                and digest(actual_items) == digest(expected_items)
                and digest({k:v for k,v in projected.items() if k != 'items'})
                == digest({k:v for k,v in expected.items() if k != 'items'}))
        check(same, 'Actual statistical frame differs from frozen selected scope0.4: ' + label)
        check(digest(actual_base) == digest(pipeline.base_context(base, precise=True)),
              'Actual stage base differs from precise fixed context: ' + label)
        scope_requests.append({'id':ident, 'stage':stage, 'receipt':label,
            'version':projected.get('version'), 'observations':len(projected['items']),
            'exact_selected_projection':same})

    def validate_unreceipted_guards(documents, ident, stage, number):
        label = f'{ident}/{stage}.attempt{number}'
        budget_doc = documents.get(f'{stage}.budget{number}.json')
        dispatch_doc = documents.get(f'{stage}.dispatch{number}.json')
        failure_doc = documents.get(f'{stage}.failure{number}.json')
        records = [d for d in (budget_doc, dispatch_doc, failure_doc) if d is not None]
        if not records:
            raise ValueError('No preserved guard: ' + label)
        reference = records[0]
        request = reference['request']
        signature = request_signature(request, stage, label)
        binding = {'version': StageRunner.REQUEST_GUARD_VERSION, 'person_id': ident,
            'stage': stage, 'attempt': number, 'input_sha256': digest(signature),
            'messages_sha256': digest(request['messages']), 'endpoint': reference.get('endpoint'),
            'request': request, 'request_sha256': hashlib.sha256(json.dumps(request, ensure_ascii=False).encode()).hexdigest()}
        for document in records:
            StageRunner._check_guard(document, binding, 'Unreceipted guard')
        if budget_doc is not None:
            budget = budget_doc.get('budget')
            StageRunner._check_budget_identity(budget, binding)
            gate = manifest['request_policy']['context_gate']
            if gate is not None:
                check(isinstance(budget, dict) and all(budget.get(k) == v for k, v in gate.items()),
                      'Unreceipted budget differs from frozen context policy: ' + label)
        if dispatch_doc is not None:
            check(budget_doc is not None and dispatch_doc.get('budget_sha256') == digest(budget_doc),
                  'Unreceipted dispatch lost its budget binding: ' + label)
            check(budget_doc is not None and (budget_doc.get('budget') is None or
                  budget_doc['budget'].get('dispatch_allowed') is True),
                  'Unreceipted dispatch was not budget-authorized: ' + label)
        if failure_doc is not None and failure_doc.get('status') == 'context_budget_blocked':
            check(dispatch_doc is None and failure_doc.get('dispatched') is False
                  and failure_doc.get('received_response') is False
                  and failure_doc.get('usage_unknown') is False
                  and budget_doc is not None and failure_doc.get('budget_sha256') == digest(budget_doc)
                  and isinstance(budget_doc.get('budget'), dict)
                  and budget_doc['budget'].get('dispatch_allowed') is False,
                  'Invalid preserved context-block failure: ' + label)

    def validate_retry_messages(documents, stage, number, request, label):
        messages = request['messages']
        if number == 1:
            check(len(messages) == 2, 'First request contains undeclared conversation: ' + label)
            return
        previous = documents.get(f'{stage}.attempt{number - 1}.json')
        if not isinstance(previous, dict):
            raise ValueError('Retry lacks preceding raw response: ' + label)
        initial = previous['receipt']['request']['messages'][:2]
        check(len(messages) == 4 and messages[:2] == initial
              and messages[2] == {'role': 'assistant', 'content': assistant_text(previous['receipt']['text'], version=representation)}
              and messages[3].get('role') == 'user', 'Retry lost initial inputs or latest full draft: ' + label)
        if len(messages) == 4:
            prefix = 'Rätta JSON-resultatet. Behåll fungerande innehåll. Fel: '
            feedback = messages[3].get('content', '')
            if not isinstance(feedback, str) or not feedback.startswith(prefix):
                raise ValueError('Retry lacks standard validation feedback: ' + label)
            errors = json.loads(feedback[len(prefix):])
            check(isinstance(errors, list) and bool(errors) and all(isinstance(e, str) for e in errors),
                  'Retry lacks explicit validation errors: ' + label)

    profiles = {}
    for path in sorted((run / 'profiles').glob('*.json')):
        p = read(path)
        check(p.get('id') == path.stem, 'Profile filename differs from ID: ' + path.name)
        profiles.update(index([p], str(path)))
    indexed = None
    if (run / 'profiles.jsonl').exists():
        indexed = index([json.loads(line) for line in raw(run / 'profiles.jsonl').decode().splitlines() if line.strip()], 'profiles.jsonl')
        if in_progress:
            # A resumed CLI only rewrites its index at invocation completion.
            check(set(indexed) <= set(profiles) and all(indexed[i] == profiles[i] for i in indexed),
                  'Previously indexed profile is missing or differs from its file')
        else:
            check(indexed == profiles, 'Profile files and profiles.jsonl differ')
        check(list(indexed) == [i for i in samples if i in indexed], 'Profile index does not preserve sampled order')
    check(set(profiles) <= set(samples), 'Foreign profile IDs')
    failures = read(run / 'failures.json') if (run / 'failures.json').exists() else []
    if not isinstance(failures, list):
        raise ValueError('Invalid failures ledger')
    check(all(isinstance(f, dict) and f.get('id') in samples for f in failures), 'Foreign or malformed failure rows')
    summary = read(run / 'summary.json') if (run / 'summary.json').exists() else None
    if not in_progress:
        check(set(profiles) | {f.get('id') for f in failures} == set(samples), 'Finished invocation left unaccounted people')
        check(summary.get('expected_n') == len(samples), 'Final summary denominator mismatch')
        check(summary.get('generated_n') == len(profiles), 'Final summary generated count mismatch')
        check(summary.get('failures') == failures, 'Final summary/failure ledger mismatch')

    # Invocation journals are optional supporting evidence. They cannot replace
    # attempt receipts, final ledgers or the caller's final/in-progress assertion.
    invocation_journals = []
    for path in sorted(run.glob('execution_invocation_*.json')):
        journal = read(path)
        if not isinstance(journal, dict):
            raise ValueError('Malformed invocation journal: ' + path.name)
        profile_bindings = journal.get('completed_profile_hashes', {})
        if not isinstance(profile_bindings, dict):
            raise ValueError('Malformed invocation profile bindings')
        for ident, expected in profile_bindings.items():
            check(ident in samples, 'Invocation journal has foreign profile: ' + ident)
            path_profile = run / 'profiles' / (ident + '.json')
            check(path_profile.exists() and hashlib.sha256(raw(path_profile)).hexdigest() == expected,
                  'Previously completed profile changed after invocation: ' + ident)
        unresolved = []
        for event in journal.get('unresolved_dispatches', []):
            ident, stage, number = event.get('person_id'), event.get('stage'), event.get('attempt')
            expected_path = f'stages/{ident}/{stage}.dispatch{number}.json'
            check(ident in samples and type(number) is int and number > 0 and event.get('path') == expected_path,
                  'Malformed invocation unresolved-dispatch binding')
            dispatch_path = (run / event['path']).resolve()
            if not dispatch_path.is_relative_to(run / 'stages'):
                raise ValueError('Invocation dispatch path escapes stage directory')
            check(hashlib.sha256(raw(dispatch_path)).hexdigest() == event.get('sha256'),
                  'Invocation unresolved-dispatch hash changed: ' + event['path'])
            has_receipt = (dispatch_path.parent / f'{stage}.attempt{number}.json').exists()
            unresolved.append({**event, 'receipt_available_at_audit': has_receipt,
                               'usage_still_unknown': not has_receipt})
        invocation_journals.append({'path': path.name, 'journal': journal,
                                    'unresolved_dispatch_observations': unresolved})
    failure_events = []
    event_path = run / 'failure_events.jsonl'
    if event_path.exists():
        for line_number, line in enumerate(raw(event_path).decode().splitlines(), 1):
            if not line.strip():
                continue
            event = json.loads(line)
            if not isinstance(event, dict) or event.get('id') not in samples:
                raise ValueError('Malformed or foreign append-only failure event')
            # Deliberately retain repeated resume failures, in original order.
            failure_events.append({'line': line_number, 'event': event})

    attempts, accepted, exported_stages, events, stage_counts = [], {}, {}, [], Counter()
    stage_root = run / 'stages'
    for folder in sorted(stage_root.iterdir()) if stage_root.exists() else []:
        if not folder.is_dir():
            continue
        ident = folder.name
        check(ident in samples, 'Foreign stage person: ' + ident)
        paths = {p.name: p for p in folder.glob('*.json')}
        documents = {name: read(path) for name, path in paths.items()}
        for name, envelope in documents.items():
            match = ATTEMPT.fullmatch(name)
            if not match:
                continue
            stage, number = match.group(1), int(match.group(2))
            label = ident + '/' + name
            replay = envelope.get('reused_from')
            is_reused = replay is not None
            budget = verify(lambda: StageRunner.validate_saved_attempt(folder, ident, stage, number, envelope, require=True), label)
            if is_reused:
                check(stage in {'believability', 'work'}, 'Only classifier/work may replay; life/prose must be new: ' + label)
                source_path = Path(replay.get('path', '')).resolve() if isinstance(replay, dict) else None
                expected_parent = (REPLAY_BASELINE / 'stages' / ident).resolve()
                source_match = ATTEMPT.fullmatch(source_path.name) if source_path is not None else None
                check(source_path is not None and source_path.parent == expected_parent
                      and source_match is not None and source_match.group(1) == stage,
                      'Replay does not come from the declared same-person/stage baseline: ' + label)
                if source_path is not None and source_path.parent == expected_parent and source_match is not None:
                    source_raw = source_path.read_bytes()
                    source_envelope = json.loads(source_raw)
                    replay_bindings[str(source_path)] = hashlib.sha256(source_raw).hexdigest()
                    check(source_envelope.get('reused_from') is None, 'Unexpected nested historical replay: ' + label)
                    verify(lambda: StageRunner.validate_saved_attempt(source_path.parent, ident, stage,
                        int(source_match.group(2)), source_envelope, require=True), 'Original replay-source guard: ' + label)
                    for suffix in ('budget', 'dispatch'):
                        guard_path = source_path.parent / f'{stage}.{suffix}{source_match.group(2)}.json'
                        if guard_path.exists():
                            replay_bindings[str(guard_path)] = hashlib.sha256(guard_path.read_bytes()).hexdigest()
            elif stage in {'believability', 'work'}:
                issues.append('Expected unchanged classifier/work receipt was newly dispatched: ' + label)
            receipt = envelope.get('receipt', {})
            request = receipt.get('request', {})
            messages = request.get('messages', [])
            expected_model = manifest.get('review_model') if stage.startswith(('life_audit', 'independent_review')) else manifest.get('model')
            signature = verify(lambda: request_signature(request, stage, label), label + ' signature')
            verify(lambda: validate_scope_request(request, documents, ident, stage, label), label + ' scope')
            if signature is not None:
                check(envelope.get('input_sha256') == digest(signature), 'Attempt stage signature mismatch: ' + label)
            verify(lambda: validate_retry_messages(documents, stage, number, request, label), label + ' retry history')
            check(receipt.get('request_sha256') == hashlib.sha256(json.dumps(request, ensure_ascii=False).encode()).hexdigest(), 'Request byte hash mismatch: ' + label)
            check(request.get('model') == receipt.get('model') == expected_model, 'Attempt model mismatch: ' + label)
            response = receipt.get('response')
            if isinstance(receipt.get('raw_response'), str):
                parsed = verify(lambda: json.loads(receipt['raw_response']), label + ' raw response')
                check(parsed == response, 'Raw/parsed response mismatch: ' + label)
            if isinstance(response, dict):
                check(receipt.get('usage') == response.get('usage', {}), 'Usage differs from provider: ' + label)
            choices = response.get('choices', []) if isinstance(response, dict) else []
            choice = choices[0] if choices and isinstance(choices[0], dict) else {}
            message = choice.get('message', {})
            if isinstance(message, dict):
                check(receipt.get('text') == message.get('content'), 'Final text differs from provider: ' + label)
            usage = receipt.get('usage', {})
            usage = usage if isinstance(usage, dict) else {}
            tokens = {k: usage.get(k) for k in ('prompt_tokens', 'completion_tokens', 'total_tokens')}
            usage_complete = all(type(v) is int and v >= 0 for v in tokens.values())
            if usage_complete:
                check(tokens['prompt_tokens'] + tokens['completion_tokens'] == tokens['total_tokens'], 'Provider token sum mismatch: ' + label)
            gate = manifest['request_policy']['context_gate']
            if gate is not None and not is_reused:
                check(isinstance(budget, dict), 'Configured new received attempt lacks budget: ' + label)
            if isinstance(budget, dict) and gate is not None:
                check(all(budget.get(k) == v for k, v in gate.items()), 'Estimator differs from frozen policy: ' + label)
            estimate = budget.get('estimated_prompt_tokens') if isinstance(budget, dict) else None
            actual = tokens['prompt_tokens']
            row = {'id': ident, 'stage': stage, 'attempt': number, 'receipt_path': str(paths[name].relative_to(run)),
                'reused_from': replay, 'is_reused': is_reused,
                'usage_accounting': 'historical_receipt_not_new_dispatch' if is_reused else 'new_received_response',
                'usage': tokens, 'usage_complete': usage_complete,
                'reported_reasoning_tokens': (usage.get('completion_tokens_details') or {}).get('reasoning_tokens'),
                'finish_reason': choice.get('finish_reason'), 'transport_errors': receipt.get('transport_errors', []),
                'elapsed_seconds': receipt.get('elapsed_seconds'), 'estimated_prompt_tokens': estimate,
                'actual_minus_estimated_prompt_tokens': actual - estimate if type(actual) is int and type(estimate) is int else None,
                'actual_context_headroom': budget['context_limit'] - request['max_tokens'] - actual if isinstance(budget, dict) and type(actual) is int else None,
                'request_sha256': receipt.get('request_sha256'), 'max_tokens': request.get('max_tokens'),
                'input_sha256': envelope.get('input_sha256')}
            history = documents.get(stage + '.json', {}).get('validation_attempts', [])
            recorded = next((h for h in history if h.get('attempt') == number), None)
            row['accepted_attempt'] = bool(recorded is not None and recorded.get('errors') == [])
            row['recorded_validation_errors'] = recorded.get('errors') if recorded else None
            try:
                parse_json(receipt['text'])
                row['received_json_status'] = 'parseable'
            except (ValueError, TypeError, KeyError) as error:
                row['received_json_status'] = 'invalid'
                row['received_json_error'] = str(error)
            attempts.append(row)
            stage_counts[stage] += 1
        # Inspect every guard, including context blocks and dispatches lacking receipts.
        seen = set()
        for name in documents:
            match = GUARD.fullmatch(name)
            if not match:
                continue
            stage, number = match.group(1), int(match.group(3))
            if (stage, number) in seen:
                continue
            seen.add((stage, number))
            receipt_name = f'{stage}.attempt{number}.json'
            budget_doc = documents.get(f'{stage}.budget{number}.json')
            dispatch_doc = documents.get(f'{stage}.dispatch{number}.json')
            failure_doc = documents.get(f'{stage}.failure{number}.json')
            if receipt_name in documents:
                if failure_doc:
                    # A persisted response may coexist with a post-save failure;
                    # the failure must bind that exact dispatch too.
                    verify(lambda: StageRunner._check_guard(failure_doc,
                        {key: documents[f'{stage}.dispatch{number}.json'][key] for key in
                         ('version', 'person_id', 'stage', 'attempt', 'input_sha256', 'messages_sha256', 'endpoint', 'request', 'request_sha256')},
                        'Received-attempt failure guard'), ident + '/' + name)
                    events.append({'id': ident, 'stage': stage, 'attempt': number, 'classification': 'exception_with_received_receipt', 'failure': failure_doc})
                continue
            verify(lambda: validate_unreceipted_guards(documents, ident, stage, number), ident + '/' + name)
            guard_request = (budget_doc or dispatch_doc or failure_doc or {}).get('request')
            if isinstance(guard_request, dict):
                verify(lambda: validate_retry_messages(documents, stage, number, guard_request, ident + '/' + name),
                       ident + '/' + name + ' retry history')
            if dispatch_doc:
                kind = 'dispatch_pending_or_uncertain' if in_progress else 'terminal_unknown_dispatch'
            elif isinstance(budget_doc, dict) and isinstance(budget_doc.get('budget'), dict) and budget_doc['budget'].get('dispatch_allowed') is False:
                kind = 'context_blocked_without_dispatch'
            elif budget_doc:
                kind = 'budget_prepared_without_dispatch'
            else:
                kind = 'failure_without_dispatch_or_budget'
            events.append({'id': ident, 'stage': stage, 'attempt': number, 'classification': kind,
                           'failure': failure_doc, 'usage_unknown': bool(dispatch_doc)})
        for name, final in documents.items():
            if not isinstance(final, dict) or 'validation_attempts' not in final or 'result' not in final:
                continue
            stage = name[:-5]
            history = final['validation_attempts']
            check(bool(history) and history[-1].get('errors') == [], 'Accepted stage lacks successful validation: ' + ident + '/' + stage)
            check([h.get('attempt') for h in history] == list(range(1, len(history) + 1)), 'Accepted stage attempt sequence mismatch: ' + ident + '/' + stage)
            if not history:
                continue
            env = documents.get(f'{stage}.attempt{history[-1]["attempt"]}.json')
            check(isinstance(env, dict), 'Accepted stage lacks receipt: ' + ident + '/' + stage)
            if env:
                check(final.get('input_sha256') == env.get('input_sha256'), 'Final/receipt input signature mismatch: ' + ident + '/' + stage)
                parsed = verify(lambda: parse_json(env['receipt']['text']), 'Accepted final JSON: ' + ident + '/' + stage)
                check(parsed == final['result'], 'Accepted result differs from received JSON: ' + ident + '/' + stage)
            accepted[(ident, stage)] = final
            exported_stages[(ident, stage)] = verify(lambda: export._stage(run, ident, stage, manifest),
                                                     'Export stage replay: ' + ident + '/' + stage)

    profile_checks = []
    for ident, profile in profiles.items():
        check(profile.get('base') == samples[ident]['base'], 'Profile changed sampled base: ' + ident)
        check(profile.get('initial_components') == samples[ident]['components']['assignments'], 'Profile changed sampled assignments: ' + ident)
        final = accepted.get((ident, 'prose'))
        normalized = verify(lambda: normalize_prose(final['result']), 'Writer normalization: ' + ident) if final else None
        check(normalized is not None, 'Profile lacks accepted Swedish writer: ' + ident)
        fidelity = bool(normalized is not None and all(profile.get(k) == value for k, value in normalized.items()))
        check(fidelity, 'Profile text/list differs from normalized receipt: ' + ident)
        check(profile.get('population_certified') is False, 'Targeted profile lacks explicit no-certification status: ' + ident)
        check(profile.get('recipe') == manifest['recipe'] and profile.get('registry_sha256') == manifest['registry_sha256'],
              'Profile recipe or registry differs from frozen run: ' + ident)
        folder = run / 'stages' / ident
        life_pair, prose_pair = exported_stages.get((ident, 'life')), exported_stages.get((ident, 'prose'))
        if life_pair is not None and prose_pair is not None:
            check(digest(life_pair[0]) == digest(profile.get('life_record')), 'Profile life differs from accepted raw result: ' + ident)
            verify(lambda: export._swedish_generation_lineage(profile, folder, manifest, life_pair[1], prose_pair[1]),
                   'Export life/writer lineage: ' + ident)
            candidates_path = folder / 'candidates.json'
            if candidates_path.exists():
                candidates = read(candidates_path)
                check(candidates.get('original') == profile.get('initial_components')
                      and candidates.get('edited') == profile.get('selected_components')
                      and candidates.get('proposal') == profile.get('editor'),
                      'Profile differs from candidates receipt: ' + ident)
                verify(lambda: export._revision_route(run, profile, candidates, manifest), 'Export revision route: ' + ident)
            else:
                issues.append('Missing component candidates: ' + ident)
            if 'work' in contract:
                if work_assets is not None:
                    verify(lambda: export._prelife_work_lineage(profile, folder, manifest, work_assets,
                                                               life_pair[1], prose_pair[1]),
                           'Export shared-work lineage: ' + ident)
                else:
                    issues.append('No validated frozen work assets: ' + ident)
        else:
            issues.append('Profile lacks export-verified life/writer stages: ' + ident)
        profile_checks.append({'id': ident, 'exact_writer_fidelity': fidelity,
                               'text_fields': len(profile.get('texts', {})), 'lists': len([k for k in LISTS if isinstance(profile.get(k), list)])})
    # Bound the observed read set; an active run is not an atomic cohort snapshot.
    for relative, expected in list(bindings.items()):
        check(hashlib.sha256((run / relative).read_bytes()).hexdigest() == expected, 'Observed file changed during audit: ' + relative)
    for path, expected in replay_bindings.items():
        check(hashlib.sha256(Path(path).read_bytes()).hexdigest() == expected,
              'Replay source changed during audit: ' + path)
    event_counts = dict(Counter(row['classification'] for row in events))
    fresh_attempts = [row for row in attempts if not row['is_reused']]
    reused_attempts = [row for row in attempts if row['is_reused']]
    def token_totals(rows):
        return {key: sum(row['usage'][key] for row in rows if type(row['usage'][key]) is int)
                for key in ('prompt_tokens', 'completion_tokens', 'total_tokens')}
    totals = token_totals(fresh_attempts)
    replay_totals = token_totals(reused_attempts)
    replay_totals.update(replayed_receipts=len(reused_attempts),
                        usage_scope='Historical recipe0.19 receipts copied for exact-request replay; not new provider calls or new cost.')
    totals.update(received_responses=len(fresh_attempts), responses_without_complete_usage=sum(not row['usage_complete'] for row in fresh_attempts),
                  reported_reasoning_tokens=sum(row['reported_reasoning_tokens'] for row in fresh_attempts if type(row['reported_reasoning_tokens']) is int),
                  recorded_transport_errors=sum(len(row['transport_errors']) for row in fresh_attempts),
                  dispatches_without_saved_receipts=sum(row.get('usage_unknown') is True for row in events),
                  terminal_unknown_dispatches=event_counts.get('terminal_unknown_dispatch', 0),
                  pending_or_uncertain_dispatches=event_counts.get('dispatch_pending_or_uncertain', 0),
                  usage_scope='New saved received responses only, excluding exact-request historical replays; omitted-response provider execution and cost are unknown, not zero.')
    return {'version': VERSION, 'audited_utc': datetime.now(timezone.utc).isoformat(),
            'run': str(run), 'in_progress': in_progress, 'invocation_finished_asserted': not in_progress,
            'integrity_checks_passed': not issues, 'integrity_issues': issues,
            'sampled_people': len(samples), 'saved_profiles': len(profiles), 'failed_people': failures,
            'development_selection': selection, 'cohort_role': manifest.get('cohort_role'),
            'selected_cohort_sha256': digest(sampled), 'selected_ids': list(samples),
            'full_pool_hash_scope': 'Declared full-pool digest only; this auditor does not regenerate the pool or prove its historical equivalence.',
            'population_certified': False,
            'writer_contract': expected_writer, 'request_representation': representation,
            'generation_contract':contract, 'source_scope_requests':scope_requests,
            'everyday_practices_enabled':practice_mode, 'practice_requests':practice_requests,
            'practice_material_limit':'Optional procedures plus explicitly fictional interaction possibilities only. Exact projection is verified; this audit does not assert uptake, source support for the fictional interaction, literary benefit or a population participation rate.',
            'frozen_source_files_checked':len(manifest.get('source_code_hashes', {})),
            'export_stage_replays_checked': sum(value is not None for value in exported_stages.values()),
            'missing_profile_ids': [i for i in samples if i not in profiles],
            'all_profiles_complete': not in_progress and len(profiles) == len(samples) and not failures and not issues,
            'stage_attempt_counts': dict(stage_counts), 'accepted_stage_counts': dict(Counter(k[1] for k in accepted)),
            'usage': totals, 'replayed_usage': replay_totals,
            'all_preserved_receipt_tokens': token_totals(attempts),
            'new_stage_attempt_counts': dict(Counter(row['stage'] for row in fresh_attempts)),
            'replayed_stage_attempt_counts': dict(Counter(row['stage'] for row in reused_attempts)),
            'replayed_source_sha256': replay_bindings,
            'attempts': attempts, 'operational_events': events, 'operational_event_counts': event_counts,
            'invocation_journals': invocation_journals,
            'append_only_failure_events': failure_events,
            'failure_event_accounting': {'events_preserved': len(failure_events),
                'distinct_people': len({row['event']['id'] for row in failure_events}),
                'duplicates_preserved': True, 'events_are_not_additional_provider_responses': True},
            'profile_fidelity': profile_checks,
            'all_observed_prompt_estimates_match': bool(fresh_attempts) and all(r['actual_minus_estimated_prompt_tokens'] == 0 for r in fresh_attempts),
            'source_sha256': bindings, 'audit_code_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'limits': ['Execution, declared source contracts and exact text/list fidelity only; no literary, semantic factual or population acceptance.',
                       'This is an explicitly selected development cohort. Its success/failure frequencies are not population or representative validation estimates.',
                       'The full source pool is not regenerated; its declared digest is checked for presence, while selected count/order/IDs and selected-row digest are verified against saved inputs.',
                       'Final mode must be invoked after the generating process terminates; final ledgers are checked but this script does not control that process.',
                       'In-progress reads bind observed files only; new files may appear later.',
                       'Optional invocation journals are historical observations, not new responses or authority to erase failure events. All append-only failure rows remain present, including repeat resume errors.',
                       'One durable stage dispatch can contain up to three transport attempts. Provider execution/cost of missing responses remains unknown.',
                       'Top-level usage counts only new saved responses; replayed_usage records historical receipt tokens separately. No monetary price is assumed. Internal reasoning is not rendered.']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--in-progress', action='store_true')
    args = parser.parse_args()
    output = args.output or args.run / ('execution_audit_in_progress.json' if args.in_progress else 'execution_audit.json')
    result = audit(args.run, in_progress=args.in_progress)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: result[k] for k in ('integrity_checks_passed', 'sampled_people', 'saved_profiles', 'usage', 'operational_event_counts')}))
    if result['integrity_issues']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
