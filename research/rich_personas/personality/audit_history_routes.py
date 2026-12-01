"""Two-order development audit of the existing personality/history joint.

No production dispatch or new empirical coefficients. The forward path below
draws a NEW history from a marginal specification, never edits a fixed history.
"""
import copy
import hashlib
import json
import math
import random
import sys
import time
import traceback
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from grounded_population import PopulationSampler
from rich_crime_history import CrimeHistorySampler, PARENT, FRAUD
from rich_personality import TRAITS
import rich_personality_aspects as aspects
from rich_personality_history import CalibratedHistoryLink, HistoryPersonalitySampler, group_moments
from rich_personality_history_integration import ASSUMPTIONS, EFFECT_ID
from rich_personality_joint import JointPersonalitySampler, digest
from rich_personality_target import from_population_sampler

VERSION = 'history-route-development-0.1'
SEED, N, ASPECT_N = 20261129101, 50_000, 2048
OUT = ROOT / 'artifacts/rich/history_route_numeric_v1'
ARMS = {
    'zero': ('kandler2019', 0), 'kandler_half': ('kandler2019', .5),
    'kandler_reference': ('kandler2019', 1), 'schafer_reference': ('schäfer2019', 1),
}
SPEC_KEYS = {'parent_target', 'subset_target', 'source_ids', 'origin',
             'reference_period', 'source_cells_sha256', 'conditioning_sha256'}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n')


def specification(bundle):
    """Extract ONLY model/source parameters; sampled values do not pass through."""
    entries = bundle['assignments']
    if len(entries) != 2 or {a['id'] for a in entries} != {PARENT, FRAUD}:
        raise ValueError('Expected complete source parent/subset bundle')
    p, f = ({a['id']: a for a in entries}[ident] for ident in (PARENT, FRAUD))
    for key in ('origin', 'reference_period', 'source_ids'):
        if p[key] != f[key]:
            raise ValueError('Incompatible parent/subset source definitions')
    if p['distribution']['conditioning'] != f['distribution']['conditioning']:
        raise ValueError('Incompatible parent/subset observation frame')
    return {
        'parent_target': p['distribution']['target_probabilities']['yes'],
        'subset_target': f['distribution']['target_probabilities']['yes'],
        'source_ids': copy.deepcopy(p['source_ids']), 'origin': p['origin'],
        'reference_period': p['reference_period'],
        'source_cells_sha256': digest([a['distribution']['source_cells'] for a in (p, f)]),
        'conditioning_sha256': digest(p['distribution']['conditioning']),
    }


class ForwardHistoryDraw:
    """Research counterpart of the existing fixed-history conditional sampler."""
    def __init__(self, reverse):
        self.reverse = reverse
        self.links = {}

    def draw(self, base, seed, spec):
        if set(spec) != SPEC_KEYS:
            raise ValueError('Expected unassigned marginal specification, not an existing outcome')
        p, f = spec['parent_target'], spec['subset_target']
        if any(type(v) not in (float, int) or not math.isfinite(v) for v in (p, f)) or not 0 <= f <= p <= 1:
            raise ValueError('Invalid parent/subset target probabilities')
        if not spec['source_ids'] or not spec['origin'] or not spec['reference_period']:
            raise ValueError('Source definition required')
        joint = self.reverse.joint
        resolved, reason = joint.resolve(base)
        if resolved is None or not 20 <= base['age'] <= 64:
            raise ValueError('Outside research scope: ' + str(reason or 'age'))
        key = (resolved, p)
        if key not in self.links:
            mean, covariance, _ = group_moments(joint, resolved)
            self.links[key] = CalibratedHistoryLink(p, mean, covariance,
                self.reverse.mapping, self.reverse.coefficient * self.reverse.strength)
        link = self.links[key]
        domains = joint.latent(*resolved, seed, base['uuid'])
        domains[4] *= -1  # Source emotional stability -> public neuroticism.
        profile = joint.sample(base, seed)
        expected_scores = {t: int(round(max(20, min(80, 50 + 10 * v)))) for t, v in zip(TRAITS, domains)}
        if profile['scores'] != expected_scores:
            raise ValueError('Forward q0 draw differs from actual occupation sampler')
        probability = link.probability(domains)
        parent_scope = f'history-forward-parent:{seed}:{base["uuid"]}'
        subset_scope = f'history-forward-subset:{seed}:{base["uuid"]}'
        parent_u, subset_u = random.Random(parent_scope).random(), random.Random(subset_scope).random()
        y = int(parent_u < probability)
        conditional_subset = f / p if p else 0
        subset_probability = conditional_subset if y else 0
        sub = int(subset_u < subset_probability)
        return {
            'profile': profile, 'latent_domains': domains, 'history': y, 'fraud': sub,
            'receipt': {
                **self.reverse.receipt, **link.receipt(), 'route_version': VERSION,
                'route': 'new_history_after_unrounded_domains', 'production_active': False,
                'specification_sha256': digest(spec), 'base_sha256': digest(base),
                'probability_at_domains': probability, 'subset_given_parent_yes': conditional_subset,
                'subset_probability_at_parent': subset_probability,
                'uniforms': {'parent': parent_u, 'subset': subset_u},
                'rng_scopes': {'parent': parent_scope, 'subset': subset_scope},
                'fraud_policy': 'Source nested ratio; no additional effect given parent history',
            },
        }


