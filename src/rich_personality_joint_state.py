"""Versioned research state for the calibrated occupation/history joint.

This is an explicit interface, not a new production recipe. Fixed-history and
new-history routes share a model but cannot be interchanged on restoration.
All subsequent history probabilities use the saved unrounded domain draw.
The existing ten-aspect adapter still conditions on rounded domain scores;
changing that bridge is a separate model change, not a serialization fix.
"""
import copy
import hashlib
import platform
import random
from pathlib import Path

import rich_personality_aspects as aspects
from rich_crime_history import PARENT, FRAUD
from rich_personality import TRAITS
from rich_personality_history import CalibratedHistoryLink, finite, group_moments
from rich_personality_joint import digest

VERSION = 'personality-history-joint-state-0.1'
SPEC_VERSION = 'unassigned-history-marginals-0.1'
SOURCE_KEYS = ('id', 'label_sv', 'unit', 'eligible_population', 'source_ids',
               'origin', 'reference_year', 'reference_period', 'notes', 'narrative_policy')
DISTRIBUTION_KEYS = ('target_probabilities', 'empirical_probabilities', 'raw_percent',
                     'conditioning', 'source_cells', 'source_locator',
                     'probability_basis', 'prior_odds_multiplier')
SPEC_KEYS = {'version', 'parent_target', 'subset_target', 'source_ids', 'origin',
             'reference_period', 'source_cells_sha256', 'conditioning_sha256', 'source_frame'}
DEPENDENCIES = ('rich_personality_joint_state.py', 'rich_personality.py',
                'rich_personality_joint.py', 'rich_personality_history.py',
                'rich_personality_aspects.py')


def marginal_specification(bundle):
    """Extract source/model information only; discard draws and observed values."""
    entries = bundle.get('assignments', [])
    if len(entries) != 2 or {a.get('id') for a in entries} != {PARENT, FRAUD}:
        raise ValueError('Expected a complete parent/subset source bundle')
    by_id = {a['id']: a for a in entries}
    frame = []
    for ident in (PARENT, FRAUD):
        a = by_id[ident]
        frame.append({**{k: copy.deepcopy(a[k]) for k in SOURCE_KEYS},
                      'distribution': {k: copy.deepcopy(a['distribution'][k]) for k in DISTRIBUTION_KEYS}})
    parent, subset = frame
    result = {'version': SPEC_VERSION,
        'parent_target': parent['distribution']['target_probabilities']['yes'],
        'subset_target': subset['distribution']['target_probabilities']['yes'],
        'source_ids': copy.deepcopy(parent['source_ids']), 'origin': parent['origin'],
        'reference_period': parent['reference_period'],
        'source_cells_sha256': digest([a['distribution']['source_cells'] for a in frame]),
        'conditioning_sha256': digest(parent['distribution']['conditioning']),
        'source_frame': frame}
    validate_specification(result)
    return result


def validate_specification(spec):
    if not isinstance(spec, dict) or set(spec) != SPEC_KEYS or spec['version'] != SPEC_VERSION:
        raise ValueError('Expected a versioned unassigned marginal specification')
    p, f = (finite(spec[k], k) for k in ('parent_target', 'subset_target'))
    if not 0 <= f <= p <= 1:
        raise ValueError('Invalid parent/subset targets')
    frame = spec['source_frame']
    if not isinstance(frame, list) or len(frame) != 2:
        raise ValueError('Source frames missing')
    for a, ident, target in zip(frame, (PARENT, FRAUD), (p, f)):
        if set(a) != set(SOURCE_KEYS) | {'distribution'} or a['id'] != ident:
            raise ValueError('Unsupported source frame or assigned outcome in specification')
        d = a['distribution']
        if set(d) != set(DISTRIBUTION_KEYS):
            raise ValueError('Unsupported distribution frame or sampled outcome in specification')
        expected = {'yes': target, 'no': 1-target}
        if d['target_probabilities'] != expected or any(type(v) not in (float, int) for v in d['target_probabilities'].values()):
            raise ValueError('Source target differs from marginal target')
        for key in ('source_ids', 'origin', 'reference_period'):
            if not a[key] or a[key] != spec[key]:
                raise ValueError('Incompatible source definitions: ' + key)
    if frame[0]['unit'] != 'person' or frame[1]['unit'] != 'person':
        raise ValueError('History must use a person denominator')
    if any(frame[0][k] != frame[1][k] for k in ('reference_year', 'eligible_population')):
        raise ValueError('Incompatible parent/subset population frame')
    if frame[0]['distribution']['conditioning'] != frame[1]['distribution']['conditioning']:
        raise ValueError('Incompatible parent/subset conditioning')
    if digest([a['distribution']['source_cells'] for a in frame]) != spec['source_cells_sha256']:
        raise ValueError('Source cell hash differs')
    if digest(frame[0]['distribution']['conditioning']) != spec['conditioning_sha256']:
        raise ValueError('Source window/conditioning hash differs')
    digest(spec)  # Strict finite JSON; never persist NaN or infinity.


