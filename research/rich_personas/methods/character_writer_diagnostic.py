"""Frozen old-life writer diagnostic using the production client, runner and adapter.

Prepare first with a logged reconciliation JSON; --infer reuses the frozen cases.
This is not production generation or a substitute for a fresh cohort evaluation.
"""
import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
from inference_client import GroundedClient
from rich_context import project_components
from rich_pipeline import (StageRunner, WRITER_MODEL, base_context, cohort_summary,
                           digest, source_code_hashes, validate_life, LIFE_SCHEMA_VERSION, write_fixed_json)
from rich_salience import passage_selection, prompt_selection
from rich_writer_interface import VERSION, normalize_prose, validate_writer_output


def read(path):
    return json.loads(path.read_text())


def hash_file(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(output, edits_path, prompt_path):
    old_run = ROOT / 'artifacts/rich/dev05_connected16'
    anchor_run = ROOT / 'artifacts/rich/connected_dev07'
    old_profiles = {p['id']: p for p in map(json.loads, (old_run/'profiles.jsonl').read_text().splitlines())}
    anchor_profiles = {p['id']: p for p in map(json.loads, (anchor_run/'profiles.jsonl').read_text().splitlines())}
    original_rows = read(old_run/'sampled.json')
    rows = [original_rows[i] for i in (0, 1)]
    reconciliation = read(edits_path)
    cases = []
    for row in rows:
        old = old_profiles[row['id']]
        assert row['components']['assignments'] == old['selected_components'] == anchor_profiles[row['id']]['selected_components']
        life = copy.deepcopy(old['life_record'])
        changes = []
        for edit in reconciliation[row['base']['name']]:
            parts = edit['path'].strip('/').split('/')
            node = life
            for part in parts[:-1]:
                node = node[int(part)] if isinstance(node, list) else node[part]
            key = int(parts[-1]) if isinstance(node, list) else parts[-1]
            before = copy.deepcopy(node[key])
            if before != edit['before']:
                raise ValueError('Reconciliation original mismatch: ' + edit['path'])
            node[key] = copy.deepcopy(edit['after'])
            changes.append(copy.deepcopy(edit))
        errors = validate_life(life, row, old['selected_components'], schema_version=LIFE_SCHEMA_VERSION)
        if errors:
            raise ValueError(str(errors))
        anchors_path = anchor_run/'stages'/row['id']/'narrative_anchors.json'
        anchors = read(anchors_path)
        passages = passage_selection(row['id'], life, anchors, variant_seed=anchors['variant_seed'])
        payload = {'base': base_context(row['base']),
                   'components': project_components(old['selected_components'], row['base']['grounded_dossier']['population_reference_year']),
                   'life_record': life, 'writer_interface_version': VERSION,
                   'narrative_priorities': prompt_selection(passages)}
        cases.append({'id': row['id'], 'base': row['base'], 'row': row,
                      'original_life': old['life_record'], 'life_record': life,
                      'reconciliation': changes, 'anchors': anchors, 'passages': passages,
                      'anchor_file': str(anchors_path), 'anchor_sha256': hash_file(anchors_path),
                      'payload': payload, 'baseline_texts': anchor_profiles[row['id']]['texts']})
    prompt = prompt_path.read_text().strip()
    manifest = {'recipe': 'writer-character-diagnostic-v1', 'model': WRITER_MODEL,
                'n': len(rows), 'expected_n': len(rows), 'cohort_role': 'development',
                'experiment': 'fixed-life character writer diagnostic', 'editor': 'off', 'refine': 'off',
                'fresh_inference': True, 'writer_interface_version': VERSION,
                'revision_policy': 'Writer-only diagnostic: no classifier, component editing, life generation or style judge.',
                'old_life_source': str(old_run), 'anchor_source': str(anchor_run),
                'old_profiles_sha256': hash_file(old_run/'profiles.jsonl'),
                'anchor_profiles_sha256': hash_file(anchor_run/'profiles.jsonl'),
                'prompt_sha256': hashlib.sha256(prompt.encode()).hexdigest(),
                'reconciliation_sha256': hash_file(edits_path),
                'cases_sha256': digest(cases), 'sample_sha256': digest(rows),
                'source_code_hashes': source_code_hashes(), 'experiment_code_sha256': hash_file(Path(__file__)),
                'limits': ['Two deliberately chosen development cases, not a population sample.',
                           'Both life material and writer prompt differ from dev07; no isolated causal attribution.',
                           'No generated life-stage receipt; old life and explicit reconciliation are archived.',
                           'This diagnostic is not eligible for the production exporter.']}
    output.mkdir(parents=True, exist_ok=True)
    for name, value in (('manifest.json', manifest), ('cases.json', cases), ('sampled.json', rows),
                        ('prompts.json', {'writer': prompt}), ('registry.json', read(old_run/'registry.json'))):
        write_fixed_json(output/name, value)
    print(json.dumps({'prepared': len(cases), 'changes': [len(c['reconciliation']) for c in cases]}))


def infer(output, key_file):
    manifest = read(output/'manifest.json')
    if source_code_hashes() != manifest['source_code_hashes'] or hash_file(Path(__file__)) != manifest['experiment_code_sha256']:
        raise ValueError('Frozen code changed')
    prompt = read(output/'prompts.json')['writer']
    if hashlib.sha256(prompt.encode()).hexdigest() != manifest['prompt_sha256']:
        raise ValueError('Frozen prompt changed')
    cases = read(output/'cases.json')
    if digest(cases) != manifest['cases_sha256'] or digest(read(output/'sampled.json')) != manifest['sample_sha256']:
        raise ValueError('Frozen cases changed')
    client = GroundedClient(WRITER_MODEL, key_file=key_file, timeout=240)
    runner = StageRunner(output, client)
    profiles, failures = [], []
    for case in cases:
        try:
            raw = runner.run(case['id'], 'prose', prompt, case['payload'], validate_writer_output, max_tokens=7000)
            profile = {'id': case['id'], 'recipe': manifest['recipe'], 'base': case['base'],
                       'initial_components': case['row']['components']['assignments'],
                       'selected_components': case['row']['components']['assignments'],
                       'life_record': case['life_record'],
                       'editor': {'edits': [], 'reason': 'No component editing in this diagnostic'},
                       'editor_invoked': False, 'writer_interface_version': VERSION,
                       'narrative_selection': {'anchors': case['anchors'], 'passages': case['passages']},
                       'diagnostic_inputs': {'reconciliation': case['reconciliation'], 'anchor_sha256': case['anchor_sha256']},
                       'assessment_status': 'unreviewed', 'population_certified': False,
                       **normalize_prose(raw)}
            write_fixed_json(output/'profiles'/(case['id']+'.json'), profile)
            profiles.append(profile)
            print(json.dumps({'name': case['base']['name'], 'status': 'completed'}), flush=True)
        except Exception as error:
            failures.append({'id': case['id'], 'error': str(error)})
            print(json.dumps({'name': case['base']['name'], 'status': 'failed'}), flush=True)
    (output/'profiles.jsonl').write_text(''.join(json.dumps(p, ensure_ascii=False)+'\n' for p in profiles))
    write_fixed_json(output/'failures.json', failures)
    write_fixed_json(output/'summary.json', {**cohort_summary(profiles), 'expected_n': manifest['n'],
                     'completed_n': len(profiles), 'fully_completed_n': len(profiles), 'failures': failures})
    if failures:
        raise SystemExit(1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--reconciliation', type=Path)
    parser.add_argument('--prompt', type=Path)
    parser.add_argument('--infer', action='store_true')
    parser.add_argument('--key-file')
    args = parser.parse_args()
    if args.infer:
        infer(args.output, args.key_file)
    else:
        if args.reconciliation is None or args.prompt is None:
            parser.error('Preparation requires reconciliation and prompt')
        prepare(args.output, args.reconciliation, args.prompt)
