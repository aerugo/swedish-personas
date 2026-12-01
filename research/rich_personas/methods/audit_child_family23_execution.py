"""Bounded post-terminal audit; optional development export, never inference.

Writes only execution_verification.json and, with --export, the normal production
export when all declared people completed. Failed people are never replaced.
"""
import argparse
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
import rich_export as ex
from rich_export import load_run, export_run
from rich_child_family import COMPONENT_ID
from rich_context import project_components
from rich_styleguide import SYSTEM
from rich_writer_interface import FIELD_MAP, LIST_MAP


def audit(run, make_export=False):
    run = Path(run).resolve()
    if not all((run / n).is_file() for n in ('summary.json', 'failures.json', 'profiles.jsonl')):
        raise ValueError('Final cohort files are not available; audit does not poll, infer or retry')
    bindings, issues, checks = {}, [], {}

    def bind(path):
        path = Path(path)
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        bindings[str(path.relative_to(ROOT))] = actual
        return actual

    def read(path):
        bind(path)
        return json.loads(Path(path).read_text())

    def check(name, condition):
        checks[name] = bool(condition)
        if not condition:
            issues.append(name)

    manifest, sampled, registry, summary, failures, selection = [read(run / n) for n in
        ('manifest.json', 'sampled.json', 'registry.json', 'summary.json', 'failures.json', 'cohort_selection.json')]
    plan = ROOT / 'research/rich_personas/methods/CHILD_FAMILY23_PLAN_2026-11-29.md'
    check('declared_plan_copy', bind(run / 'declared_plan.md') == bind(plan))
    check('exact_model_and_fresh_mode', manifest['model'] == 'nvidia/google/gemma-4-31b-it'
          and manifest['recipe'] == 'rich-swedish-development-0.23'
          and manifest['fresh_inference'] is True and manifest['reuse_run'] is None)
    check('declared_generation_modes', manifest['narrative_seed'] == 0 and manifest['writer_style'] == 'swedish-guide-v1'
          and manifest['life_material_mode'] == 'concrete-notes' and manifest.get('prelife_work')
          and manifest.get('writer_brief', 'full') == 'full' and manifest['refine'] == 'off'
          and manifest['review_model'] is None and 'everyday_practices' not in manifest
          and 'relationship_context' not in manifest['generation_contract'])
    for field, directory in [('source_code_hashes', 'code_snapshot'), ('source_input_hashes', 'source_inputs')]:
        for relative, expected in manifest[field].items():
            check(directory + ':' + relative, bind(run / directory / relative) == expected)
            check('current:' + relative, bind(ROOT / relative) == expected)
    pool, rebuilt_registry = sample_rich(300, 2026112933)
    indices, roles, missing = list(range(6)), {str(i): 'unconditioned_first_six' for i in range(6)}, []
    categories = [('original_parents', {'Sambo4'}), ('step_parent', {'Sambo5', 'Sambo6'}),
                  ('lone_parent', {'EnsamMor', 'EnsamFar'}), ('other_person', {'Annan'})]
    for name, values in categories:
        row = next((r for r in pool if any(a['id'] == COMPONENT_ID and a['value'] in values
                                         for a in r['components']['assignments'])), None)
        if row is None:
            missing.append(name)
        elif row['index'] not in indices:
            indices.append(row['index'])
            roles[str(row['index'])] = 'targeted_' + name
    chosen = [pool[i] for i in indices]
    ids = [r['id'] for r in sampled]
    check('full_pool_digest', digest(pool) == selection['pool_sha256'] == manifest['development_selection']['full_pool_sha256'])
    check('nine_case_rule_exact', chosen == sampled and indices == selection['indices']
          == manifest['development_selection']['indices'] == [0, 1, 2, 3, 4, 5, 11, 44, 96]
          and roles == selection['case_roles'] and len(chosen) == manifest['n'] == 9)
    check('annan_absence_not_replaced', missing == selection['missing_challenge_categories'] == ['other_person'])
    check('registry_reconstruction', digest(rebuilt_registry) == digest(registry) == manifest['registry_sha256'])
    check('declared_order_and_sample_digest', ids == selection['selected_ids'] == manifest['development_selection']['selected_ids']
          and digest(sampled) == manifest['sample_sha256'])
    prior_ids, prior_files = set(), 0
    for path in (ROOT / 'artifacts/rich').rglob('profiles.jsonl'):
        if run in path.parents:
            continue
        prior_files += 1
        for line in path.read_text().splitlines():
            if line.strip():
                prior_ids.add(json.loads(line)['id'])
    check('nine_ids_not_in_earlier_completed_profiles', not (set(ids) & prior_ids))
    bind(run / 'profiles.jsonl')
    profiles = [json.loads(line) for line in (run / 'profiles.jsonl').read_text().splitlines() if line.strip()]
    complete = len(profiles) == len(ids) and not failures
    check('complete_nine_and_no_terminal_failure', complete and summary['generated_n'] == summary['expected_n'] == 9
          and summary['all_people_accounted_for'])
    bundle, loader_status = None, 'not_run_incomplete_cohort'
    if complete:
        try:
            bundle = load_run(run)
            loader_status = 'passed'
            profiles = bundle['profiles']
        except Exception as error:
            loader_status = type(error).__name__ + ': ' + str(error)
            check('production_loader', False)
    if bundle:
        check('production_loader', True)
    elif not complete:
        try:
            load_run(run)
            check('incomplete_cohort_export_refused', False)
        except ValueError as error:
            loader_status = 'expected_incomplete_cohort_rejection: ' + str(error)
            check('incomplete_cohort_export_refused', str(error) == 'Export requires the complete sampled cohort: missing or foreign profiles')
    work_assets = ex.prelife_work.load_frozen_assets(run, manifest.get('prelife_work'))
    failed_editor_diagnoses = []
    attempts, family_rows, validation_errors = [], [], []
    totals, stage_counts, endings = Counter(), Counter(), Counter()
    settings = {'believability': (0, 32), 'life': (.7, 8192), 'prose': (.7, 8192),
                'work': (.7, 3000), 'editor': (.3, 6000)}
    for path in sorted((run / 'stages').glob('*/*.attempt*.json')):
        match = re.fullmatch(r'(.+)\.attempt(\d+)\.json', path.name)
        stage, number, ident = match[1], int(match[2]), path.parent.name
        envelope = read(path)
        receipt, request = envelope['receipt'], envelope['receipt']['request']
        relative = str(path.relative_to(run))
        budget = StageRunner.validate_saved_attempt(path.parent, ident, stage, number, envelope, require=True)
        for guard in (path.parent / (stage + '.budget' + str(number) + '.json'),
                      path.parent / (stage + '.dispatch' + str(number) + '.json')):
            bind(guard)
        check('fresh:' + relative, 'reused_from' not in envelope)
        check('raw_provider:' + relative, json.loads(receipt['raw_response']) == receipt['response']
              and receipt['usage'] == receipt['response']['usage']
              and receipt['text'] == receipt['response']['choices'][0]['message']['content'])
        check('endpoint_model:' + relative, receipt['model'] == request['model'] == manifest['model']
              and receipt['endpoint'] == 'https://inference-api.nvidia.com/v1')
        check('settings:' + relative, (request['temperature'], request['max_tokens']) == settings.get(stage)
              and 'chat_template_kwargs' not in request and 'reasoning_effort' not in request and request['stream'] is False)
        if stage == 'prose':
            check('preferred_v1:' + ident, request['messages'][0]['content'] == SYSTEM
                  and hashlib.sha256(SYSTEM.encode()).hexdigest() == manifest['writer_contract']['prompt_sha256'])
        check('budget_intact:' + relative, budget['dispatch_allowed'] is True and budget['max_tokens'] == request['max_tokens']
              and budget['messages_truncated'] is False and budget['output_allowance_reduced'] is False)
        usage = receipt['usage']
        check('token_sum:' + relative, usage['prompt_tokens'] + usage['completion_tokens'] == usage['total_tokens'])
        totals.update({k: usage[k] for k in ('prompt_tokens', 'completion_tokens', 'total_tokens')})
        final = path.parent / (stage + '.json')
        errors = None
        if final.exists():
            saved = read(final)
            entry = next((a for a in saved['validation_attempts'] if a['attempt'] == number), None)
            errors = entry['errors'] if entry else None
            if errors:
                validation_errors.append({'id': ident, 'stage': stage, 'attempt': number, 'errors': errors})
        finish = receipt['response']['choices'][0]['finish_reason']
        endings[finish] += 1
        stage_counts[stage] += 1
        attempts.append({'id': ident, 'stage': stage, 'attempt': number, 'accepted': errors == [] if final.exists() else None,
            'request_sha256': receipt['request_sha256'], 'usage': usage, 'max_tokens': request['max_tokens'],
            'finish_reason': finish, 'estimated_prompt_tokens': budget['estimated_prompt_tokens'],
            'actual_minus_estimate': usage['prompt_tokens'] - budget['estimated_prompt_tokens'],
            'actual_full_allowance_headroom': budget['context_limit'] - request['max_tokens'] - usage['prompt_tokens'],
            'elapsed_seconds': receipt['elapsed_seconds'], 'transport_errors': receipt['transport_errors']})
    unknown = [str(p.relative_to(run)) for p in (run / 'stages').glob('*/*.dispatch*.json')
               if not p.with_name(p.name.replace('.dispatch', '.attempt')).exists()]
    blocks = [{'path': str(p.relative_to(run)), 'record': read(p)} for p in (run / 'stages').glob('*/*.failure*.json')]
    check('no_unknown_dispatch_or_failure_marker', not unknown and not blocks)
    check('all_responses_stopped_normally', set(endings) == {'stop'})
    by_id = {p['id']: p for p in profiles}
    for sample in sampled:
        ident = sample['id']
        initial = [a for a in sample['components']['assignments'] if a['id'] == COMPONENT_ID]
        row = {'id': ident, 'age': sample['base']['age'], 'case_role': roles[str(sample['index'])],
               'sampled_family': initial[0]['value'] if initial else None,
               'adapter_receipt': sample['components']['child_family_receipt'], 'profile_complete': ident in by_id}
        if ident not in by_id:
            folder = run / 'stages' / ident
            if list(folder.glob('editor.attempt*.json')) and not (folder / 'editor.json').exists():
                from rich_pipeline import base_context, compact_components, possible_values, edited_assignments, EDITOR_SYSTEM
                assignments = sample['components']['assignments']
                editor_payload = {'base': base_context(sample['base']), 'components': compact_components(assignments),
                    'allowed_values': {a['id']: possible_values(a) for a in assignments if a.get('editable') is not False},
                    'fixed_derived_components': [a['id'] for a in assignments if a.get('editable') is False],
                    'value_labels': {a['id']: a['value_labels'] for a in assignments if a.get('value_labels')}}
                summaries, proposed = [], []
                first_envelope = read(folder / 'editor.attempt1.json')
                first_request = first_envelope['receipt']['request']
                check('failed_editor_exact_initial_payload:' + ident,
                      json.loads(first_request['messages'][1]['content']) == editor_payload and
                      first_request['messages'][0]['content'] == EDITOR_SYSTEM)
                for ep in sorted(folder.glob('editor.attempt*.json')):
                    envelope = read(ep)
                    proposal = ex.parse_result(envelope['receipt']['text'])
                    try:
                        edited_assignments(assignments, proposal)
                        errors = []
                    except ValueError as error:
                        errors = [str(error)]
                    number = int(re.search(r'attempt(\d+)', ep.name).group(1))
                    summaries.append({'attempt': number, 'errors': errors})
                    proposed.append({'path': str(ep.relative_to(ROOT)), 'proposal': proposal,
                                     'validation_errors_reproduced': errors})
                signature = {'recipe': manifest['recipe'], 'model': manifest['model'], 'system': EDITOR_SYSTEM,
                    'payload': editor_payload, 'temperature': .3, 'max_tokens': 6000, 'max_attempts': 3,
                    'request_representation': ex._request_representation(manifest),
                    'code_sha256': digest(manifest['source_code_hashes'])}
                check('failed_editor_signature:' + ident, digest(signature) == first_envelope['input_sha256'])
                ex._replay_stage_messages(folder, ident, 'editor',
                    {'input_sha256': first_envelope['input_sha256'], 'validation_attempts': summaries},
                    signature, first_request, ex._request_representation(manifest))
                check('failed_editor_all_retry_messages_replayed:' + ident, True)
                classification, _ = ex._stage(run, ident, 'believability', manifest)
                failed_editor_diagnoses.append({'id': ident, 'classifier_score': classification['score'],
                    'proposals': proposed, 'family_component_fixed': COMPONENT_ID in editor_payload['fixed_derived_components'],
                    'attempted_component_ids': [e['id'] for r in proposed for e in r['proposal']['edits']],
                    'interpretation': 'The editor attempts base occupation/occupation_code IDs absent from component allowed_values. It does not attempt to alter the fixed family component. Its age/occupation impossibility claim is a model judgment, not established source evidence.'})
            family_rows.append(row)
            continue
        profile = by_id[ident]
        read(run / 'profiles' / (ident + '.json'))
        folder = run / 'stages' / ident
        candidates = read(folder / 'candidates.json')
        ex._revision_route(run, profile, candidates, manifest)
        life_result, life_payload = ex._stage(run, ident, 'life', manifest)
        prose_result, prose_payload = ex._stage(run, ident, 'prose', manifest)
        ex._prelife_work_lineage(profile, folder, manifest, work_assets, life_payload, prose_payload)
        ex._swedish_generation_lineage(profile, folder, manifest, life_payload, prose_payload)
        normalized = ex.normalize_prose(prose_result)
        check('completed_profile_production_lineage:' + ident, life_result == profile['life_record']
              and normalized['texts'] == profile['texts'] and all(normalized[k] == profile[k] for k in LIST_MAP.values()))
        original = [a for a in profile['initial_components'] if a['id'] == COMPONENT_ID]
        selected = [a for a in profile['selected_components'] if a['id'] == COMPONENT_ID]
        check('family_assignment_preserved:' + ident, initial == original == selected)
        expected = project_components(initial, 2025, precise=True, scope_clarifications=True)['items']
        for path in (run / 'stages' / ident).glob('*.attempt*.json'):
            stage = path.name.split('.attempt')[0]
            if stage not in ('life', 'prose'):
                continue
            payload = json.loads(read(path)['receipt']['request']['messages'][1]['content'])
            frame = payload['components'] if stage == 'life' else payload['statistiska_ramar']
            projected = frame.get('items', frame.get('innehall', []) + frame.get('endast_kontroll', []))
            check('family_input:' + ident + ':' + path.name, [a for a in projected if a['id'] == COMPONENT_ID] == expected)
        check('eleven_fields_two_lists:' + ident, set(profile['texts']) == set(FIELD_MAP.values())
              and all(profile['texts'][k] for k in FIELD_MAP.values()) and all(profile[k] for k in LIST_MAP.values()))
        row.update(assignment_sha256=digest(initial), editor_invoked=profile['editor_invoked'])
        family_rows.append(row)
    comparisons = {}
    output = run / 'development_export'
    if bundle and make_export and not output.exists():
        export_run(run, output, allow_development=True)
    if bundle and output.exists():
        import pyarrow.parquet as pq
        provenance = read(run / 'development_export_provenance.json')
        work = [json.loads(s) for s in (run / 'development_export_work.jsonl').read_text().splitlines() if s.strip()]
        bind(run / 'development_export_work.jsonl')
        work_by_id = {r['uuid']: r for r in work}
        expected_work = sum(bool(p.get('work_record', {}).get('work')) for p in profiles)
        check('development_export_status', provenance['export_status'] == 'development_unaccepted'
              and provenance['rows'] == 9 and provenance['dropped_records'] == 0
              and provenance['work_profile_count'] == expected_work and provenance['population_certified'] is False)
        for profile in profiles:
            ident = profile['id']
            expected = {**profile['work_record'], 'profile_sha256': digest(profile)}
            check('exact_work_record:' + ident, work_by_id[ident] == expected)
        for path in (output, run / 'development_export_hub.parquet'):
            rows = pq.read_table(path).to_pylist()
            bind(path)
            check('export_ids:' + path.name, [r['uuid'] for r in rows] == ids)
            for row, profile in zip(rows, profiles):
                for field in FIELD_MAP.values():
                    check(path.name + ':' + row['uuid'] + ':' + field, row[field] == profile['texts'][field])
                for field in LIST_MAP.values():
                    value = ast.literal_eval(row[field]) if isinstance(row[field], str) else row[field]
                    check(path.name + ':' + row['uuid'] + ':' + field, value == profile[field])
                if path != output:
                    work = profile['work_record'].get('work')
                    if work:
                        check('hub_work_fields:' + row['uuid'], all(row[k] == work[k] for k in
                              ('job_title', 'workplace', 'seniority')) and row['work_tools'] == work['tools'])
                        exported_tasks = [{k: task[k] for k in ('task_id', 'share_percent', 'detail')}
                                          for task in row['work_tasks']]
                        check('hub_work_tasks:' + row['uuid'], exported_tasks == work['tasks'])
                    else:
                        check('hub_no_invented_work:' + row['uuid'], all(row[k] is None for k in
                              ('job_title', 'workplace', 'seniority', 'work_tools', 'work_tasks')))
            comparisons[path.name] = {'profiles': len(rows), 'exact_text_fields': len(rows) * 11,
                'exact_lists': len(rows) * 2, 'work_profiles': expected_work,
                'list_storage': 'Python literal strings, losslessly decoded' if path == output else 'native lists'}
    else:
        comparisons['status'] = 'not_exported_incomplete_or_not_requested'
    result = {'schema_version': 'child-family23-execution-audit-0.1', 'created_utc': datetime.now(timezone.utc).isoformat(),
        'status': 'passed' if not issues else 'failed',
        'scope': 'Mechanical execution/source/export audit by a Codex sub-agent. Projection preservation is not proof that prose respects the source; no literary or population-validity score.',
        'checks': checks, 'issues': issues, 'ids': ids, 'pool_size': 300, 'pool_seed': 2026112933,
        'indices': indices, 'case_roles': roles, 'missing_challenge_categories': missing,
        'novelty': {'prior_profiles_jsonl_files': prior_files, 'unique_prior_ids': len(prior_ids), 'overlap': sorted(set(ids) & prior_ids)},
        'production_loader': loader_status, 'acceptance_issues': bundle['acceptance_issues'] if bundle else None,
        'receipt_count': len(attempts), 'stage_counts': dict(stage_counts), 'finish_reasons': dict(endings),
        'usage_new_receipts_only': dict(totals), 'retry_validation_errors': validation_errors,
        'unknown_dispatches': unknown, 'failure_markers': blocks, 'terminal_failures': failures,
        'attempts': attempts, 'family_assignments': family_rows, 'failed_editor_diagnoses': failed_editor_diagnoses,
        'completed_portrait_fields': len(profiles) * 11, 'completed_portrait_lists': len(profiles) * 2,
        'export_comparisons': comparisons,
        'source_sha256': bindings, 'audit_script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (run / 'execution_verification.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    return result


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('run', type=Path)
    ap.add_argument('--export', action='store_true', help='Create normal development export only for a complete cohort')
    args = ap.parse_args()
    result = audit(args.run, args.export)
    print(json.dumps({k: result[k] for k in ('status', 'issues', 'receipt_count', 'stage_counts', 'usage_new_receipts_only')}, ensure_ascii=False))
