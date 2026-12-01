"""Bounded fresh-note versus continuous-account experiment; offline by default.

Two stages per arm/person, one response attempt per stage. Historical receipts
are provenance, never new usage. An uncertain dispatch or orphan receipt is
terminal; an accepted life can feed its pending writer without regeneration.
"""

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
from datetime import datetime, timezone
from threading import Event, Lock

ROOT = Path(__file__).resolve().parents[3]
from inference_client import GroundedClient
from rich_pipeline import RECIPE as PRODUCTION_RECIPE, StageRunner, digest, source_code_hashes, write_fixed_json, write_json
from rich_request_representation import VERSION as REQUEST_REPRESENTATION_VERSION, payload_text
from rich_styleguide import STYLE, contract, system_prompt
from rich_writer_interface import normalize_prose, validate_writer_output
from experiments.archive.rich_life_account import ARMS, VERSION as MATERIAL_VERSION, assemble_life, life_payload, life_system, validate_result, writer_payload
from continuous_life_cores import build_cases
from writer_brief_run import accepted_stage, copy_fixed, read_json, require, sha

RECIPE = 'rich-swedish-continuous-life-diagnostic-1.0'
MODEL = 'nvidia/google/gemma-4-31b-it'
MAX_TOKENS, TEMPERATURE, CONTEXT_LIMIT = 8192, 0.7, 32768
IDS = ('6ae817a8c3c32d8710723db306e19254', 'b5aff478f73fa113f523f4fd1abc0d88',
       'efb5ebbcacb7983850909e61fd81a7e4', '19a83db5769a9e637dd6ada04fcb4f97')
BASELINE = ROOT / 'artifacts/rich/gemma_notes_work_v1_replay8'
PLAN = Path(__file__).with_name('NEXT_CONTINUOUS_LIFE_ACCOUNT_EXPERIMENT.md')
HELPERS = ('continuous_life_cores.py', 'writer_brief_run.py', 'writer_demonstration_run.py')
SCOPE = 'Research-only two-stage diagnostic, not an accepted production pipeline or canonical export.'
USAGE_KEYS = ('responses', 'prompt_tokens', 'completion_tokens', 'total_tokens',
              'responses_without_complete_usage', 'recorded_transport_errors')


def prompts():
    return {arm: {'life': life_system(arm), 'prose': system_prompt(STYLE)} for arm in ARMS}


def messages_for(system, payload):
    return [{'role': 'system', 'content': system},
            {'role': 'user', 'content': payload_text(payload)}]


def stage_input(case, arm, stage, life=None):
    assignments = case['source_profile']['selected_components']
    if stage == 'life':
        return life_payload(case['row'], assignments, case['anchors'], case['core'],
                            established_work=case['established_work']), None
    require(stage == 'prose' and life is not None, 'Writer requires its accepted life')
    return writer_payload(case['row'], assignments, life, case['anchors'], arm,
                          narrative_seed=case['anchors']['variant_seed'],
                          established_work=case['established_work'], entrypoint=case['source_profile']['entrypoint_plan'])


def validate_life(raw, case, arm):
    return validate_result(raw, case['row'], case['source_profile']['selected_components'], case['core'], arm,
                           established_work=case['established_work'])


def assemble(raw, case, arm):
    return assemble_life(case['core'], raw, arm)


def counter_config():
    from gemma_token_budget import asset_hashes
    return {'helper': 'gemma_token_budget.py', 'asset_hashes': asset_hashes(),
            'interpretation': 'Locally calibrated estimate with reserved headroom; actual provider token counts remain separate.'}


def estimate_budget(messages):
    from gemma_token_budget import estimate_budget as local_estimate
    estimate_row = local_estimate(messages, max_tokens=MAX_TOKENS, context_limit=CONTEXT_LIMIT)
    require(type(estimate_row.get('estimated_prompt_tokens')) is int and estimate_row['estimated_prompt_tokens'] > 0,
            'Token gate must provide a positive calibrated prompt estimate')
    return {**estimate_row, 'output_allowance': MAX_TOKENS, 'context_limit': CONTEXT_LIMIT,
            'passes': estimate_row['dispatch_allowed']}


