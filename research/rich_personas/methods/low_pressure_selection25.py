"""Research-only fixed-life Gemma writer comparison; no production policy mutation."""
import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
from inference_client import GroundedClient, NVIDIA_URL
import rich_salience
from rich_pipeline import source_code_hashes, write_person_prose
from rich_styleguide import build_payload, system_prompt, contract

SOURCE = ROOT / 'artifacts/rich/gemma_reliability24_fresh3'
OUTPUT = ROOT / 'artifacts/rich/gemma_low_pressure25_fixed2'
PLAN = ROOT / 'research/rich_personas/methods/LOW_PRESSURE_SELECTION25_PLAN_2026-11-29.md'
IDS = ('e48a2cc6f4c1d5b9132e494fe39b6f14', 'bb5ca2fa9dc5aaedc7a68cdfeaf8d0d4')
MODEL = 'nvidia/google/gemma-4-31b-it'
POLICY_DIFF = {'common_probability': 0.15, 'rarity_increment': 0.75,
               'rarity_scale': 0.25, 'passage_probabilities':
               {'central': 0.90, 'supporting': 0.40, 'incidental': 0.20, 'unspecified': 0.52}}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(',', ':')).encode()).hexdigest()


def save_exact(path, value):
    raw = json.dumps(value, ensure_ascii=False, indent=2) + '\n'
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_text() != raw:
            raise ValueError('Prepared input changed; preserve previous comparison: ' + str(path))
    else:
        path.write_text(raw)


def prepare():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    samples = {r['id']: r for r in json.loads((SOURCE / 'sampled.json').read_text())}
    originals = {r['id']: r for r in map(json.loads, (SOURCE / 'profiles.jsonl').read_text().splitlines())}
    assert set(IDS) == set(originals)
    assert hashlib.sha256(system_prompt('swedish-guide-v1').encode()).hexdigest() == contract()['prompt_sha256']
    baseline_policy = copy.deepcopy(rich_salience.POLICY)
    prepared = {}
    for ident in IDS:
        row, profile = samples[ident], originals[ident]
        selected, life = profile['selected_components'], profile['life_record']
        old_a = rich_salience.anchor_selection(row, selected, variant_seed=0)
        old_p = rich_salience.passage_selection(ident, life, old_a, variant_seed=0)
        assert old_a == profile['narrative_selection']['anchors']
        assert old_p == profile['narrative_selection']['passages']
        old_payload = build_payload(row['base'], selected, life, old_a, old_p,
            established_work=profile.get('established_work'), entrypoint=profile.get('entrypoint_plan'),
            precise=True, scope_clarifications=True)
        old_request = json.loads((SOURCE / 'stages' / ident / 'prose.dispatch1.json').read_text())['request']
        assert old_request['messages'][0]['content'] == system_prompt('swedish-guide-v1')
        assert json.loads(old_request['messages'][1]['content']) == old_payload
        for key, value in POLICY_DIFF.items():
            rich_salience.POLICY[key] = copy.deepcopy(value)
        try:
            new_a = rich_salience.anchor_selection(row, selected, variant_seed=0)
            new_p = rich_salience.passage_selection(ident, life, new_a, variant_seed=0)
            payload = build_payload(row['base'], selected, life, new_a, new_p,
                established_work=profile.get('established_work'), entrypoint=profile.get('entrypoint_plan'),
                precise=True, scope_clarifications=True)
        finally:
            rich_salience.POLICY.clear()
            rich_salience.POLICY.update(copy.deepcopy(baseline_policy))
        assert payload['givna_forhallanden'] == old_payload['givna_forhallanden']
        assert payload['statistiska_ramar'] == old_payload['statistiska_ramar']
        assert {d['id']: d['text'] for d in payload['berattelsematerial']} == {d['id']: d['text'] for d in old_payload['berattelsematerial']}
        assert len(new_a['selected']) < len(old_a['selected'])
        assert len(new_p['selected']) < len(old_p['selected'])
        record = {'id': ident, 'name': profile['base']['name'],
                  'source_profile_sha256': sha(SOURCE / 'profiles' / (ident + '.json')),
                  'source_prose_request_sha256': old_request['request_sha256'] if 'request_sha256' in old_request else digest(old_request),
                  'base_sha256': digest(profile['base']), 'components_sha256': digest(selected),
                  'life_sha256': digest(life), 'work_sha256': digest(profile.get('established_work')),
                  'entrypoint_sha256': digest(profile.get('entrypoint_plan')),
                  'original_anchor_count': len(old_a['selected']), 'variant_anchor_count': len(new_a['selected']),
                  'original_passage_count': len(old_p['selected']), 'variant_passage_count': len(new_p['selected']),
                  'original_selected_anchors': [x['id'] for x in old_a['selected']],
                  'variant_selected_anchors': [x['id'] for x in new_a['selected']],
                  'original_selected_passages': [x['id'] for x in old_p['selected']],
                  'variant_selected_passages': [x['id'] for x in new_p['selected']],
                  'variant_anchor_plan': new_a, 'variant_passage_plan': new_p,
                  'variant_payload': payload, 'variant_payload_sha256': digest(payload)}
        save_exact(OUTPUT / 'inputs' / (ident + '.json'), record)
        prepared[ident] = (row, profile, new_a, new_p)
    manifest = {'role': 'development_fixed_life_writer_comparison', 'production_integration': False,
                'declared_plan_sha256': sha(PLAN), 'source_manifest_sha256': sha(SOURCE / 'manifest.json'),
                'source_profiles_jsonl_sha256': sha(SOURCE / 'profiles.jsonl'),
                'model': MODEL, 'endpoint': NVIDIA_URL, 'writer_contract': contract(integrated=True),
                'baseline_policy_sha256': digest(baseline_policy), 'variant_policy_diff': POLICY_DIFF,
                'source_code_hashes': source_code_hashes(ROOT), 'ids': list(IDS),
                'new_inference_required': True, 'reuse_run': None}
    save_exact(OUTPUT / 'manifest.json', manifest)
    print(json.dumps({'prepared': len(prepared), 'counts': {i: [len(p[2]['selected']), len(p[3]['selected'])] for i, p in prepared.items()}}))
    return prepared


