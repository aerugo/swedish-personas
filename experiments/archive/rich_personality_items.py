"""Research-only conditional tendencies; existing persona records remain immutable."""
import copy
import hashlib
import json
import math
from pathlib import Path
import random

from rich_personality_aspects import ASPECTS, cholesky, correlation_matrix, load_model, matvec

ROOT = Path(__file__).resolve().parents[2]
MODEL_DIR = ROOT / 'artifacts/rich/bfas_item_tendency_v1'
DICTIONARY = ROOT / 'research/rich_personas/personality/item_level_sources/item_dictionary.json'
VERSION = 'rich-personality-items-research-0.1'
KEY = 'samplade_personlighetstendenser'
ANSWERS = {1: 'instämmer inte alls', 2: 'instämmer inte', 3: 'varken instämmer eller tar avstånd',
           4: 'instämmer', 5: 'instämmer helt'}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_bundle(folder=MODEL_DIR, dictionary=DICTIONARY):
    folder, dictionary = Path(folder), Path(dictionary)
    bundle = json.loads((folder / 'model_bundle.json').read_text())
    if bundle['version'] != 'bfas-ordinal-blocks-0.1' or bundle['default_residual_identity_shrinkage'] != .5:
        raise ValueError('Unsupported item model')
    for name, h in bundle['files_sha256'].items():
        if sha(folder / name) != h:
            raise ValueError('Changed item model: ' + name)
    if sha(dictionary) != bundle['dictionary_sha256']:
        raise ValueError('Changed item dictionary')
    entries = json.loads(dictionary.read_text())
    items = {d['column']: d for d in entries}
    blocks = [json.loads((folder / ('block%d.json' % i)).read_text()) for i in range(5)]
    for b in blocks:
        if tuple(b['aspects']) != ASPECTS or len(b['fits']) != 20 or len(set(b['target_columns'])) != 20:
            raise ValueError('Bad item block')
        for fit in b['fits']:
            if len(fit['beta']) != 10 or len(fit['cuts']) != 4 or any(
                    not math.isfinite(x) for x in fit['beta'] + fit['cuts']) or any(
                    a >= c for a, c in zip(fit['cuts'], fit['cuts'][1:])):
                raise ValueError('Bad ordinal parameters')
        c = b['empirical_residual_correlation']
        b['residual_lower'] = cholesky([[.5 * c[i][j] + (.5 if i == j else 0.)
                                        for j in range(20)] for i in range(20)])
    return {'receipt': bundle, 'bundle_sha256': sha(folder / 'model_bundle.json'),
            'blocks': blocks, 'items': items,
            'bridge_noise_lower': cholesky(correlation_matrix(load_model()))}


def normal_probability(lower, upper):
    root = math.sqrt(2)
    if lower > 0:
        return (math.erfc(lower / root) - math.erfc(upper / root)) / 2
    return (math.erfc(-upper / root) - math.erfc(-lower / root)) / 2


def response(fit, x, residual, entry):
    mean = sum(a * b for a, b in zip(fit['beta'], x))
    latent = mean + residual
    keyed = 1 + sum(latent > cut for cut in fit['cuts'])
    raw = 6 - keyed if entry['reverse'] else keyed
    limits = [-math.inf] + fit['cuts'] + [math.inf]
    probabilities = [normal_probability(a - mean, b - mean) for a, b in zip(limits, limits[1:])]
    if any(not math.isfinite(p) or p < 0 for p in probabilities) or abs(sum(probabilities) - 1) > 1e-10:
        raise ValueError('Invalid item probabilities')
    return {**copy.deepcopy(entry), 'keyed_response': keyed, 'raw_agreement_response': raw,
            'raw_agreement_sv': ANSWERS[raw], 'conditional_keyed_probabilities': probabilities,
            'latent_mean': mean, 'latent_residual': residual,
            'interpretation': 'simulated self-report tendency; not an observed event or diagnosis'}