def arm_manifest(parent, arm):
    return {'recipe': RECIPE, 'production_recipe': parent['production_recipe'], 'arm': arm,
            'model': MODEL, 'n': len(IDS), 'expected_n': len(IDS), 'stage_scope': 'life_and_writer',
            'writer_style': STYLE, 'writer_contract': contract(STYLE, integrated=True),
            'material_version': MATERIAL_VERSION, 'source_code_hashes': parent['source_code_hashes'],
            'max_tokens': MAX_TOKENS, 'temperature': TEMPERATURE, 'max_attempts': 1,
            'population_certified': False, 'export_scope': SCOPE,
            'cases_sha256': parent['cases_sha256'], 'baseline_run': parent['baseline_run']}


def prepare(output, baseline=BASELINE):
    output, baseline = Path(output).resolve(), Path(baseline).resolve()
    require(output != baseline and baseline not in output.parents, 'Use a separate research directory')
    require(tuple(ARMS) == ('notes', 'account'), 'Unexpected experiment arms')
    require(PLAN.exists(), 'Predeclared plan required before freezing')
    cases = build_cases(baseline)
    require([c['id'] for c in cases] == list(IDS), 'The four predeclared people must remain in order')
    require(not any(r['status'] == 'unresolved_requires_root_review' for c in cases
                    for r in c['reconciliation']['reviewed_preservations_and_open_issues']), 'Shared core still has unresolved review items')
    source_hashes = {}
    for case in cases:
        for relative, expected in case['source_hashes'].items():
            require(relative not in source_hashes or source_hashes[relative] == expected, 'Conflicting source bindings')
            source_hashes[relative] = expected
    source_code_hashes.cache_clear()
    helpers = (*HELPERS, 'gemma_token_budget.py')
    life_inputs = {arm: {c['id']: stage_input(c, arm, 'life')[0] for c in cases} for arm in ARMS}
    require(life_inputs['notes'] == life_inputs['account'], 'The life arms must share their full factual payload')
    preflight = [{'arm': arm, 'id': IDS[0], 'stage': stage} for arm in ARMS for stage in ('life', 'prose')]
    parent = {'recipe': RECIPE, 'production_recipe': PRODUCTION_RECIPE, 'model': MODEL,
              'arms': list(ARMS), 'cohort_ids': list(IDS), 'n': 4, 'planned_response_n': 16,
              'stage_scope': 'life_and_writer', 'baseline_run': str(baseline), 'max_tokens': MAX_TOKENS,
              'temperature': TEMPERATURE, 'max_attempts': 1, 'known_context_limit': CONTEXT_LIMIT,
              'max_workers': 2, 'preflight_sequence': preflight,
              'submission_order': [{'arm': arm, 'id': ident, 'stage': stage} for ident in IDS for arm in ARMS for stage in ('life', 'prose')],
              'source_code_hashes': archive_source_hashes(source_code_hashes()),
              'production_source_code_hashes': source_code_hashes(),
              'request_representation': REQUEST_REPRESENTATION_VERSION, 'source_input_hashes': source_hashes,
              'runner_sha256': sha(Path(__file__)), 'helper_hashes': {n: sha(Path(__file__).with_name(n)) for n in helpers},
              'plan_sha256': sha(PLAN), 'cases_sha256': digest(cases), 'life_inputs_sha256': digest(life_inputs),
              'prompts_sha256': digest(prompts()), 'token_counter': counter_config(),
              'export_scope': SCOPE, 'population_certified': False,
              'comparison_scope': 'New life material differs by arm; fixed facts/core/work/anchor decisions are shared. Writer user messages are not byte-identical.',
              'policy': 'One response attempt per stage; no format/quality repairs, judges, new work or other upstream calls. Orphan responses and uncertain dispatches are terminal. Transport retries remain visible; missing receipts have unknown usage.'}
    output.mkdir(parents=True, exist_ok=True)
    for name, value in (('manifest.json', parent), ('cases.json', cases), ('prompts.json', prompts()),
                        ('life_inputs.json', life_inputs), ('reconciliation.json', {c['id']: c['reconciliation'] for c in cases})):
        write_fixed_json(output / name, value)
    for arm in ARMS:
        write_fixed_json(output / 'arms' / arm / 'manifest.json', arm_manifest(parent, arm))
    for relative, expected in source_hashes.items():
        copy_fixed(baseline / relative, output / 'source_snapshot' / relative, expected)
    code = {**parent['source_code_hashes'], str(Path(__file__).relative_to(ROOT)): parent['runner_sha256'],
            str(PLAN.relative_to(ROOT)): parent['plan_sha256']}
    for name, expected in parent['helper_hashes'].items():
        code[str(Path(__file__).with_name(name).relative_to(ROOT))] = expected
    for relative, expected in code.items():
        copy_fixed(ROOT / relative, output / 'code_snapshot' / relative, expected)
    # Tokenizer/configuration assets are independently frozen by the counter.
    for relative, expected in parent['token_counter']['asset_hashes'].items():
        copy_fixed(ROOT / relative, output / 'code_snapshot' / relative, expected)
    offline = [{'arm': arm, 'id': c['id'], 'stage': 'life',
                **estimate_budget(messages_for(prompts()[arm]['life'], life_inputs[arm][c['id']]))}
               for c in cases for arm in ARMS]
    write_fixed_json(output / 'offline_context.json', {'requests': offline, 'all_life_requests_pass': all(r['passes'] for r in offline),
        'limit': 'Writer requests cannot be constructed until their own life response exists; every one is gated before dispatch.'})
    write_outputs(output, cases, {}, {})
    print(json.dumps({'prepared': 4, 'arms': list(ARMS), 'planned_responses': 16, 'inference_calls': 0,
                      'all_life_context_gates_pass': all(r['passes'] for r in offline)}))


