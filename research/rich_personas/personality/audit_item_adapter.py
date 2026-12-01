
import sys
from pathlib import Path

# Explicit research entry point; archived modules are outside the current src tree.
sys.path[:0] = [str(Path(__file__).resolve().parents[3]),
                str(Path(__file__).resolve().parents[3] / "src")]
import hashlib
import json

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
from experiments.archive import rich_personality_items as adapter
import item_tendency as fitted


def main():
    bundle = adapter.load_bundle()
    profiles = [json.loads(s) for s in (ROOT / 'artifacts/rich/gemma_current30_fresh20_verified/profiles.jsonl').read_text().splitlines()]
    hashes = [adapter.digest(p) for p in profiles]
    max_error = 0.
    for block in bundle['blocks']:
        for fit, column in zip(block['fits'], block['target_columns']):
            for value in (-1.5, 0., 1.5):
                x = [value] * 10
                row = adapter.response(fit, x, 0., bundle['items'][column])
                expected = fitted.probabilities(np.array([x]), np.array(fit['beta']), np.array(fit['cuts']))[0]
                max_error = max(max_error, float(np.max(np.abs(expected - row['conditional_keyed_probabilities']))))
    assert max_error < 1e-12
    changes = {str(b): [] for b in (1., .8, 0.)}
    eligible, ineligible, patterns, attention_counts, count = [], [], set(), set(), 0
    for p in profiles:
        if not 18 <= p['base']['age'] <= 90:
            assert adapter.sample(p, 0, bundle=bundle)['status'] == 'ineligible'
            ineligible.append(p['id']); continue
        eligible.append(p['id'])
        for seed in range(200):
            draws = {b: adapter.sample(p, seed, bridge=b, bundle=bundle) for b in (1., .8, 0.)}
            base = draws[1.]
            key = tuple(x['keyed_response'] for x in base['items'])
            patterns.add((p['id'], base['block'], key)); attention_counts.add(len(base['selected_columns']))
            for b, d in draws.items():
                assert d['original_aspect_scores'] == base['original_aspect_scores']
                assert d['selected_columns'] == base['selected_columns'] and d['block'] == base['block']
                assert len(set(d['selected_columns'])) == len(d['selected_columns']) < 20
                for item in d['items']:
                    assert 1 <= item['raw_agreement_response'] <= 5
                    assert abs(sum(item['conditional_keyed_probabilities']) - 1) < 1e-12
                changes[str(b)].extend(abs(a['keyed_response'] - c['keyed_response']) for a, c in zip(base['items'], d['items']))
                count += 1
    assert [adapter.digest(p) for p in profiles] == hashes
    result = {'status': 'passed', 'eligible_ids': eligible, 'ineligible_ids': ineligible,
              'scenarios': [1., .8, 0.], 'draws': count, 'seeds_per_eligible_person': 200,
              'observed_attention_counts': sorted(attention_counts), 'distinct_identity_block_response_patterns': len(patterns),
              'probability_reference_comparisons': 300, 'max_probability_error': max_error,
              'mean_absolute_keyed_response_change': {b: float(np.mean(v)) for b, v in changes.items()},
              'original_records_unchanged': True, 'model_bundle_sha256': bundle['bundle_sha256'],
              'interpretation': 'Sensitivity on familiar profiles; no scenario is estimated as correct and no population validity follows',
              'source_sha256': hashlib.sha256((ROOT / 'artifacts/rich/gemma_current30_fresh20_verified/profiles.jsonl').read_bytes()).hexdigest(),
              'code_sha256': {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path(__file__), ROOT / 'experiments/archive/rich_personality_items.py', HERE / 'ITEM_PERSONA_PLAN_2026-11-30.md']}}
    output = ROOT / 'artifacts/rich/bfas_item_adapter_v1/audit.json'; output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('eligible_ids','ineligible_ids','code_sha256')}))


if __name__ == '__main__': main()
