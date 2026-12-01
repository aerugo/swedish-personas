"""Prepare whole-person editorial packets from saved run files; never infer or sample.

Example: .venv/bin/python research/rich_personas/methods/broad48_review_bundle.py
  --run artifacts/rich/gemma_v1_broad48_checkpoint
Existing different output is refused. Use another --output for a later run snapshot.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
from rich_report import FIELDS, LABELS, load_run, sources_for
from audit_rich_narratives import material_observation

VERSION = 'broad-portrait-review-bundle-0.1'
LISTS = ('skills_and_expertise_list', 'hobbies_and_interests_list')
REFERENCE_RUN = ROOT / 'artifacts/rich/gemma_styleguide_v1_8k'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf-8')


def unique(rows, kind):
    result = {}
    for row in rows:
        pid = row.get('id')
        if not isinstance(pid, str) or not re.fullmatch(r'[A-Za-z0-9_-]+', pid):
            raise ValueError('Missing or unsafe persona ID in ' + kind)
        if pid in result:
            raise ValueError('Duplicate persona ID in ' + kind + ': ' + pid)
        result[pid] = row
    return result


def completeness(profile):
    texts = profile.get('texts', {}) if profile else {}
    valid_fields = [f for f in FIELDS if isinstance(texts.get(f), str) and texts[f].strip()]
    valid_lists = [f for f in LISTS if profile and isinstance(profile.get(f), list)
                   and all(isinstance(item, str) and item.strip() for item in profile[f])]
    return {'complete': len(valid_fields) == len(FIELDS) and len(valid_lists) == len(LISTS),
            'fields_present': valid_fields, 'fields_missing_or_invalid': [f for f in FIELDS if f not in valid_fields],
            'lists_present': valid_lists, 'lists_missing_or_invalid': [f for f in LISTS if f not in valid_lists]}


def reference_bundle(reference_run=REFERENCE_RUN):
    """Positive prose references, not examples of correct facts or required plots."""
    path = Path(reference_run) / 'profiles.jsonl'
    profiles = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    if len(profiles) != 2 or not all(completeness(p)['complete'] for p in profiles):
        raise ValueError('Preferred two-person reference is missing/incomplete')
    bindings = {str(path): sha(path)}
    extra = {}
    for key, rel in (
        ('baseline_contract', 'artifacts/rich/baseline_v1/contract.json'),
        ('historical_style_targets', 'artifacts/rich/baseline_v1/style_targets.json'),
        ('user_fredrik_target', 'research/rich_personas/methods/user_style_target_fredrik.json')):
        p = ROOT / rel
        extra[key] = json.loads(p.read_text())
        bindings[str(p)] = sha(p)
    return {'source_sha256': bindings, 'portraits': [{
        'id': p['id'], 'name': p['base'].get('name'), 'texts': p['texts'],
        **{key: p[key] for key in LISTS}} for p in profiles], **extra,
        'use': 'Positive whole-portrait style references. Do not transfer their facts, structure or motifs.',
        'strengths': ['Connected actions and relationships: Stig takes photographs and sends them to family; his daughter buys theatre tickets.',
                      'Julia helps her brother read and gives him a high-five; Saga, Buster and ordinary shared activities make a specific child.'],
        'known_limits': ['Stig: höstlov likely means höstlöv; general-health wording loses the original answer boundary.',
                         'Natural administrator, precision with an electric whisk and some reassuring narrator language inflate ordinary competence.',
                         'The older style_targets restriction to supplied details is historical, not a ban on compatible creative elaboration under the current user request.'],
        'evaluation': 'Read richness, individuality, continuity, plausibility, Swedish and emotional framing as a whole. Warmth and comfortable lives are welcome. No compulsory hardship, scene, topic, length or negative inventory.'}


def markdown(packet):
    parts = ['# ' + packet['name'], '', 'Status: ' + packet['status'],
             'Reviewer slice: ' + str(packet['reviewer_slice']), '',
             'Read the complete portrait before inspecting the source material. This is an ungraded packet.', '']
    for field in FIELDS:
        value = packet['biography']['texts'].get(field)
        parts.extend(['## ' + LABELS[field], '', value if isinstance(value, str) else '[No final text saved]', ''])
    for field, label in zip(LISTS, ('Kunskapslista', 'Intresselista')):
        value = packet['biography']['lists'].get(field)
        parts.extend(['## ' + label, '', '\n'.join('- ' + s for s in value) if isinstance(value, list)
                      and all(isinstance(s, str) for s in value) else '[No final list saved]', ''])
    context = packet['source_context']
    parts.extend(['## Source material — read after the portrait', '',
                  'All provenance, selected anchors and assignment records are retained exactly in the adjacent JSON packet. '
                  'A selected component is a post-editor assignment; narrative priorities are a separate saved plan. '
                  'An omitted common fact is not automatically a defect.', ''])
    for key in ('base', 'life_record', 'established_work', 'work_record', 'entrypoint_plan'):
        if key in context:
            if key == 'work_record' and context.get('established_work'):
                continue  # Full record remains in JSON; shared work already contains the tasks.
            value = context[key]
            if key == 'base':
                value = {k: v for k, v in value.items() if k != 'grounded_dossier'}
            parts.extend(['### ' + key, '', '```json', json.dumps(value, ensure_ascii=False, indent=2), '```', ''])
            if key == 'base':
                dossier = context['base'].get('grounded_dossier', {})
                parts.extend(['#### Exact base fact statements (full measurement provenance in JSON)', ''])
                for fact in dossier.get('facts', []):
                    parts.append('- ' + str(fact.get('id')) + ': ' + str(fact.get('text')))
                parts.extend(['', 'Base field states: ' + json.dumps(dossier.get('field_states', {}), ensure_ascii=False), ''])
    parts.extend(['### Post-editor assignments', ''])
    for item in context.get('selected_components', []):
        parts.append('- ' + str(item.get('id')) + ': ' + str(item.get('value_sv', item.get('value')))
                     + ' [' + str(item.get('origin')) + '; period=' + str(item.get('reference_period')) + ']')
    parts.extend(['', '### Narrative-selected anchors (priorities, not achieved retention)', ''])
    for item in context.get('narrative_selection', {}).get('anchors', {}).get('selected', []):
        parts.append('- ' + (str(item.get('id')) + ': ' + str(item.get('content')) if isinstance(item, dict) else str(item)))
    if packet['failures'] or packet['partial_stage_results']:
        parts.extend(['', '### Failures / partial accepted material', '', '```json',
                      json.dumps({'failures': packet['failures'], 'partial_stage_results': packet['partial_stage_results']},
                                 ensure_ascii=False, indent=2), '```'])
    return '\n'.join(parts) + '\n'


def build_bundle(run, output=None, reviewers=3, reference_run=REFERENCE_RUN, person_id=None):
    run = Path(run).resolve()
    output = Path(output).resolve() if output else run / 'review_bundle'
    if person_id is not None:
        unique([{'id': person_id}], 'requested person')
        if not output.is_absolute():
            output = output.resolve()
        if output == run / 'review_bundle':
            output = output / 'early' / person_id
    if type(reviewers) is not int or reviewers < 1:
        raise ValueError('reviewers must be positive')
    input_names = ('manifest.json', 'sampled.json', 'registry.json', 'profiles.jsonl', 'summary.json', 'failures.json')
    initial_inputs = {name: (run / name).read_bytes() for name in input_names if (run / name).exists()}
    data = load_run(run)  # Retains existing stale-diagnostics/editorial-binding checks.
    profiles = unique(data['profiles'], 'profile index')
    sampled = unique(data['sampled'], 'sampled rows')
    index_ids = set(profiles)
    bindings = {name: hashlib.sha256(content).hexdigest() for name, content in initial_inputs.items()}
    profile_bindings = {pid: [{'path': 'profiles.jsonl', 'sha256': bindings['profiles.jsonl'],
        'jsonl_record': i + 1}] for i, pid in enumerate(profiles)} if 'profiles.jsonl' in bindings else {}
    for path in sorted((run / 'profiles').glob('*.json')):
        content = path.read_bytes()
        profile = json.loads(content)
        pid = next(iter(unique([profile], str(path))))
        if pid != path.stem:
            raise ValueError('Profile filename/ID mismatch: ' + str(path))
        if pid in profiles and profiles[pid] != profile:
            raise ValueError('Profile index/file conflict: ' + pid)
        profiles[pid] = profile
        profile_bindings.setdefault(pid, []).append({'path': str(path.relative_to(run)),
                                                   'sha256': hashlib.sha256(content).hexdigest()})
    failure_rows = data['failures']
    if not isinstance(failure_rows, list):
        raise ValueError('Expected failure list')
    failure_ids = {f.get('id') for f in failure_rows if isinstance(f, dict) and isinstance(f.get('id'), str)}
    # Keep the original sampled order; append unexpected outputs/failures explicitly.
    ids = list(sampled) + sorted((set(profiles) | failure_ids) - set(sampled))
    for pid in ids:
        unique([{'id': pid}], 'run ID union')
    if not ids:
        raise ValueError('No sampled, saved or failed people found')
    if person_id is not None and person_id not in ids:
        raise ValueError('Requested person not in saved run: ' + person_id)
    payloads, entries, component_counts = {}, [], {}
    def count_assignments(rows, field):
        for cid in {a['id'] for a in rows if isinstance(a, dict) and isinstance(a.get('id'), str)}:
            component_counts.setdefault(cid, Counter())[field] += 1
    for ordinal, pid in enumerate(ids):
        profile, row = profiles.get(pid), sampled.get(pid)
        complete = completeness(profile)
        failures = [f for f in failure_rows if isinstance(f, dict) and f.get('id') == pid]
        status = 'complete' if complete['complete'] else 'incomplete_profile' if profile else 'failed' if failures else 'pending'
        context = {k: v for k, v in (profile or {}).items() if k not in ('texts',) + LISTS}
        if not profile and row:
            context['base'] = row.get('base', {})
        name = (context.get('base', {}).get('name') or pid)
        sources = sources_for(profile or {'base': (row or {}).get('base', {})}, data['registry'])
        files = dict(bindings)
        partial = {}
        for path in sorted((run / 'stages' / pid).glob('*.json')):
            relative = str(path.relative_to(run))
            files[relative] = sha(path)  # Receipts linked, never copy private reasoning into packets.
            if not profile and path.name in ('believability.json', 'editor.json', 'work.json', 'life.json'):
                accepted = json.loads(path.read_text())
                partial[path.stem] = accepted.get('result', accepted)
        for b in profile_bindings.get(pid, []):
            files[b['path']] = b['sha256']
        packet = {'version': VERSION, 'id': pid, 'name': name, 'ordinal': ordinal + 1,
            'reviewer_slice': ordinal % reviewers + 1, 'status': status,
            'assessment_status': 'not_reviewed', 'completeness': complete,
            'biography': {'texts': (profile or {}).get('texts', {}),
                          'lists': {key: (profile or {}).get(key) for key in LISTS}},
            'source_context': context, 'sampled_row': row, 'source_catalogue': sources,
            'source_run': str(run), 'source_sha256': files,
            'profile_bindings': profile_bindings.get(pid, []),
            'sampled_json_index': list(sampled).index(pid) if pid in sampled else None,
            'failures': failures, 'partial_stage_results': partial,
            'material_diagnostic': material_observation(profile) if profile else None,
            'interpretation': {'selected_components': 'Post-editor assignments; not narrative-selected facts.',
                'narrative_selection': 'Saved editorial priorities, not proof of mention or population prevalence.',
                'missing_component': 'Not enough evidence to infer negative state or eligibility.',
                'reading': 'All eleven fields and both lists; richness and source fidelity assessed separately.'}}
        json_name, md_name = 'people/' + pid + '.json', 'people/' + pid + '.md'
        payloads[json_name], payloads[md_name] = encoded(packet), markdown(packet).encode('utf-8')
        entries.append({k: packet[k] for k in ('id', 'name', 'ordinal', 'reviewer_slice', 'status', 'completeness')})
        entries[-1].update(packet=json_name, reading=md_name,
                          packet_sha256=hashlib.sha256(payloads[json_name]).hexdigest(),
                          reading_sha256=hashlib.sha256(payloads[md_name]).hexdigest(),
                          has_failure_record=bool(failures), sampled=pid in sampled)
        if row:
            count_assignments(row.get('components', {}).get('assignments', []), 'sampled_assigned_people')
        if profile:
            count_assignments(profile.get('selected_components', []), 'post_editor_assigned_people')
            plan = profile.get('narrative_selection', {}).get('anchors', {})
            # Count component references, not base anchors or arbitrary 32-character strings.
            selected_refs = set()
            for selected in plan.get('selected', []):
                if isinstance(selected, dict):
                    selected_refs.update(selected.get('anchor_ids', [selected.get('id')]))
            for cid in selected_refs & {a.get('id') for a in profile.get('selected_components', [])}:
                component_counts.setdefault(cid, Counter())['narrative_selected_people'] += 1
    expected = data['manifest'].get('n', data['summary'].get('expected_n'))
    totals = {'manifest_expected_people': expected, 'sampled_people': len(sampled),
              'saved_profiles': len(profiles), 'complete_people': sum(e['completeness']['complete'] for e in entries),
              'text_fields_present': sum(len(e['completeness']['fields_present']) for e in entries),
              'lists_present': sum(len(e['completeness']['lists_present']) for e in entries),
              'failure_rows': len(failure_rows), 'people_with_failure_records': len(failure_ids),
              'failures_without_person_id': sum(not isinstance(f, dict) or not isinstance(f.get('id'), str) for f in failure_rows),
              'pending_people': sum(e['status'] == 'pending' for e in entries),
              'incomplete_profiles': sum(e['status'] == 'incomplete_profile' for e in entries),
              'sampled_without_profile': sorted(set(sampled) - set(profiles)),
              'outputs_or_failures_outside_sample': sorted((set(profiles) | failure_ids) - set(sampled)),
              'profile_files_outside_jsonl': sorted(set(profiles) - index_ids) if (run / 'profiles.jsonl').exists() else [],
              'population_representativeness_established': False}
    totals['all_expected_complete_without_failures'] = (type(expected) is int and expected == len(sampled)
        == len(profiles) == totals['complete_people'] and not failure_rows and not totals['outputs_or_failures_outside_sample'])
    component_scope = {'sampled_assigned_denominator': len(sampled), 'post_editor_denominator': len(profiles),
        'anchor_plan_denominator': sum(isinstance(p.get('narrative_selection', {}).get('anchors'), dict) for p in profiles.values()),
        'eligible_people': None, 'eligible_note': 'No generic eligibility inference from absent assignments; inspect each saved source/adapter receipt.',
        'counts': {cid: dict(values) for cid, values in sorted(component_counts.items())},
        'prose_mentions': None, 'note': 'Assignment and editorial-selection counts only; semantic realization is not automatically measured.'}
    if person_id is not None:
        entries = [entry for entry in entries if entry['id'] == person_id]
        payloads = {name: content for name, content in payloads.items()
                    if name in ('people/' + person_id + '.json', 'people/' + person_id + '.md')}
    payloads['references.json'] = encoded(reference_bundle(reference_run))
    payloads['index.json'] = encoded({'version': VERSION, 'source_run': str(run), 'source_sha256': bindings,
        'builder_sha256': sha(__file__), 'output': str(output),
        'packet_scope': 'one_person' if person_id else 'all_saved_run_ids',
        'denominator_scope': 'Whole saved run at read time, including pending and failed people. Not a terminal-run claim.',
        'reviewers': reviewers, 'denominators': totals, 'component_scope': component_scope,
        'failures': failure_rows, 'people': entries,
        'references': {'path': 'references.json', 'sha256': hashlib.sha256(payloads['references.json']).hexdigest()},
        'assessment_status': 'not_reviewed', 'split_rule': 'Stable sampled order, round-robin reviewer slices; no quality/trait selection.'})
    # Check every destination before any mutation; running snapshots need a new directory.
    current_inputs = {name: (run / name).read_bytes() for name in input_names if (run / name).exists()}
    if current_inputs != initial_inputs or any(sha(run / binding['path']) != binding['sha256']
            for values in profile_bindings.values() for binding in values):
        raise ValueError('Run files changed while bundling; repeat the offline build from a stable snapshot')
    for relative, content in payloads.items():
        path = output / relative
        if path.exists() and path.read_bytes() != content:
            raise ValueError('Review snapshot changed; choose a new output directory: ' + str(path))
    for relative, content in payloads.items():
        path = output / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            path.write_bytes(content)
    return json.loads(payloads['index.json'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True, type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--reviewers', type=int, default=3)
    parser.add_argument('--person', help='Build one immutable early-reading packet; works before profiles.jsonl exists.')
    args = parser.parse_args()
    result = build_bundle(args.run, args.output, args.reviewers, person_id=args.person)
    print(json.dumps({'output': result['output'],
                      'denominators': result['denominators']}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