def frozen_inputs(output):
    output = Path(output)
    parent, cases = read_json(output / 'manifest.json'), read_json(output / 'cases.json')
    source_code_hashes.cache_clear()
    require(parent['recipe'] == RECIPE and parent['production_recipe'] == PRODUCTION_RECIPE and parent['model'] == MODEL, 'Frozen recipe changed')
    require(parent['arms'] == list(ARMS) and parent['cohort_ids'] == list(IDS) and [c['id'] for c in cases] == list(IDS), 'Frozen cohort/arms changed')
    require(parent['max_tokens'] == MAX_TOKENS and parent['temperature'] == TEMPERATURE and parent['max_attempts'] == 1 and parent['planned_response_n'] == 16, 'Frozen inference settings changed')
    require(parent['known_context_limit'] == CONTEXT_LIMIT and parent['max_workers'] == 2, 'Frozen context/concurrency policy changed')
    require(parent['preflight_sequence'] == [{'arm': a, 'id': IDS[0], 'stage': s} for a in ARMS for s in ('life', 'prose')], 'Preflight changed')
    require(parent['submission_order'] == [{'arm': a, 'id': i, 'stage': s} for i in IDS for a in ARMS for s in ('life', 'prose')], 'Submission order changed')
    require(digest(cases) == parent['cases_sha256'], 'Frozen cases changed')
    require(archive_source_hashes(source_code_hashes()) == parent['source_code_hashes'], 'Frozen production/archive code changed')
    require(source_code_hashes() == parent['production_source_code_hashes'], 'Frozen production code changed')
    require(parent['request_representation'] == REQUEST_REPRESENTATION_VERSION, 'Frozen request representation changed')
    require(sha(Path(__file__)) == parent['runner_sha256'] and sha(PLAN) == parent['plan_sha256'], 'Frozen runner or plan changed')
    require(read_json(output / 'prompts.json') == prompts() and digest(prompts()) == parent['prompts_sha256'], 'Frozen prompts changed')
    require(counter_config() == parent['token_counter'], 'Frozen tokenizer configuration changed')
    code = {**parent['source_code_hashes'], str(Path(__file__).relative_to(ROOT)): parent['runner_sha256'], str(PLAN.relative_to(ROOT)): parent['plan_sha256']}
    for name, expected in parent['helper_hashes'].items():
        helper = Path(__file__).with_name(name)
        require(sha(helper) == expected, 'Frozen helper changed: ' + name)
        code[str(helper.relative_to(ROOT))] = expected
    for relative, expected in code.items():
        require(sha(output / 'code_snapshot' / relative) == expected, 'Code snapshot changed: ' + relative)
    for relative, expected in parent['token_counter']['asset_hashes'].items():
        require(sha(output / 'code_snapshot' / relative) == expected, 'Tokenizer snapshot changed')
    for relative, expected in parent['source_input_hashes'].items():
        require(sha(output / 'source_snapshot' / relative) == expected, 'Historical snapshot changed: ' + relative)
    require(build_cases(output / 'source_snapshot') == cases, 'Rebuilt fixed cores differ from frozen cases')
    require(read_json(output / 'reconciliation.json') == {c['id']: c['reconciliation'] for c in cases}, 'Reconciliation changed')
    expected_inputs = {a: {c['id']: stage_input(c, a, 'life')[0] for c in cases} for a in ARMS}
    require(read_json(output / 'life_inputs.json') == expected_inputs and digest(expected_inputs) == parent['life_inputs_sha256'], 'Frozen life inputs changed')
    for arm in ARMS:
        require(read_json(output / 'arms' / arm / 'manifest.json') == arm_manifest(parent, arm), 'Arm manifest changed')
    return parent, cases