def sample(profile, seed, *, bridge=1., bundle=None):
    if bridge not in (0., .8, 1.):
        raise ValueError('Use a declared bridge scenario')
    age = profile['base']['age']
    identity = profile['id']
    receipt = {'version': VERSION, 'person_id': identity, 'profile_sha256': digest(profile),
               'persona_age': age, 'seed': seed, 'bridge_strength': bridge,
               'origin': 'model_prior_assignment', 'production_active': False}
    if type(age) is not int or not 18 <= age <= 90:
        return {**receipt, 'status': 'ineligible', 'reason': 'outside_source_observed_adult_18_90_scope'}
    values = [a['value'] for a in profile['selected_components'] if a['id'] == 'personality_bfas_aspects']
    if len(values) != 1 or set(values[0]) != set(ASPECTS) or any(
            type(v) is not int or not 20 <= v <= 80 for v in values[0].values()):
        raise ValueError('Expected existing ten-aspect scores')
    scores = copy.deepcopy(values[0]); bundle = bundle or load_bundle()
    scope = 'personality-items:%s:%s' % (seed, identity)
    streams = {name: scope + ':' + name for name in ('block', 'bridge', 'responses', 'attention')}
    index = random.Random(streams['block']).randrange(5)
    block = bundle['blocks'][index]
    rng = random.Random(streams['bridge'])
    noise = matvec(bundle['bridge_noise_lower'], [rng.gauss(0, 1) for _ in ASPECTS])
    z = [(scores[a] - 50) / 10 for a in ASPECTS]
    x = [bridge * a + math.sqrt(1 - bridge ** 2) * b for a, b in zip(z, noise)]
    rng = random.Random(streams['responses'])
    residuals = matvec(block['residual_lower'], [rng.gauss(0, 1) for _ in range(20)])
    items = [response(f, x, r, bundle['items'][column]) for f, r, column in
             zip(block['fits'], residuals, block['target_columns'])]
    rng = random.Random(streams['attention'])
    selected = sorted(rng.sample(range(20), rng.randint(3, 6)))
    return {**receipt, 'status': 'sampled', 'model_bundle_sha256': bundle['bundle_sha256'],
            'original_aspect_scores': scores, 'block': index, 'rng_streams': streams,
            'input_standardized_aspects': z, 'bridge_noise': noise, 'model_predictors': x,
            'items': items, 'selected_columns': [items[i]['column'] for i in selected],
            'assumptions': ['Swiss adult conditional ordinal responses transported to a fictional Swedish person.',
                'Existing full-scale aspect T-score z values stand in for standardized eight-item predictors.',
                'Attenuation/noise scenarios are sensitivity assumptions, not estimated measurement error.',
                'Noise uses the existing Swiss full-aspect correlation; original scores are never altered.',
                'One block only; this is not a joint draw of all 100 items.',
                'Uniform 3–6-item narrative attention is a design choice, not a population statistic.']}


def writer_payload(payload, receipt):
    if receipt['status'] != 'sampled':
        raise ValueError('No adult tendency draw')
    out = copy.deepcopy(payload)
    out[KEY] = {
        'status': 'fiktivt samplade svarstendenser, inte uppmätta egenskaper hos en verklig person',
        'tolkning': 'Svaren gäller påståendena som de står på engelska, även när de är negativa. '
            'De kan ge variation i hur personen väljer, reagerar och samspelar i vardagen. '
            'Gestalta förenliga egna handlingar där det ger porträttet substans. '
            'Tendenserna är inte händelser, diagnoser eller nya livsfakta; de ändrar inga givna förhållanden. '
            'Alla behöver inte synas och de ska inte redovisas som ett personlighetstest. '
            'Gamla detaljutkast är fortfarande redigerbara enligt stilguiden.',
        'tendenser': [{'pastaende': i['english'], 'svar': i['raw_agreement_sv']}
                     for i in receipt['items'] if i['column'] in receipt['selected_columns']]}
    return out
