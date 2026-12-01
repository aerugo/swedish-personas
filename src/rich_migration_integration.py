"""Opt-in regional migration: frozen fits, exact draw replay and export lineage.

This development adapter does not activate the association by default. Its
country/history block stays fixed during the current component editor: changing
either requires a separately implemented and audited reconditioning transaction.
Other permitted score-1 edits retain their existing policy.
"""
import copy
import hashlib
import json
import random
from pathlib import Path

from rich_households import HouseholdSampler
from rich_migration_joint import VERSION as MODEL_VERSION, SCENARIOS, digest

VERSION = 'regional-migration-integration-0.1'
KEY = 'regional_migration'
REGISTRY_KEY = 'regional_migration_module'
RECIPE = 'rich-swedish-development-0.30'
IDS = frozenset(('foreign_birth_country', 'migration_residence_history'))
REQUIRED_CODE = frozenset(('src/rich_migration_joint.py', 'src/rich_households.py',
                           'src/rich_migration_integration.py'))


def check_options(scenario, recipe):
    if scenario is not None and (scenario not in SCENARIOS or recipe != RECIPE):
        raise ValueError('Regional migration requires recipe 0.30 and a named sensitivity scenario')


def module(households):
    sampler = households.migration_joint
    if sampler is None:
        raise ValueError('Regional migration sampler is not enabled')
    # Build all fits before hashing any row's registry. This also supports a
    # streaming row_consumer without retroactively changing registry hashes.
    fits = {band + '/' + sex: sampler.fit(band, sex)
            for band, sex in sorted(households.birthplaces)}
    result = {'version': VERSION, 'model_version': MODEL_VERSION,
              'scenario': sampler.scenario, 'production_active': False,
              'rng_scope': 'rich-households:{seed}:{index}',
              'editor_policy': 'country_and_history_fixed_pending_explicit_reconditioning',
              'fits': fits, 'fits_sha256': digest(fits)}
    # JSON round-trip normalizes tuples in source country counts for exact
    # comparison after registry persistence. Floats retain full precision.
    return json.loads(json.dumps(result, ensure_ascii=False, allow_nan=False))


def prepare(households, registry):
    registry[REGISTRY_KEY] = module(households)


def lock_block(assignments):
    for item in assignments:
        if item['id'] in IDS:
            item['editable'] = False
            item['edit_policy'] = VERSION + ': dependent country/history block; reconditioning not implemented'


def capture(row):
    items = {a['id']: a for a in row['components']['assignments'] if a['id'] in IDS}
    scenario = row[KEY]['scenario']
    result = {'version': VERSION, 'scenario': scenario,
              'status': 'sampled' if row['base']['background'] == 'utrikes född' else 'outside_foreign_born_scope',
              'rng_scope': f"rich-households:{row['seed']}:{row['index']}",
              'assignment_sha256': digest(items), 'fit_sha256': None}
    if result['status'] == 'sampled':
        if set(items) != IDS:
            raise ValueError('Regional migration requires both country and history assignments')
        result['fit_sha256'] = items['migration_residence_history']['distribution']['model']['fit_sha256']
    elif items:
        raise ValueError('Domestic-born record cannot contain the foreign-born migration block')
    return result


def attach(row, scenario):
    lock_block(row['components']['assignments'])
    row[KEY] = {'scenario': scenario}
    row[KEY] = capture(row)


def carry_to_profile(row, profile):
    if KEY in row:
        profile[KEY] = copy.deepcopy(row[KEY])


def reconstruct(run, manifest, registry):
    contract = manifest.get('generation_contract', {})
    if KEY not in contract:
        if REGISTRY_KEY in registry or 'migration_scenario' in manifest:
            raise ValueError('Regional migration has no declared generation contract')
        return None
    if contract[KEY] != VERSION or manifest.get('migration_scenario') is None:
        raise ValueError('Missing or unsupported regional migration contract')
    scenario = manifest['migration_scenario']
    check_options(scenario, manifest.get('recipe'))
    root = Path(__file__).resolve().parents[1]
    for name in REQUIRED_CODE:
        if manifest.get('source_code_hashes', {}).get(name) != hashlib.sha256((root/name).read_bytes()).hexdigest():
            raise ValueError('Regional migration implementation differs; use its frozen code: ' + name)
    households = HouseholdSampler(Path(run)/'source_inputs', migration_scenario=scenario)
    for name, expected in households.input_hashes.items():
        if (registry.get('input_hashes', {}).get(name) != expected or
                manifest.get('source_input_hashes', {}).get(name) != expected):
            raise ValueError('Regional migration source inventory differs: ' + name)
    for name, source in households.sources.items():
        if registry.get('sources', {}).get(name) != source:
            raise ValueError('Regional migration source metadata differs: ' + name)
    if registry.get(REGISTRY_KEY) != module(households):
        raise ValueError('Regional migration fits or policy differ from frozen source reconstruction')
    return households


def validate_row(row, profile, households):
    collections = (row['components']['assignments'], profile.get('initial_components', []),
                   profile.get('selected_components', []))
    if households is None:
        if KEY in row or KEY in profile or any(
                'scb_regional_migration_2024' in a.get('source_ids', [])
                for items in collections for a in items):
            raise ValueError('Undeclared regional migration state')
        return
    actual = households.sample(row['base'], random.Random(f"rich-households:{row['seed']}:{row['index']}"))
    lock_block(actual['assignments'])
    expected = {a['id']: a for a in actual['assignments'] if a['id'] in IDS}
    for items in collections:
        found = [a for a in items if a['id'] in IDS]
        if len(found) != len(expected) or {a['id']: a for a in found} != expected:
            raise ValueError(row['id'] + ': regional migration draw or fixed conditioning facts changed')
    template = {**row, KEY: {'scenario': households.migration_joint.scenario}}
    receipt = capture(template)
    if row.get(KEY) != receipt or profile.get(KEY) != receipt:
        raise ValueError(row['id'] + ': regional migration receipt lost or changed')