def verify_receipt(case, arm, stage, run, parent, life=None):
    payload, _ = stage_input(case, arm, stage, life)
    saved, receipt = accepted_stage(run, case['id'], stage)
    messages = messages_for(prompts()[arm][stage], payload)
    request = {'model': MODEL, 'messages': messages, 'temperature': TEMPERATURE, 'max_tokens': MAX_TOKENS, 'stream': False}
    require(receipt['request'] == request and receipt['model'] == MODEL, 'Actual request differs from frozen inputs')
    require(json.loads(receipt['raw_response']) == receipt['response'] and
            receipt['response']['choices'][0]['message']['content'] == receipt['text'] and
            receipt['response']['usage'] == receipt['usage'], 'Receipt response/text/usage disagree')
    require(saved['validation_attempts'] == [{'attempt': 1, 'errors': []}], 'Expected one successful response attempt')
    require(receipt['response']['choices'][0]['finish_reason'] == 'stop', 'Expected a complete stop response')
    signature = {'recipe': parent['production_recipe'], 'model': MODEL, 'system': prompts()[arm][stage],
                 'payload': payload, 'temperature': TEMPERATURE, 'max_tokens': MAX_TOKENS, 'max_attempts': 1,
                 'request_representation': parent['request_representation'],
                 'code_sha256': digest(parent['production_source_code_hashes'])}
    folder = run / 'stages' / case['id']
    envelope = read_json(folder / (stage + '.attempt1.json'))
    require(saved['input_sha256'] == envelope['input_sha256'] == digest(signature), 'Stage signature differs')
    require(envelope['messages_sha256'] == digest(messages) and 'reused_from' not in envelope, 'Receipt is not this fresh request')
    require(read_json(folder / (stage + '.payload.json')) == payload, 'Archived request payload differs')
    dispatch = read_json(folder / (stage + '.dispatch.json'))
    require(all(dispatch.get(k) == v for k, v in {'arm': arm, 'id': case['id'], 'stage': stage,
                'payload_sha256': digest(payload), 'messages_sha256': digest(messages)}.items()) and
            isinstance(dispatch.get('dispatched_utc'), str), 'Dispatch identity differs')
    require(read_json(folder / (stage + '.context.json')) == estimate_budget(messages), 'Archived context gate differs')
    errors = validate_life(saved['result'], case, arm) if stage == 'life' else validate_writer_output(saved['result'])
    require(not errors, 'Archived result no longer validates: ' + str(errors))
    return saved['result'], receipt


def profile_for(case, arm, life, raw, metadata, output):
    profile = copy.deepcopy(case['source_profile'])
    # Archived life assessments describe the old material; never carry them over
    # as if the newly generated life had received those checks or model calls.
    for key in ('life_audit', 'life_field_diagnostics', 'family_diagnostics'):
        profile.pop(key, None)
    profile.update(normalize_prose(raw))
    profile.update(recipe=RECIPE, experiment_arm=arm, life_record=life,
                   narrative_selection={'anchors': case['anchors'], 'passages': metadata}, entrypoint_plan=case['entrypoint'],
                   writer_style=STYLE, writer_contract=contract(STYLE, integrated=True),
                   stage_scope='life_and_writer', assessment_status='unreviewed', population_certified=False,
                   export_scope=SCOPE, generation_contract={'research_recipe': RECIPE, 'material_version': MATERIAL_VERSION, 'arm': arm},
                   stage_lineage={'fixed_source_profile_sha256': digest(case['source_profile']),
                                  'shared_core_sha256': digest(case['core']),
                                  'upstream_assessments': 'Archived component selection/classifier/editor only; no new assessment calls.',
                                  'life_and_writer': str(output / 'arms' / arm)})
    return profile


