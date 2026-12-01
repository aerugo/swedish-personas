"""Post-run check separating rounding error from clipping in the saved draws."""
import json
from collections import Counter
from audit_history_routes import (OUT, ARMS, PopulationSampler, from_population_sampler,
    JointPersonalitySampler, CalibratedHistoryLink, group_moments, HERE, write)


def main():
    weights, target = from_population_sampler(PopulationSampler())
    joint = JointPersonalitySampler(weights, strength=1, target_scope=target['target_scope'])
    manifest = json.loads((OUT / 'manifest.json').read_text())
    assert joint.receipt == manifest['occupation_receipt']
    mappings = json.loads((HERE / 'history_measurement_mappings_2026-11-29.json').read_text())['mappings']
    co = next(e for e in json.loads((HERE / 'crime_relationship_extraction_2026-11-29.json').read_text())['effects'] if e['domain'] == 'CO')
    specs = json.loads((OUT / 'specifications.json').read_text())
    caches = {a: {} for a in ARMS}
    counts = {a: Counter() for a in ARMS}
    gaps = {'clipped': [], 'not_clipped': []}
    for line in (OUT / 'cohort.jsonl').open():
        row = json.loads(line)
        resolved, spec = tuple(row['conditioning_cell']), specs[row['specification_sha256']]
        for arm, (mapping, strength) in ARMS.items():
            d, zero = (row['scenarios'][a]['forward'] for a in (arm, 'zero'))
            for outcome in ('history', 'fraud'):
                counts[arm][outcome + '_changed_vs_zero'] += d[outcome] != zero[outcome]
            key = (resolved, spec['parent_target'])
            if key not in caches[arm]:
                mean, cov, _ = group_moments(joint, resolved)
                caches[arm][key] = CalibratedHistoryLink(spec['parent_target'], mean, cov,
                    mappings[mapping], strength * co['b_log_odds'])
            link = caches[arm][key]
            gap = abs(d['probability'] - link.probability([(v - 50) / 10 for v in d['scores']]))
            gaps['clipped' if any(abs(v) > 3 for v in d['domains']) else 'not_clipped'].append(gap)
    result = {'scope': 'Post-run diagnostic of the predeclared rounded-score comparison; not an additional acceptance gate.',
        'forward_outcome_changes_against_zero_scenario': {k: dict(v) for k, v in counts.items()},
        'absolute_probability_gap_using_rounded_clipped_scores': {
            k: {'n': len(v), 'max': max(v), 'mean': sum(v) / len(v)} for k, v in gaps.items()},
        'interpretation': 'Keep the unrounded joint draw or reconstruct it exactly from receipts. Public T scores alone do not specify the same outcome likelihood; largest differences here involve score clipping.'}
    write(OUT / 'rounding_diagnostic.json', result)
    print(json.dumps(result))


if __name__ == '__main__':
    main()
