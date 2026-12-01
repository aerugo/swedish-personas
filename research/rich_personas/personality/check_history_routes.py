"""Bounded preflight of the research forward route; no production dependency."""
import copy
import json
import random
from audit_history_routes import (
    PopulationSampler, from_population_sampler, JointPersonalitySampler,
    CrimeHistorySampler, HistoryPersonalitySampler, ForwardHistoryDraw,
    specification, expected_features, feature_labels, TRAITS, SEED,
    ASSUMPTIONS, EFFECT_ID, HERE,
)


def main():
    population = PopulationSampler()
    weights, target = from_population_sampler(population)
    joint = JointPersonalitySampler(weights, strength=1, target_scope=target['target_scope'])
    crime = CrimeHistorySampler(transport='nearest_cohort')
    mapping = json.loads((HERE / 'history_measurement_mappings_2026-11-29.json').read_text())['mappings']['kandler2019']
    reverse = HistoryPersonalitySampler(joint, mapping, coefficient=-.15, strength=1,
        effect_source=EFFECT_ID, assumptions=ASSUMPTIONS)
    forward = ForwardHistoryDraw(reverse)
    for i in range(1000):
        base = population.sample_one(SEED, i)
        resolved, _ = joint.resolve(base)
        if not resolved or not 20 <= base['age'] <= 64:
            continue
        bundle = crime.sample(base, random.Random('preflight'))
        if bundle['assignments']:
            break
    else:
        raise AssertionError('No eligible fixture')
    spec = specification(bundle)
    before = copy.deepcopy([base, bundle, spec])
    a = forward.draw(base, SEED, spec)
    assert a == forward.draw(base, SEED, spec)
    assert before == [base, bundle, spec]
    link = forward.links[(resolved, spec['parent_target'])]
    reference, error = expected_features(joint, resolved, link, spec['subset_target'] / spec['parent_target'])
    assert error < 1e-8 and len(reference) == len(feature_labels(TRAITS))
    for parent, subset in ((0, 0), (1, 0), (1, 1)):
        d = forward.draw(base, SEED, {**spec, 'parent_target': parent, 'subset_target': subset})
        assert (d['history'], d['fraud']) == (parent, subset)
    for invalid in ({**spec, 'value': 'yes'}, {**spec, 'subset_target': 1.01}, {**spec, 'parent_target': True}):
        try:
            forward.draw(base, SEED, invalid)
        except ValueError:
            pass
        else:
            raise AssertionError('Invalid specification accepted')
    other = copy.deepcopy(bundle)
    for item in other['assignments']:
        item['value'] = 'yes' if item['value'] == 'no' else 'no'
    assert specification(other) == spec
    try:
        forward.draw({**base, 'age': 84}, SEED, spec)
    except ValueError:
        pass
    else:
        raise AssertionError('Out-of-scope forward draw accepted')
    print(json.dumps({'preflight': 'pass', 'eligible_base_index': i,
        'feature_count': len(reference), 'quadrature_error': error,
        'checks': ['actual q0 scores', 'determinism', 'unchanged inputs', 'independent expected rate',
            'structural targets', 'reject assigned/invalid specification',
            'parameter extraction independent of sampled values', 'scope rejection']}))


if __name__ == '__main__':
    main()