def recover(output, parent, cases):
    completed, failures = {}, {}
    for arm in ARMS:
        run = output / 'arms' / arm
        old = read_json(run / 'failures.json') if (run / 'failures.json').exists() else []
        require(len({f['id'] for f in old}) == len(old) and {f['id'] for f in old} <= set(IDS), 'Invalid failure ledger')
        failures.update({(arm, f['id']): f for f in old})
        for case in cases:
            key, folder = (arm, case['id']), run / 'stages' / case['id']
            life = None
            for stage in ('life', 'prose'):
                receipts = list(folder.glob(stage + '.attempt*.json'))
                require(len(receipts) <= 1, 'Unexpected extra attempt')
                if (folder / (stage + '.json')).exists():
                    require(stage == 'life' or life is not None, 'Writer lacks its accepted life')
                    raw, _ = verify_receipt(case, arm, stage, run, parent, life)
                    if stage == 'life':
                        life = assemble(raw, case, arm)
                        write_fixed_json(folder / 'life_record.json', life)
                    else:
                        require(key not in failures, 'Completed writer conflicts with terminal failure')
                        payload, metadata = stage_input(case, arm, 'prose', life)
                        write_fixed_json(folder / 'passage_metadata.json', metadata)
                        profile = profile_for(case, arm, life, raw, metadata, output)
                        write_fixed_json(run / 'profiles' / (case['id'] + '.json'), profile)
                        completed[key] = profile
                else:
                    require(stage != 'life' or not (folder / 'prose.json').exists(), 'Writer lacks accepted life')
                    if key not in failures and (receipts or (folder / (stage + '.dispatch.json')).exists()):
                        failures[key] = {'id': case['id'], 'arm': arm, 'stage': stage,
                            'error': 'Interrupted received response or uncertain dispatch lacks an accepted stage; terminal, never requeried.',
                            'received_response': bool(receipts), 'dispatched': (folder / (stage + '.dispatch.json')).exists()}
                    break
            require(key in completed or not (run / 'profiles' / (case['id'] + '.json')).exists(), 'Profile lacks accepted writer')
    return completed, failures


def context_rows(output, cases):
    rows = []
    for case in cases:
        for arm in ARMS:
            for stage in ('life', 'prose'):
                folder = output / 'arms' / arm / 'stages' / case['id']
                row = {'id': case['id'], 'arm': arm, 'stage': stage, 'accepted': (folder / (stage + '.json')).exists()}
                if (folder / (stage + '.context.json')).exists():
                    row['offline_gate'] = read_json(folder / (stage + '.context.json'))
                path = folder / (stage + '.attempt1.json')
                if path.exists():
                    receipt = read_json(path)['receipt']
                    n = (receipt.get('usage') or {}).get('prompt_tokens')
                    row.update(receipt_sha256=sha(path), actual_prompt_tokens=n,
                               actual_headroom=CONTEXT_LIMIT - MAX_TOKENS - n if type(n) is int else None,
                               finish_reason=(receipt.get('response') or {}).get('choices', [{}])[0].get('finish_reason'))
                rows.append(row)
    first = [r for r in rows if r['id'] == IDS[0]]
    passed = len(first) == 4 and all(r['accepted'] and r.get('finish_reason') == 'stop' and type(r.get('actual_headroom')) is int and r['actual_headroom'] >= 0 for r in first)
    return {'preflight_passed': passed, 'requests': rows, 'known_context_limit': CONTEXT_LIMIT,
            'output_allowance': MAX_TOKENS, 'limit': 'Offline bounds are calibrated estimates; actual provider counts are preserved separately.'}