def features(x, y, f, second=True):
    """Mass, marginal moments and outcome/personality joint moments."""
    x, y, f = np.asarray(x), np.asarray(y), np.asarray(f)
    pairs = [(i, j) for i in range(x.shape[1]) for j in range(i, x.shape[1])]
    raw = np.column_stack([x[:, i] * x[:, j] for i, j in pairs])
    blocks = [y[:, None], f[:, None], x, raw, y[:, None] * x, f[:, None] * x]
    if second:
        blocks += [y[:, None] * raw, f[:, None] * raw]
    return np.column_stack(blocks)


def feature_labels(names, second=True):
    products = [a + '*' + b for i, a in enumerate(names) for b in names[i:]]
    result = ['history', 'fraud'] + list(names) + products
    result += ['history*' + t for t in names] + ['fraud*' + t for t in names]
    if second:
        result += ['history*' + t for t in products] + ['fraud*' + t for t in products]
    return result


def difference(d, labels, estimates=None):
    d = np.asarray(d, dtype=float)
    value = d.mean(axis=0) if estimates is None else np.asarray(estimates)
    se = d.std(axis=0, ddof=1) / math.sqrt(len(d))
    z = np.divide(value, se, out=np.zeros_like(value), where=se > 0)
    zero_se_errors = [labels[i] for i in range(len(labels)) if se[i] == 0 and abs(value[i]) > 1e-12]
    return {'labels': labels, 'difference': value.tolist(), 'mc_standard_error': se.tolist(),
            'z': z.tolist(), 'max_abs_z': float(abs(z).max()),
            'zero_se_errors': zero_se_errors, 'pass': not zero_se_errors and float(abs(z).max()) <= 5}


def describe(x):
    a = np.asarray(x, dtype=float)
    return {'n': len(a), 'mean': a.mean(axis=0).tolist(),
            'sd': a.std(axis=0, ddof=1).tolist(), 'covariance': np.cov(a, rowvar=False).tolist(),
            'quantiles': {str(q): np.quantile(a, q, axis=0).tolist() for q in (.01, .05, .25, .5, .75, .95, .99)}}


def conditional_comparison(a, ya, b, yb, names):
    result = {}
    for value in (0, 1):
        ia, ib = ya == value, yb == value
        ma, mb = a[ia].mean(axis=0), b[ib].mean(axis=0)
        influence = ia[:, None] * (a - ma) / ia.mean() - ib[:, None] * (b - mb) / ib.mean()
        result[str(value)] = difference(influence, names, estimates=ma-mb)
    return result


def expected_features(joint, resolved, link, subset_ratio):
    """Independent 96-node integration plus conditional-normal identities."""
    mean, covariance, _ = group_moments(joint, resolved)
    mean, covariance = np.array(mean), np.array(covariance)
    loading = np.array(link.loading)
    var_s = float(loading @ covariance @ loading)
    nodes, weights = np.polynomial.hermite.hermgauss(96)
    nodes, weights = nodes * math.sqrt(2), weights / math.sqrt(math.pi)
    direction = covariance @ loading / math.sqrt(var_s) if var_s > 0 else np.zeros(5)
    conditional_means = mean + nodes[:, None] * direction
    residual = covariance - np.outer(direction, direction)
    if link.alpha is None:
        probs = np.full(96, link.target)
    else:
        logits = link.alpha + link.beta * (
            float(loading @ mean) + math.sqrt(var_s) * nodes[:, None]
            + math.sqrt(link.residual) * nodes[None, :])
        probs = (1 / (1 + np.exp(-logits))) @ weights
    mass = float(weights @ probs)
    first = weights @ (conditional_means * probs[:, None])
    second = np.einsum('n,nij->ij', weights * probs,
        residual[None, :, :] + np.einsum('ni,nj->nij', conditional_means, conditional_means))
    pairs = [(i, j) for i in range(5) for j in range(i, 5)]
    marginal_second = covariance + np.outer(mean, mean)
    flat_second = np.array([second[i, j] for i, j in pairs])
    result = np.concatenate(([mass, mass * subset_ratio], mean,
        [marginal_second[i, j] for i, j in pairs], first, first * subset_ratio,
        flat_second, flat_second * subset_ratio))
    return result, abs(mass - link.target)


