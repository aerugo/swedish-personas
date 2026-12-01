"""Project historical fixtures onto the maintained schema and provenance bindings.

Retained values, probabilities, uniform draws and source measurements still
compare exactly. Removed definitions and empty aliases are derived from the
fixture registry and current producer; original evidence is never rewritten.
"""
import copy
import hashlib
import json
import platform
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMPLEMENTATIONS = {'src/rich_health_crime.py', 'src/rich_child_health.py',
                   'src/rich_child_family.py', 'src/rich_crime_history.py', 'research/rich_personas/identity/findings.json',
                   'research/rich_personas/everyday/components.json',
                   'research/rich_personas/health_crime/findings.json'}


@lru_cache(maxsize=1)
def active_base_keys():
    from grounded_population import PopulationSampler
    return set(PopulationSampler().sample(1, 1)[0])


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                    separators=(',', ':')).encode()).hexdigest()


def current_hash(relative):
    return hashlib.sha256((ROOT / relative).read_bytes()).hexdigest()


def refresh_implementation_provenance(value, registry):
    # Historical fixtures retain the original schema. Project only removed,
    # never-assigned definitions/diagnostics; retained values and draws still
    # compare exactly. Derive retirement from that fixture's own registry.
    from rich_components import VERSION as COMPONENT_VERSION
    from rich_health_crime import VERSION as HEALTH_VERSION
    retired = {c['id'] for c in registry['components'] if not c['enabled']}
    diagnostics = set()
    asset_inputs = json.loads((ROOT / 'research/rich_personas/everyday/components.json').read_text())['components']
    for module in [registry, *[v for v in registry.values() if isinstance(v, dict)]]:
        retired.update(c['id'] for c in module.get('gaps', []) if isinstance(c, dict) and 'id' in c)
        diagnostics.update((c['id'], c.get('reason')) for c in module.get('gaps', []) if isinstance(c, dict) and 'id' in c)
    retired.difference_update(c['id'] for c in asset_inputs if c['unit'] != 'person')
    original_model = registry['resource_dependency_module']
    assert original_model['sha256'] == digest({k: v for k, v in original_model.items() if k != 'sha256'})
    model = copy.deepcopy(original_model)
    model['code_sha256'] = current_hash('src/rich_resources.py')
    model['sha256'] = digest({k: v for k, v in model.items() if k != 'sha256'})

    def visit(item, path=()):
        if isinstance(item, list):
            return [visit(child, path + (index,)) for index, child in enumerate(item)]
        if not isinstance(item, dict):
            return item
        result = {}
        for key, child in item.items():
            child_path = path + (key,)
            if key in {'gaps', 'earlier_gap_disposition'}:
                continue
            if path and path[-1] == 'base' and child is None and key not in active_base_keys():
                continue
            if key == 'unavailable_ids':
                result[key] = [ident for ident in child if ident not in retired]
            elif key == 'unavailable':
                result[key] = visit([c for c in child if c.get('id') not in retired and (c.get('id'), c.get('reason')) not in diagnostics], child_path)
            elif key == 'components' and isinstance(child, list) and all(isinstance(c, dict) for c in child):
                result[key] = visit([c for c in child if c.get('enabled', True)], child_path)
            elif key == 'version' and not path and 'resource_dependency_module' in item:
                result[key] = COMPONENT_VERSION
            elif key == 'version' and path and path[-1] == 'health_crime_module':
                result[key] = HEALTH_VERSION
            elif key == 'adapter' and isinstance(child, str) and child.startswith('rich-health-crime-'):
                result[key] = HEALTH_VERSION
            elif key == 'resource_dependency_module':
                assert child == original_model
                result[key] = copy.deepcopy(model)
            elif key == 'code_sha256' and path[-2:] == ('grounded_dossier', 'sampling'):
                result[key] = current_hash('src/grounded_population.py')
            elif path and path[-1] == 'input_hashes' and key in IMPLEMENTATIONS:
                result[key] = current_hash(key)
            elif key == 'model_sha256' and path and path[-1] in {
                    'resource_conditioning', 'resource_sampling', 'resource_receipt'}:
                assert child == original_model['sha256']
                result[key] = model['sha256']
            elif key == 'population_code_sha256' and path[-2:] == ('personality_joint_module', 'target'):
                result[key] = current_hash('src/grounded_population.py')
            elif key == 'python' and path[-2:] == ('personality_joint_state_module', 'runtime'):
                result[key] = platform.python_version()
            elif key == 'registry_sha256':
                assert child == digest(registry)
                result[key] = digest(visit(registry))
            else:
                result[key] = visit(child, child_path)
        return result
    return visit(value)


def refresh_joint_state_provenance(row, registry):
    """Rebind exact derived checksums after implementation/runtime metadata changes."""
    from rich_personality_history_integration import history_bundle
    result = refresh_implementation_provenance(row, registry)
    old_fixed = digest({'base': row['base'], 'history': history_bundle(row['components']['assignments'])})
    new_fixed = digest({'base': result['base'], 'history': history_bundle(result['components']['assignments'])})

    def history_checksums(item):
        if isinstance(item, list):
            for child in item:
                history_checksums(child)
        elif isinstance(item, dict):
            for key, child in item.items():
                if key == 'fixed_record_sha256':
                    assert child == old_fixed
                    item[key] = new_fixed
                else:
                    history_checksums(child)
    history_checksums(result)
    state = result.get('personality_joint_state', {}).get('state')
    if state is not None:
        original = row['personality_joint_state']['state']
        assert original['state_sha256'] == digest({k: v for k, v in original.items() if k != 'state_sha256'})
        assert original['base_sha256'] == digest(row['base'])
        assert original['personality_profile_sha256'] == digest(row['components']['personality_receipt'])
        state['model']['runtime']['python'] = platform.python_version()
        state['base_sha256'] = digest(result['base'])
        state['personality_profile_sha256'] = digest(result['components']['personality_receipt'])
        state['state_sha256'] = digest({k: v for k, v in state.items() if k != 'state_sha256'})
    return result