def write_outputs(output, cases, completed, failures):
    totals = dict.fromkeys(USAGE_KEYS, 0)
    for arm in ARMS:
        run = output / 'arms' / arm
        profiles = [completed[(arm, c['id'])] for c in cases if (arm, c['id']) in completed]
        failed = [failures[(arm, c['id'])] for c in cases if (arm, c['id']) in failures]
        (run / 'profiles.jsonl').write_text(''.join(json.dumps(p, ensure_ascii=False) + '\n' for p in profiles))
        write_json(run / 'failures.json', failed)
        stages = {}
        for stage in ('life', 'prose'):
            usage = dict.fromkeys(USAGE_KEYS, 0)
            for path in sorted((run / 'stages').glob('*/' + stage + '.attempt*.json')):
                receipt = read_json(path)['receipt']
                usage['responses'] += 1
                values = receipt.get('usage') or {}
                usage['responses_without_complete_usage'] += not all(type(values.get(k)) is int for k in ('prompt_tokens', 'completion_tokens', 'total_tokens'))
                usage['recorded_transport_errors'] += len(receipt.get('transport_errors', []))
                for k in ('prompt_tokens', 'completion_tokens', 'total_tokens'):
                    if type(values.get(k)) is int:
                        usage[k] += values[k]
            stages[stage] = usage
            for k in USAGE_KEYS:
                totals[k] += usage[k]
        write_json(run / 'summary.json', {'arm': arm, 'expected_n': 4, 'fully_completed_n': len(profiles),
            'failures': failed, 'pending_ids': [c['id'] for c in cases if (arm, c['id']) not in completed and (arm, c['id']) not in failures], 'new_usage_by_stage': stages})
    write_json(output / 'context_budget.json', context_rows(output, cases))
    write_json(output / 'summary.json', {'planned_response_n': 16, 'completed_cells': len(completed), 'failed_cells': len(failures),
        'pending_cells': 8 - len(completed) - len(failures), 'new_usage': totals,
        'unknown_dispatches': sum(f.get('dispatched') is True and f.get('received_response') is False for f in failures.values()),
        'scope': 'New received life and writer responses only. Historical snapshots excluded; usage without a received receipt is unknown.'})