def cdf_features(x, y):
    labels, values = [], []
    for i, trait in enumerate(TRAITS):
        for cutoff in (-2, -1, 0, 1, 2):
            for state in (0, 1):
                labels.append(f'{trait}<={cutoff},history={state}')
                values.append(((x[:, i] <= cutoff) & (y == state)).astype(float))
    return np.column_stack(values), labels


def main():
    if OUT.exists():
        raise ValueError('Preserve existing run; output folder already exists')
    OUT.mkdir(parents=True)
    started = time.time()
    # Freeze runtime code and the actual population/model inputs, not just names.
    paths = list((ROOT / 'src').glob('*.py')) + [Path(__file__),
        HERE / 'check_history_routes.py', HERE / 'HISTORY_ROUTE_PLAN_2026-11-29.md']
    paths += list(HERE.glob('*.json')) + [ROOT / 'research/rich_personas/health_crime/crime_history_evidence.json']
    source_manifest = ROOT / 'data/grounded_sources/manifest.json'
    paths += [source_manifest] + [ROOT / p for p in json.loads(source_manifest.read_text())['files']]
    frozen = {str(p.relative_to(ROOT)): sha(p) for p in paths}
    for p in paths:
        dest = OUT / 'snapshot' / p.relative_to(ROOT)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(p.read_bytes())
    population = PopulationSampler()
    weights, target = from_population_sampler(population)
    joint = JointPersonalitySampler(weights, strength=1, target_scope=target['target_scope'])
    crime = CrimeHistorySampler(transport='nearest_cohort')
    mappings = json.loads((HERE / 'history_measurement_mappings_2026-11-29.json').read_text())['mappings']
    co = next(e for e in json.loads((HERE / 'crime_relationship_extraction_2026-11-29.json').read_text())['effects'] if e['domain'] == 'CO')
    reverse = {name: HistoryPersonalitySampler(joint, mappings[mapping], coefficient=co['b_log_odds'],
        strength=strength, effect_source=EFFECT_ID, assumptions=ASSUMPTIONS) for name, (mapping, strength) in ARMS.items()}
    forward = {name: ForwardHistoryDraw(sampler) for name, sampler in reverse.items()}
    aspect_model = aspects.load_model()
    manifest = {'version': VERSION, 'status': 'running', 'n_bases': N, 'seed': SEED,
        'aspect_prefix_n': ASPECT_N, 'scenarios': ARMS, 'frozen_sha256': frozen,
        'occupation_receipt': joint.receipt, 'history_adapter': crime.registry_metadata(),
        'coefficient': co, 'assumptions': ASSUMPTIONS, 'started_unix': started,
        'inference_calls': 0, 'production_active': False,
        'runtime': {'python': sys.version, 'executable': sys.executable, 'numpy': np.__version__}}
    write(OUT / 'manifest.json', manifest)
    data = {a: {r: {'latent': [], 'scores': [], 'history': [], 'fraud': [], 'aspects': [], 'proposals': []}
        for r in ('forward', 'reverse')} for a in ARMS}
    expected = {a: [] for a in ARMS}
    expectation_cache = {a: {} for a in ARMS}
    rate_errors, rounded_probability_gaps = [], []
    fallback, origins = Counter(), Counter()
    cohort_hash = hashlib.sha256()
    fixed_hash = hashlib.sha256()
    specimens, source_specs, targets = [], {}, []
    zero_score_changes = zero_aspect_changes = n = 0
    with (OUT / 'cohort.jsonl').open('w') as handle:
        for i in range(N):
            base = population.sample_one(SEED, i)
            cohort_hash.update(digest(base).encode())
            resolved, reason = joint.resolve(base)
            if resolved is None or not 20 <= base['age'] <= 64:
                fallback[reason or 'outside_20_64_history_scope'] += 1
                continue
            history = crime.sample(base, random.Random(f'route-fixed-history:{SEED}:{base["uuid"]}'))
            if not history['assignments']:
                fallback['no_history_bundle'] += 1
                continue
            spec = specification(history)
            sh = digest(spec)
            source_specs[sh] = spec
            before = digest([base, history])
            fixed_hash.update(before.encode())
            by_id = {a['id']: a for a in history['assignments']}
            y, f = (int(by_id[ident]['value'] == 'yes') for ident in (PARENT, FRAUD))
            targets.append([spec['parent_target'], spec['subset_target']])
            origins[spec['origin']] += 1
            row = {'uuid': base['uuid'], 'base_index': i, 'conditioning_cell': list(resolved),
                   'specification_sha256': sh, 'fixed_sha256': before, 'scenarios': {}}
            for arm in ARMS:
                fw = forward[arm].draw(base, SEED, spec)
                rv = reverse[arm].sample(base, SEED, history)
                rlatent = rv.get('latent_domains', fw['latent_domains'])
                if y < f or fw['history'] < fw['fraud']:
                    raise ValueError('Subset invariant failed')
                key = (resolved, spec['parent_target'], spec['subset_target'])
                link = forward[arm].links[(resolved, spec['parent_target'])]
                if key not in expectation_cache[arm]:
                    expectation_cache[arm][key], error = expected_features(joint, resolved, link,
                        spec['subset_target'] / spec['parent_target'] if spec['parent_target'] else 0)
                    rate_errors.append(error)
                expected[arm].append(expectation_cache[arm][key])
                result_row = {}
                for route, result, latent, yy, ff in (
                    ('forward', fw, fw['latent_domains'], fw['history'], fw['fraud']),
                    ('reverse', rv, rlatent, y, f),
                ):
                    record = data[arm][route]
                    scores = [result['profile']['scores'][t] for t in TRAITS]
                    record['latent'].append(latent); record['scores'].append(scores)
                    record['history'].append(yy); record['fraud'].append(ff)
                    record['proposals'].append(result['receipt'].get('proposals', 0))
                    if n < ASPECT_N:
                        ap = aspects.sample(base, SEED, result['profile'], aspect_model)
                        record['aspects'].append([ap['scores'][t] for t in aspects.ASPECTS])
                    result_row[route] = {'domains': latent, 'scores': scores, 'history': yy, 'fraud': ff,
                        'probability': link.probability(latent), 'proposals': record['proposals'][-1]}
                row['scenarios'][arm] = result_row
                rounded_probability_gaps.append(abs(fw['receipt']['probability_at_domains'] -
                    link.probability([(v - 50) / 10 for v in data[arm]['forward']['scores'][-1]])))
                if arm == 'zero':
                    zero_score_changes += data[arm]['forward']['scores'][-1] != data[arm]['reverse']['scores'][-1]
                    if n < ASPECT_N:
                        zero_aspect_changes += data[arm]['forward']['aspects'][-1] != data[arm]['reverse']['aspects'][-1]
                if n < 4:
                    assert fw == forward[arm].draw(base, SEED, spec)
                    assert rv == reverse[arm].sample(base, SEED, history)
                    specimens.append({'base': base, 'fixed_history': history, 'specification': spec,
                        'scenario': arm, 'forward': fw, 'reverse': rv})
            if digest([base, history]) != before:
                raise ValueError('Fixed base/history changed')
            handle.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + '\n')
            n += 1
            if n % 4000 == 0:
                print(json.dumps({'eligible': n, 'bases': i + 1, 'elapsed_seconds': round(time.time() - started, 1)}), flush=True)
    labels = feature_labels(TRAITS)
    summaries, gates = {}, []
    for arm, routes in data.items():
        rendered, vectors, cdfs = {}, {}, {}
        for route, values in routes.items():
            d, y, f = np.array(values['latent']), np.array(values['history']), np.array(values['fraud'])
            scores = np.array(values['scores'])
            vector = features(d, y, f)
            absolute = difference(vector - np.array(expected[arm]), labels)
            gates.append((arm + '/' + route + '/independent_expected_moments', absolute))
            vectors[route] = vector
            cdfs[route], cdf_labels = cdf_features(d, y)
            rendered[route] = {'history_rate': float(y.mean()), 'fraud_rate': float(f.mean()),
                'latent_domains': describe(d), 'rounded_domains': describe(scores),
                'within_history_latent_domains': {str(v): describe(d[y == v]) for v in (0, 1)},
                'aspects': describe(values['aspects']),
                'within_history_aspects': {str(v): describe(np.array(values['aspects'])[y[:ASPECT_N] == v]) for v in (0, 1)},
                'proposals': {'mean': float(np.mean(values['proposals'])), 'max': max(values['proposals'])},
                'independent_expected_moment_check': absolute}
        a, b = routes['forward'], routes['reverse']
        ya, yb = np.array(a['history']), np.array(b['history'])
        pair = difference(vectors['forward'] - vectors['reverse'], labels)
        rounded = difference(features((np.array(a['scores']) - 50) / 10, ya, a['fraud']) -
            features((np.array(b['scores']) - 50) / 10, yb, b['fraud']), labels)
        cdf = difference(cdfs['forward'] - cdfs['reverse'], cdf_labels)
        conditional = conditional_comparison(np.array(a['latent']), ya, np.array(b['latent']), yb, list(TRAITS))
        af, ar = np.array(a['aspects']), np.array(b['aspects'])
        aspect = difference(features((af - 50) / 10, ya[:ASPECT_N], a['fraud'][:ASPECT_N], False) -
            features((ar - 50) / 10, yb[:ASPECT_N], b['fraud'][:ASPECT_N], False), feature_labels(aspects.ASPECTS, False))
        for name, check in [('latent_joint', pair), ('rounded_joint', rounded), ('joint_cdf', cdf), ('aspects', aspect)]:
            gates.append((arm + '/paired/' + name, check))
        for state, check in conditional.items():
            gates.append((arm + '/conditional_history_' + state, check))
        summaries[arm] = {'routes': rendered, 'paired_latent': pair, 'paired_rounded': rounded,
            'paired_joint_cdf': cdf, 'paired_aspects': aspect, 'paired_conditional_means': conditional,
            'calibration_groups': len(forward[arm].links)}
    failures = [{'check': name, 'max_abs_z': c['max_abs_z'], 'zero_se_errors': c['zero_se_errors']}
                for name, c in gates if not c['pass']]
    if zero_score_changes or zero_aspect_changes or max(rate_errors) >= 1e-8:
        failures.append({'check': 'exact_invariants_or_quadrature'})
    result = {'version': VERSION, 'status': 'completed', 'screen_pass': not failures,
        'failures': failures, 'eligible_n': n, 'n_bases': N, 'seed': SEED,
        'fallback_counts': dict(fallback), 'history_origins': dict(origins),
        'mean_parent_target': float(np.array(targets)[:, 0].mean()),
        'mean_subset_target': float(np.array(targets)[:, 1].mean()),
        'fixed_records_changed': 0, 'zero_link_score_changes': zero_score_changes,
        'zero_link_aspect_changes': zero_aspect_changes, 'reproducible_first_cases': 4,
        'cohort_sha256': cohort_hash.hexdigest(), 'fixed_records_sha256': fixed_hash.hexdigest(),
        'independent_quadrature_max_rate_error': max(rate_errors),
        'max_paired_or_absolute_z': max(c['max_abs_z'] for _, c in gates),
        'max_probability_change_if_rounded_scores_used': max(rounded_probability_gaps),
        'domain_order': list(TRAITS), 'aspect_order': list(aspects.ASPECTS), 'arms': summaries,
        'inference_calls': 0, 'production_active': False, 'elapsed_seconds': time.time() - started,
        'interpretation': 'Numerical development evidence for an assumed joint, not validation of Swedish effect, source transport, prose or production acceptance.'}
    if any(sha(ROOT / p) != value for p, value in frozen.items()):
        raise ValueError('Frozen input changed during execution')
    write(OUT / 'results.json', result)
    write(OUT / 'specifications.json', source_specs)
    write(OUT / 'examples.json', specimens)
    manifest.update(status='completed', completed_unix=time.time(), result_sha256=sha(OUT / 'results.json'),
                    cohort_sha256=sha(OUT / 'cohort.jsonl'), screen_pass=not failures)
    write(OUT / 'manifest.json', manifest)
    print(json.dumps({k: result[k] for k in ('eligible_n', 'screen_pass', 'failures',
        'max_paired_or_absolute_z', 'independent_quadrature_max_rate_error', 'elapsed_seconds')}), flush=True)


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        if OUT.exists():
            write(OUT / 'failure.json', {'type': type(error).__name__, 'message': str(error), 'traceback': traceback.format_exc()})
        raise