def rounded(domains):
    return {t: int(round(max(20, min(80, 50+10*v)))) for t, v in zip(TRAITS, domains)}


class JointHistoryState:
    """Construct and fully reconstruct one eligible person's joint draw."""
    def __init__(self, history_sampler, aspect_model=None):
        # Freeze mutable caller models once. No global RNG or source mutation.
        self._sampler = copy.deepcopy(history_sampler)
        self._aspects = copy.deepcopy(aspect_model or aspects.load_model())
        joint = self._sampler.joint
        if not joint.strength:
            raise ValueError('Occupation-zero fallback needs its own latent-state contract')
        self._links = {}
        self._model = {'occupation': copy.deepcopy(joint.receipt),
            'history': copy.deepcopy(self._sampler.receipt),
            'max_proposals': self._sampler.max_proposals,
            'domain_calibration_sha256': digest(joint.cells),
            'history_mapping_sha256': digest(self._sampler.mapping),
            'aspect_model_sha256': digest(self._aspects),
            'aspect_bridge': 'existing adapter conditions on rounded/clipped domain T scores',
            'implementation_sha256': {name: hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
                                      for name in DEPENDENCIES},
            'runtime': {'implementation': platform.python_implementation(), 'python': platform.python_version(),
                        'rng': 'Python random.Random; ID-keyed independent streams'}}

    def _context(self, base, seed, spec):
        if type(seed) is not int or not isinstance(base.get('uuid'), str) or not base['uuid']:
            raise ValueError('Explicit integer seed and person UUID required')
        validate_specification(spec)
        resolved, reason = self._sampler.joint.resolve(base)
        if resolved is None or not 20 <= base['age'] <= 64:
            raise ValueError('Outside research joint-state scope: ' + str(reason or 'age'))
        key = (resolved, spec['parent_target'])
        if key not in self._links:
            mean, covariance, _ = group_moments(self._sampler.joint, resolved)
            self._links[key] = CalibratedHistoryLink(spec['parent_target'], mean, covariance,
                self._sampler.mapping, self._sampler.coefficient*self._sampler.strength)
        return resolved, self._links[key]

    def _q0(self, base, seed, resolved):
        values = self._sampler.joint.latent(*resolved, seed, base['uuid'])
        values[4] *= -1
        return values

    def _state(self, base, seed, spec, resolved, link, domains, profile, route,
               outcomes, fixed_hash, route_receipt, streams):
        if len(domains) != 5 or rounded(domains) != profile['scores']:
            raise ValueError('Latent draw differs from public domain scores')
        domains = [finite(v, 'latent domain') for v in domains]
        if outcomes[FRAUD] == 'yes' and outcomes[PARENT] != 'yes':
            raise ValueError('Subset outcome exceeds parent')
        for ident, target in ((PARENT, spec['parent_target']), (FRAUD, spec['subset_target'])):
            if outcomes[ident] not in ('yes', 'no') or (target == 0 and outcomes[ident] == 'yes') or (target == 1 and outcomes[ident] == 'no'):
                raise ValueError('Outcome conflicts with structural target')
        ap = aspects.sample(base, seed, profile, self._aspects)
        state = {'version': VERSION, 'production_active': False, 'route': route,
            'person_uuid': base['uuid'], 'seed': seed, 'base_sha256': digest(base),
            'fixed_history_sha256': fixed_hash, 'source_specification': copy.deepcopy(spec),
            'model': copy.deepcopy(self._model), 'conditioning_cell': list(resolved),
            'domain_order': list(TRAITS), 'latent_domains': domains,
            'latent_scale': 'unrounded standardized domains; neuroticism reverses source EMOS',
            'public_domain_scores': dict(profile['scores']),
            'personality_profile_sha256': digest(profile), 'aspect_receipt': ap,
            'outcomes': {ident: {'value': value, 'status': 'fixed' if route == 'fixed_history' else 'new_draw'}
                         for ident, value in outcomes.items()},
            'subset_policy': 'P(subset=yes | parent=yes)=source subset/parent; no extra personality effect',
            'calibration': link.receipt(),
            'parent_likelihood_at_domains': link.probability(domains),
            'rng_streams': {**streams, 'aspects': ap['rng_scope']},
            'route_receipt': copy.deepcopy(route_receipt)}
        # This checksum detects ordinary damage; restore below replays the model.
        return {**state, 'state_sha256': digest(state)}

    def fixed(self, base, seed, history):
        spec = marginal_specification(history)
        resolved, link = self._context(base, seed, spec)
        by_id = {a['id']: a for a in history['assignments']}
        result = self._sampler.sample(base, seed, history)
        if result['receipt']['status'] not in ('conditioned_research', 'unchanged_independent'):
            raise ValueError('A fallback is not a linked joint state')
        domains = result.get('latent_domains')
        if domains is None:
            domains = self._q0(base, seed, resolved)
        streams = {'domains': f"rich-personality:{seed}:{base['uuid']}",
            'history_acceptance': f"history-conditioning:{seed}:{base['uuid']}:{digest(self._sampler.receipt)}",
            'outcomes': 'fixed; no new outcome RNG consumed'}
        return self._state(base, seed, spec, resolved, link, domains, result['profile'],
            'fixed_history', {ident: by_id[ident]['value'] for ident in (PARENT, FRAUD)},
            digest(history), result['receipt'], streams)

    def new(self, base, seed, spec):
        resolved, link = self._context(base, seed, spec)
        domains = self._q0(base, seed, resolved)
        profile = self._sampler.joint.sample(base, seed)
        parent_scope = f"history-forward-parent:{seed}:{base['uuid']}"
        subset_scope = f"history-forward-subset:{seed}:{base['uuid']}"
        u, v = random.Random(parent_scope).random(), random.Random(subset_scope).random()
        parent = u < link.probability(domains)
        ratio = spec['subset_target']/spec['parent_target'] if spec['parent_target'] else 0
        subset = v < (ratio if parent else 0)
        return self._state(base, seed, spec, resolved, link, domains, profile, 'new_history',
            {PARENT: 'yes' if parent else 'no', FRAUD: 'yes' if subset else 'no'}, None,
            {'uniforms': {'parent': u, 'subset': v}, 'subset_given_parent_yes': ratio,
             'subset_probability_at_parent': ratio if parent else 0},
            {'domains': f"rich-personality:{seed}:{base['uuid']}",
             'parent': parent_scope, 'subset': subset_scope})

    def restore(self, state, base, seed, *, fixed_history=None, specification=None):
        """Require external anchors and replay; a rehashed edit is still rejected."""
        if (fixed_history is None) == (specification is None):
            raise ValueError('Provide exactly one external fixed history or unassigned specification')
        if not isinstance(state, dict) or state.get('version') != VERSION:
            raise ValueError('Unsupported joint-state version')
        unsigned = {k: v for k, v in state.items() if k != 'state_sha256'}
        if digest(unsigned) != state.get('state_sha256'):
            raise ValueError('Joint-state checksum differs')
        expected = (self.fixed(base, seed, fixed_history) if fixed_history is not None
                    else self.new(base, seed, specification))
        if digest(state) != digest(expected):
            raise ValueError('Joint state differs from reconstructed model/anchors/draw')
        return expected

    def probability(self, state, base, seed, **anchors):
        """Checked likelihood at the latent draw, never a rescore of display values.

        With a fixed history this is the joint-model likelihood, not permission
        to redraw the known outcome. Additional outcomes need their own model.
        """
        return self.restore(state, base, seed, **anchors)['parent_likelihood_at_domains']

    def from_generation_row(self, row):
        """Recover a state from an existing opt-in generator row without editing it."""
        from rich_personality_history_integration import history_bundle, bundle
        components = row['components']
        history = history_bundle(components['assignments'])
        state = self.fixed(row['base'], row['seed'], history)
        if state['route_receipt'] != components.get('personality_history_receipt'):
            raise ValueError('Generation row has a different history model/draw')
        if state['personality_profile_sha256'] != digest(components.get('personality_receipt')):
            raise ValueError('Generation row has a different domain profile')
        # Integration adds source IDs and upstream receipts to the raw aspect
        # draw. Rebuild that exact enrichment instead of dropping those checks.
        expected = bundle(row['base'], row['seed'], self._sampler,
                          components['assignments'], self._aspects)
        for key in ('aspect_receipt', 'personality_joint_receipt'):
            if digest(components.get(key)) != digest(expected[key]):
                raise ValueError('Generation row has a different ' + key)
        for ident, scores in (('personality_big_five', state['public_domain_scores']),
                              ('personality_bfas_aspects', state['aspect_receipt']['scores'])):
            assigned = [a['value'] for a in components['assignments'] if a['id'] == ident]
            if assigned != [scores]:
                raise ValueError('Generation assignments differ from joint state')
        if [a for a in components['assignments'] if a['id'] in ('personality_big_five', 'personality_bfas_aspects')] != expected['assignments']:
            raise ValueError('Generation assignment provenance differs from joint state')
        return state