def infer(output, key_file=None, workers=2, preflight_only=False):
    require(type(workers) is int and 1 <= workers <= 2, 'Use one or two workers')
    output = Path(output).resolve()
    parent, cases = frozen_inputs(output)
    completed, failures = recover(output, parent, cases)
    write_outputs(output, cases, completed, failures)
    require(not (output / 'protocol_stop.json').exists(), 'Protocol stopped; retain this run and redeclare before more inference')
    if not preflight_only:
        require(context_rows(output, cases)['preflight_passed'], 'Complete and inspect the four Martin --preflight-only stages before the remaining batch')
    selected = [(a, cases[0]) for a in ARMS] if preflight_only else [(a, c) for c in cases for a in ARMS]
    pending = [(a, c) for a, c in selected if (a, c['id']) not in completed and (a, c['id']) not in failures]
    client = GroundedClient(MODEL, key_file=key_file, timeout=240) if pending else None
    stop, lock = Event(), Lock()

    def protocol_stop(reason, arm, case, stage):
        stop.set()
        with lock:
            if not (output / 'protocol_stop.json').exists():
                write_fixed_json(output / 'protocol_stop.json', {'arm': arm, 'id': case['id'], 'stage': stage,
                    'reason': reason, 'utc': datetime.now(timezone.utc).isoformat(),
                    'scope': 'No later stages dispatch; requests already in flight may finish and remain archived.'})

    def one(arm, case):
        run, folder = output / 'arms' / arm, output / 'arms' / arm / 'stages' / case['id']
        life = None
        for stage in ('life', 'prose'):
            if stop.is_set():
                return None
            payload, metadata = stage_input(case, arm, stage, life)
            write_fixed_json(folder / (stage + '.payload.json'), payload)
            if stage == 'prose':
                write_fixed_json(folder / 'passage_metadata.json', metadata)
            if not (folder / (stage + '.json')).exists():
                gate = estimate_budget(messages_for(prompts()[arm][stage], payload))
                write_fixed_json(folder / (stage + '.context.json'), gate)
                if not gate['passes']:
                    protocol_stop('Offline calibrated context gate rejected request before dispatch', arm, case, stage)
                    raise ValueError('Context gate failed; request was not submitted')
                # Recheck immediately before the durable marker and API call.
                if stop.is_set():
                    return None
                write_fixed_json(folder / (stage + '.dispatch.json'), {'arm': arm, 'id': case['id'], 'stage': stage,
                    'payload_sha256': digest(payload), 'messages_sha256': digest(messages_for(prompts()[arm][stage], payload)),
                    'dispatched_utc': datetime.now(timezone.utc).isoformat(), 'policy': 'Missing accepted receipt after this marker is terminal with unknown completion/usage.'})
                try:
                    StageRunner(run, client).run(case['id'], stage, prompts()[arm][stage], payload,
                        (lambda raw: validate_life(raw, case, arm)) if stage == 'life' else validate_writer_output,
                        temperature=TEMPERATURE, max_tokens=MAX_TOKENS, max_attempts=1)
                except Exception as error:
                    path = folder / (stage + '.attempt1.json')
                    receipt = read_json(path)['receipt'] if path.exists() else {}
                    finish = (receipt.get('response') or {}).get('choices', [{}])[0].get('finish_reason')
                    if preflight_only or finish not in ('stop', None) or any(term in str(error).lower() for term in ('context', 'maximum token', 'max_tokens')):
                        protocol_stop(str(error), arm, case, stage)
                    raise
            raw, receipt = verify_receipt(case, arm, stage, run, parent, life)
            n = (receipt.get('usage') or {}).get('prompt_tokens')
            if type(n) is not int or n <= 0 or n + MAX_TOKENS > CONTEXT_LIMIT:
                protocol_stop('Missing or over-window actual provider prompt count', arm, case, stage)
                raise ValueError('Actual context verification failed')
            if stage == 'life':
                life = assemble(raw, case, arm)
                write_fixed_json(folder / 'life_record.json', life)
            else:
                profile = profile_for(case, arm, life, raw, metadata, output)
                write_fixed_json(run / 'profiles' / (case['id'] + '.json'), profile)
                return profile

    def record(arm, case, result=None, error=None):
        if error is None and result is not None:
            completed[(arm, case['id'])] = result
        elif error is not None:
            folder = output / 'arms' / arm / 'stages' / case['id']
            stage = 'prose' if (folder / 'prose.payload.json').exists() else 'life'
            failure = {'arm': arm, 'id': case['id'], 'stage': stage, 'error': str(error),
                       'received_response': (folder / (stage + '.attempt1.json')).exists(),
                       'dispatched': (folder / (stage + '.dispatch.json')).exists()}
            failures[(arm, case['id'])] = failure
            with (output / 'failure_events.jsonl').open('a') as log:
                log.write(json.dumps(failure, ensure_ascii=False) + '\n')
        write_outputs(output, cases, completed, failures)
        print(json.dumps({'arm': arm, 'id': case['id'], 'completed_cells': len(completed), 'failed_cells': len(failures), 'protocol_stopped': stop.is_set()}), flush=True)

    if preflight_only:
        for arm, case in pending:
            if stop.is_set() or any((a, IDS[0]) in failures for a in ARMS):
                break
            try:
                record(arm, case, result=one(arm, case))
            except Exception as error:
                protocol_stop(str(error), arm, case, 'preflight')
                record(arm, case, error=error)
                break
    else:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = {pool.submit(one, arm, case): (arm, case) for arm, case in pending}
            for future in as_completed(futures):
                arm, case = futures[future]
                try:
                    record(arm, case, result=future.result())
                except Exception as error:
                    record(arm, case, error=error)
    if failures or (output / 'protocol_stop.json').exists():
        raise SystemExit(1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--baseline', type=Path, default=BASELINE)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--prepare', action='store_true')
    modes.add_argument('--infer', action='store_true')
    parser.add_argument('--preflight-only', action='store_true')
    parser.add_argument('--key-file')
    parser.add_argument('--workers', type=int, default=2)
    args = parser.parse_args()
    if args.preflight_only and not args.infer:
        parser.error('--preflight-only requires --infer')
    if args.infer:
        infer(args.output, args.key_file, args.workers, args.preflight_only)
    else:
        prepare(args.output, args.baseline)
