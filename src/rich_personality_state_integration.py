"""Explicit persistence of research joint draws, outside all writer payloads."""
import copy
import hashlib
import platform
from pathlib import Path

from rich_personality_joint_state import JointHistoryState, VERSION as STATE_VERSION, DEPENDENCIES

VERSION = 'joint-state-persistence-0.1'
KEY = 'personality_joint_state'
REGISTRY_KEY = 'personality_joint_state_module'
RECIPES = frozenset(('rich-swedish-development-0.29', 'rich-swedish-development-0.30'))
REQUIRED_CODE = {'src/' + name for name in DEPENDENCIES} | {
    'src/rich_personality_state_integration.py',
    'src/rich_personality_history_integration.py',
    'src/rich_personality_integration.py',
}


def policy():
    return {'version': VERSION, 'state_version': STATE_VERSION,
            'route': 'fixed_history', 'production_active': False,
            'fallback': 'explicit receipt without an imputed joint state',
            'runtime': {'implementation': platform.python_implementation(),
                        'python': platform.python_version()}}


def prepare(sampler, aspect_model, registry):
    registry[REGISTRY_KEY] = policy()
    return JointHistoryState(sampler, aspect_model)


def capture(row, api):
    receipt = row['components']['personality_history_receipt']
    linked = receipt['status'] in ('conditioned_research', 'unchanged_independent')
    return {'version': VERSION, 'status': 'persisted' if linked else 'outside_scope',
            'history_receipt': copy.deepcopy(receipt),
            'state': api.from_generation_row(row) if linked else None}


def carry_to_profile(row, profile):
    if KEY in row:
        profile[KEY] = copy.deepcopy(row[KEY])


def reconstruct(manifest, registry, sampler, aspect_model):
    """Opt-in only; preserve archived recipes and reject partial declarations."""
    contract = manifest.get('generation_contract', {})
    if KEY not in contract:
        if REGISTRY_KEY in registry:
            raise ValueError('Joint state registry has no declared generation contract')
        return None
    if contract[KEY] != VERSION or manifest.get('recipe') not in RECIPES:
        raise ValueError('Unsupported joint state generation contract')
    if registry.get(REGISTRY_KEY) != policy():
        raise ValueError('Joint state policy or runtime differs; explicit migration required')
    hashes = manifest.get('source_code_hashes', {})
    root = Path(__file__).resolve().parents[1]
    for name in REQUIRED_CODE:
        if hashes.get(name) != hashlib.sha256((root / name).read_bytes()).hexdigest():
            raise ValueError('Joint state implementation differs: ' + name)
    if sampler is None:
        raise ValueError('Joint state requires the history sampler')
    return JointHistoryState(sampler, aspect_model)


def validate_row(row, profile, api):
    if api is None:
        if KEY in row or KEY in profile:
            raise ValueError('Undeclared joint state in generation row or profile')
        return
    expected = capture(row, api)
    if row.get(KEY) != expected:
        raise ValueError(row['id'] + ': persisted joint state differs from reconstructed draw')
    if profile.get(KEY) != expected:
        raise ValueError(row['id'] + ': profile lost or changed joint state')
