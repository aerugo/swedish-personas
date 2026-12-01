"""Check selector0.4's actual development run, replay lineage and changed meaning."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
from rich_pipeline import StageRunner, parse_json
from rich_salience import anchor_selection, passage_selection, prompt_selection


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--run', type=Path, required=True)
    args = ap.parse_args(); run = args.run
    prior = ROOT / 'artifacts/rich/religious_practice30_pilot'
    old = {p['id']: p for p in map(json.loads, (prior / 'profiles.jsonl').read_text().splitlines())}
    rows = {r['id']: r for r in read(run / 'sampled.json')}
    profiles = list(map(json.loads, (run / 'profiles.jsonl').read_text().splitlines()))
    manifest = read(run / 'manifest.json'); changes = []
    assert len(profiles) == manifest['n'] == len(rows) > 0
    assert {p['id'] for p in profiles} == set(rows)
    assert read(run / 'failures.json') == []
    recovery = bool(manifest['generation_contract'].get('birth_chronology'))
    normalizations = []
    for p in profiles:
        row = rows[p['id']]
        anchors = anchor_selection(row, p['selected_components'], manifest['narrative_seed'])
        assert anchors == p['narrative_selection']['anchors']
        passages = passage_selection(p['id'], p['life_record'], anchors, manifest['narrative_seed'])
        assert passages == p['narrative_selection']['passages']
        if p['id'] in old:
            earlier = old[p['id']]
            assert earlier['base'] == p['base']
            assert earlier['initial_components'] == p['initial_components']
            assert earlier['selected_components'] == p['selected_components']
            old_candidates = {c['id']: c for c in earlier['narrative_selection']['anchors']['candidates']}
            changed = []
            for c in anchors['candidates']:
                if c != old_candidates[c['id']]:
                    assert c['id'] == 'sexual_orientation_self_description'
                    assert c['draw'] == old_candidates[c['id']]['draw']
                    changed.append({'id': c['id'], 'value': c['value'], 'old_q': old_candidates[c['id']]['inclusion_probability'],
                                    'new_q': c['inclusion_probability'], 'draw': c['draw'], 'selected': c['selected']})
            assert changed
            changes.append({'person_id': p['id'], 'changed_candidates': changed, 'other_candidates_equal': len(anchors['candidates'])-len(changed)})
        personality = next(a for a in p['selected_components'] if a['id'] == 'personality_bfas_aspects')
        assert len(personality['value']) == 10
        assert len(p['texts']) == 11 and all(p['texts'].values())
        assert 'sexual_orientation_self_description' in [c['id'] for c in prompt_selection(passages)]
        if recovery:
            from rich_birth_chronology import normalize_life
            folder = run / 'stages' / p['id']
            envelope = read(folder / 'life.attempt1.json')
            raw = parse_json(envelope['receipt']['text'])
            life, derived = normalize_life(raw, p['base'], p['selected_components'])
            assert life == p['life_record']
            assert read(folder / 'life.json')['validation_attempts'][0]['normalization'] == derived
            assert [(c['before'], c['after']) for c in derived] == [(33,31),(36,34)]
            source = Path(envelope['reused_from']['path'])
            assert source == (ROOT / 'artifacts/rich/identity_selection04_pilot/stages' / p['id'] / 'life.attempt1.json')
            assert read(source)['receipt'] == envelope['receipt']
            normalizations.append({'id': p['id'], 'changes': derived, 'raw_source_sha256': sha(source)})
    usage = {kind: {'responses': 0, 'prompt_tokens': 0, 'completion_tokens': 0, 'total_tokens': 0}
             for kind in ('new', 'replayed')}
    requests = []; headroom = []
    for path in sorted(run.glob('stages/*/*.attempt*.json')):
        envelope = read(path); stage, number = path.name.split('.attempt'); number = int(number.split('.')[0])
        replay = bool(envelope.get('reused_from'))
        budget = StageRunner.validate_saved_attempt(path.parent, path.parent.name, stage, number, envelope, require=not replay)
        if replay:
            assert stage in (('believability', 'temperament', 'work', 'life') if recovery else
                             ('believability', 'temperament', 'work')), stage
            assert budget is None
        else:
            assert budget['dispatch_allowed'] and not budget['messages_truncated'] and not budget['output_allowance_reduced']
            headroom.append(budget['estimated_headroom'])
        receipt = envelope['receipt']; bucket = usage['replayed' if replay else 'new']
        bucket['responses'] += 1
        for k in ('prompt_tokens', 'completion_tokens', 'total_tokens'):
            bucket[k] += receipt['usage'][k]
        if stage == 'prose':
            assert receipt['request']['max_tokens'] == 8192 and not replay
        if stage == 'life':
            assert replay == recovery
        requests.append({'path': str(path.relative_to(run)), 'sha256': sha(path), 'replayed': replay})
    for relative, expected in manifest['source_code_hashes'].items():
        assert sha(run / 'code_snapshot' / relative) == expected
    result = {'changes': changes, 'usage': usage, 'requests': requests, 'birth_derivations': normalizations,
              'minimum_new_context_headroom': min(headroom),
              'profiles_sha256': sha(run / 'profiles.jsonl'), 'manifest_sha256': sha(run / 'manifest.json'),
              'scope': 'Exact selection, fixed-person replay, dispatch and token checks; separate reading assesses meaning and prose.'}
    (run / 'mechanical_verification.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='requests'},ensure_ascii=False))


if __name__ == '__main__':
    main()