def infer(key_file):
    prepared = prepare()
    client = GroundedClient(MODEL, key_file=key_file)
    completed, failures = [], []
    for ident in IDS:
        row, profile, anchors, passages = prepared[ident]
        try:
            result = write_person_prose(row, profile['selected_components'], profile['life_record'],
                OUTPUT, client, narrative_seed=0, writer_style='swedish-guide-v1',
                anchors=anchors, passages=passages, established_work=profile.get('established_work'),
                entrypoint=profile.get('entrypoint_plan'), precise=True, writer_brief='full')
            completed.append({'id': ident, 'name': profile['base']['name'], **result})
            save_exact(OUTPUT / 'profiles' / (ident + '.json'), completed[-1])
            print(json.dumps({'completed': ident, 'words': sum(len(x.split()) for x in result['texts'].values())}), flush=True)
        except Exception as error:
            failures.append({'id': ident, 'error': str(error)})
            save_exact(OUTPUT / 'failures' / (ident + '.json'), failures[-1])
            print(json.dumps({'failed': ident, 'error': str(error)}), flush=True)
    save_exact(OUTPUT / 'summary.json', {'completed': [x['id'] for x in completed], 'failures': failures,
                                         'complete_count': len(completed), 'expected_count': len(IDS)})
    if failures:
        raise SystemExit(1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--infer', action='store_true')
    parser.add_argument('--key-file')
    args = parser.parse_args()
    if args.infer:
        if not args.key_file:
            parser.error('--infer requires --key-file')
        infer(args.key_file)
    else:
        prepare()
