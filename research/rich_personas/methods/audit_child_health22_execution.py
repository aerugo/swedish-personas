"""Bounded, read-only audit of the completed six-person child-health run.

Only execution_verification.json is written. No inference or prose assessment.
"""
import ast
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
from rich_pipeline import StageRunner, digest, sample_rich
from rich_export import load_run
from rich_child_health import COMPONENT_ID
from rich_context import project_components
from rich_styleguide import SYSTEM
from rich_writer_interface import FIELD_MAP, LIST_MAP


def audit(run):
    run = Path(run).resolve()
    bindings, issues, checks = {}, [], {}

    def read(path):
        path = Path(path)
        raw = path.read_bytes()
        bindings[str(path.relative_to(ROOT))] = hashlib.sha256(raw).hexdigest()
        return json.loads(raw)

    def check(name, condition):
        checks[name] = bool(condition)
        if not condition:
            issues.append(name)

    manifest, sampled, registry, summary, failures, selection, before = [read(run / name) for name in
        ('manifest.json', 'sampled.json', 'registry.json', 'summary.json', 'failures.json',
         'selection_receipt.json', 'preinference_verification.json')]
    plan_hash = hashlib.sha256((run / 'declared_plan.md').read_bytes()).hexdigest()
    bindings[str((run / 'declared_plan.md').relative_to(ROOT))] = plan_hash
    check('declared_plan_hash', plan_hash == before['plan_sha256'])
    check('exact_model_and_fresh_mode', manifest['model'] == 'nvidia/google/gemma-4-31b-it'
          and manifest['recipe'] == 'rich-swedish-development-0.22'
          and manifest['fresh_inference'] is True and manifest['reuse_run'] is None)
    for field, directory in [('source_code_hashes', 'code_snapshot'), ('source_input_hashes', 'source_inputs')]:
        for relative, expected in manifest[field].items():
            path = run / directory / relative
            actual = hashlib.sha256(path.read_bytes()).hexdigest()
            bindings[str(path.relative_to(ROOT))] = actual
            check(directory + ':' + relative, actual == expected)
            check('current:' + relative, hashlib.sha256((ROOT / relative).read_bytes()).hexdigest() == expected)
    pool, reconstructed_registry = sample_rich(300, 2026112932)
    chosen = [r for r in pool if r['base']['age'] in (11, 13, 15)][:6]
    check('full_pool_digest', digest(pool) == selection['full_pool_sha256'] == manifest['development_selection']['full_pool_sha256'])
    check('first_six_age_rule_exact', chosen == sampled and [r['index'] for r in chosen] == selection['indices'])
    # Registry builders retain some tuples; frozen JSON represents these as
    # arrays. Compare their actual canonical JSON, as the production digest does.
    check('registry_reconstruction', digest(reconstructed_registry) == digest(registry))
    ids = [r['id'] for r in sampled]
    check('declared_order', ids == manifest['development_selection']['selected_ids'] == [r['id'] for r in selection['selected']])
    prior_ids = set()
    prior_files = 0
    for path in (ROOT / 'artifacts/rich').rglob('profiles.jsonl'):
        if run in path.parents:
            continue
        prior_files += 1
        for line in path.read_text().splitlines():
            if line.strip():
                prior_ids.add(json.loads(line)['id'])
    check('no_prior_completed_profile_ids', not (set(ids) & prior_ids))
    # Production loader replays every stage signature/retry and checks fixed
    # records, complete cohort, source assets, request guards and raw prose.
    bundle = load_run(run)
    profiles = bundle['profiles']
    profile_index = run / 'profiles.jsonl'
    bindings[str(profile_index.relative_to(ROOT))] = hashlib.sha256(profile_index.read_bytes()).hexdigest()
    check('complete_six_and_no_terminal_failure', len(profiles) == 6 and failures == []
          and summary['generated_n'] == summary['expected_n'] == 6 and summary['all_people_accounted_for'])
    attempts, child_rows = [], []
    totals = Counter()
    stage_counts = Counter()
    endings = Counter()
    validation_errors = []
    for path in sorted((run / 'stages').glob('*/*.attempt*.json')):
        match = re.fullmatch(r'(.+)\.attempt(\d+)\.json', path.name)
        stage, number, ident = match[1], int(match[2]), path.parent.name
        envelope = read(path)
        receipt = envelope['receipt']
        request = receipt['request']
        budget = StageRunner.validate_saved_attempt(path.parent, ident, stage, number, envelope, require=True)
        check('fresh_receipt:' + str(path.relative_to(run)), 'reused_from' not in envelope)
        check('provider_receipt:' + str(path.relative_to(run)), json.loads(receipt['raw_response']) == receipt['response']
              and receipt['usage'] == receipt['response']['usage']
              and receipt['text'] == receipt['response']['choices'][0]['message']['content'])
        check('authorized_model_endpoint:' + str(path.relative_to(run)), receipt['model'] == request['model'] == manifest['model']
              and receipt['endpoint'] == 'https://inference-api.nvidia.com/v1')
        expected_settings = {'believability': (0, 32), 'life': (.7, 8192), 'prose': (.7, 8192), 'work': (.7, 3000)}
        check('settings:' + str(path.relative_to(run)), stage in expected_settings
              and (request['temperature'], request['max_tokens']) == expected_settings.get(stage)
              and 'chat_template_kwargs' not in request and 'reasoning_effort' not in request)
        if stage == 'prose':
            check('preferred_v1_system:' + ident, request['messages'][0]['content'] == SYSTEM)
        check('unchanged_budget:' + str(path.relative_to(run)), budget['dispatch_allowed'] is True
              and budget['max_tokens'] == request['max_tokens']
              and budget['messages_truncated'] is False and budget['output_allowance_reduced'] is False)
        usage = receipt['usage']
        check('token_sum:' + str(path.relative_to(run)), usage['prompt_tokens'] + usage['completion_tokens'] == usage['total_tokens'])
        totals.update({k: usage[k] for k in ('prompt_tokens', 'completion_tokens', 'total_tokens')})
        final = read(path.parent / (stage + '.json'))
        errors = next(a['errors'] for a in final['validation_attempts'] if a['attempt'] == number)
        if errors:
            validation_errors.append({'id': ident, 'stage': stage, 'attempt': number, 'errors': errors})
        finish = receipt['response']['choices'][0]['finish_reason']
        endings[finish] += 1
        stage_counts[stage] += 1
        attempts.append({'id': ident, 'stage': stage, 'attempt': number, 'accepted': not errors,
            'request_sha256': receipt['request_sha256'], 'usage': usage,
            'max_tokens': request['max_tokens'], 'finish_reason': finish,
            'estimated_prompt_tokens': budget['estimated_prompt_tokens'],
            'actual_minus_estimate': usage['prompt_tokens'] - budget['estimated_prompt_tokens'],
            'actual_full_allowance_headroom': budget['context_limit'] - request['max_tokens'] - usage['prompt_tokens'],
            'elapsed_seconds': receipt['elapsed_seconds'], 'transport_errors': receipt['transport_errors']})
    dispatches = list((run / 'stages').glob('*/*.dispatch*.json'))
    unknown = [str(p.relative_to(run)) for p in dispatches
               if not p.with_name(p.name.replace('.dispatch', '.attempt')).exists()]
    blocks = [str(p.relative_to(run)) for p in (run / 'stages').glob('*/*.failure*.json')]
    check('no_unknown_dispatch_or_failure_marker', not unknown and not blocks)
    for sample, profile in zip(sampled, profiles):
        ident = sample['id']
        read(run / 'profiles' / (ident + '.json'))
        initial = next(a for a in sample['components']['assignments'] if a['id'] == COMPONENT_ID)
        original = next(a for a in profile['initial_components'] if a['id'] == COMPONENT_ID)
        selected = next(a for a in profile['selected_components'] if a['id'] == COMPONENT_ID)
        check('child_assignment_preserved:' + ident, initial == original == selected)
        expected = project_components([initial], 2025, precise=True, scope_clarifications=True)['items'][0]
        for path in (run / 'stages' / ident).glob('*.attempt*.json'):
            stage = path.name.split('.attempt')[0]
            if stage not in ('life', 'prose'):
                continue
            payload = json.loads(read(path)['receipt']['request']['messages'][1]['content'])
            frame = payload['components'] if stage == 'life' else payload['statistiska_ramar']
            rows = frame.get('items', frame.get('innehall', []) + frame.get('endast_kontroll', []))
            actual = next(a for a in rows if a['id'] == COMPONENT_ID)
            check('child_request_projection:' + ident + ':' + path.name, actual == expected)
        check('all_eleven_and_two_lists:' + ident, set(profile['texts']) == set(FIELD_MAP.values())
              and all(profile['texts'][k] for k in FIELD_MAP.values()) and all(profile[k] for k in LIST_MAP.values()))
        child_rows.append({'id': ident, 'age': profile['base']['age'], 'value': initial['value'],
            'origin': initial['origin'], 'source_ids': initial['source_ids'],
            'assignment_sha256': digest(initial), 'editor_invoked': profile['editor_invoked']})
    import pyarrow.parquet as pq
    output = run / 'development_export'
    provenance = read(run / 'development_export_provenance.json')
    check('development_export_status', provenance['export_status'] == 'development_unaccepted'
          and provenance['rows'] == 6 and provenance['dropped_records'] == 0
          and provenance['work_profile_count'] == 0 and provenance['population_certified'] is False)
    comparisons = {}
    for path in (output, run / 'development_export_hub.parquet'):
        rows = pq.read_table(path).to_pylist()
        bindings[str(path.relative_to(ROOT))] = hashlib.sha256(path.read_bytes()).hexdigest()
        check('export_ids:' + path.name, [r['uuid'] for r in rows] == ids)
        for row, profile in zip(rows, profiles):
            for field in FIELD_MAP.values():
                check(path.name + ':' + row['uuid'] + ':' + field, row[field] == profile['texts'][field])
            for field in LIST_MAP.values():
                value = ast.literal_eval(row[field]) if isinstance(row[field], str) else row[field]
                check(path.name + ':' + row['uuid'] + ':' + field, value == profile[field])
        comparisons[path.name] = {'profiles': len(rows), 'exact_text_fields': 66, 'exact_lists': 12,
                                 'list_storage': 'Python literal strings, losslessly decoded' if path == output else 'native lists'}
    result = {'schema_version': 'child-health22-execution-audit-0.1', 'created_utc': datetime.now(timezone.utc).isoformat(),
        'status': 'passed' if not issues else 'failed', 'scope': 'Read-only mechanical execution/source/export audit by a Codex sub-agent; no literary or population-validity assessment.',
        'checks': checks, 'issues': issues, 'ids': ids, 'pool_size': 300, 'pool_seed': 2026112932,
        'indices': selection['indices'], 'novelty': {'prior_profiles_jsonl_files': prior_files, 'unique_prior_ids': len(prior_ids), 'overlap': sorted(set(ids) & prior_ids)},
        'production_loader': 'passed', 'acceptance_issues': bundle['acceptance_issues'],
        'receipt_count': len(attempts), 'stage_counts': dict(stage_counts), 'finish_reasons': dict(endings),
        'usage_new_receipts_only': dict(totals), 'retry_validation_errors': validation_errors,
        'unknown_dispatches': unknown, 'failure_markers': blocks, 'terminal_failures': failures,
        'attempts': attempts, 'child_assignments': child_rows, 'export_comparisons': comparisons,
        'source_sha256': bindings, 'audit_script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (run / 'execution_verification.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    return result


if __name__ == '__main__':
    result = audit(sys.argv[1])
    print(json.dumps({k: result[k] for k in ('status', 'issues', 'receipt_count', 'stage_counts', 'usage_new_receipts_only')}, ensure_ascii=False))
