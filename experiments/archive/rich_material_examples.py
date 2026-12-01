"""Opt-in worked material examples; these never sample a person's traits.

Library construction and semantic review live in research. This module only
selects explicit examples, excludes their original people, and adds a bounded
demonstration block while preserving every existing life input.
"""
import copy
import hashlib
import json

VERSION = 'source-to-material-examples-0.1'
KEY = 'exempel_pa_utveckling_av_livsmaterial'
INSTRUCTION = '''Följande exempel gäller andra fiktiva personer. De visar hur
ett underlag kan utvecklas: statistiken avgränsar vad som är givet, medan
vardagliga val och handlingar kan vara påhittade. Ibland räcker en kort uppgift.
Exemplens nya fiktion är inte statistik. Innehållet, personerna, frekvenserna och
handlingarna ska inte flyttas över till personen du nu skriver om. Använd den
personens egna förutsättningar och hitta egna förenliga detaljer. Exemplens antal,
ordning, ämnen och längd är ingen mall för svaret. Alla övriga källramar gäller.'''


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
        separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def validate_library(library):
    if not isinstance(library, dict) or library.get('version') != VERSION:
        raise ValueError('Unsupported example library')
    examples = library.get('examples')
    if not isinstance(examples, list) or not examples:
        raise ValueError('A nonempty reviewed library is required')
    seen = set()
    for e in examples:
        if not isinstance(e, dict) or not all(k in e for k in (
                'id', 'subject_id', 'scenario_id', 'age_scope', 'prompt', 'evidence')):
            raise ValueError('Incomplete worked example')
        if e['id'] in seen or not isinstance(e['id'], str) or not e['id']:
            raise ValueError('Example IDs must be unique strings')
        seen.add(e['id'])
        if e['age_scope'] not in ('adult', 'child'):
            raise ValueError('Unknown example age scope')
        if not all(isinstance(e[k], str) and e[k] for k in ('subject_id', 'scenario_id')):
            raise ValueError('Examples need source person and scenario identifiers')
        p = e['prompt']
        if (not isinstance(p, dict) or set(p) != {'statistik', 'etablerad_fiktion', 'anteckning', 'nya_fiktiva_val'}
                or not isinstance(p['statistik'], list)
                or not all(isinstance(s, str) and s for s in p['statistik'])
                or not all(isinstance(p[k], str) for k in ('etablerad_fiktion', 'anteckning', 'nya_fiktiva_val'))
                or not p['anteckning']):
            raise ValueError('Invalid example prompt projection')
        if not isinstance(e['evidence'], dict) or e['evidence'].get('prompt_sha256') != digest(p):
            raise ValueError('Example differs from its reviewed projection')
    return examples


def select(library, person_id, age, seed=0, maximum=3):
    if not isinstance(person_id, str) or not person_id:
        raise ValueError('Missing target person')
    if type(age) is not int or age < 0 or type(seed) is not int:
        raise ValueError('Age and seed must be explicit integers')
    if type(maximum) is not int or maximum not in (2, 3):
        raise ValueError('This research contract permits at most two or three examples')
    examples = validate_library(library)
    scope = 'child' if age < 18 else 'adult'
    eligible = [e for e in examples if e['subject_id'] != person_id and e['age_scope'] == scope]
    ranked = sorted(eligible, key=lambda e: (digest([VERSION, person_id, seed, e['id']]), e['id']))
    requested = min(maximum, 2 + int(digest([VERSION, person_id, seed, 'count']), 16) % 2)
    chosen, scenarios = [], set()
    for e in ranked:
        if e['scenario_id'] in scenarios: continue
        chosen.append(e); scenarios.add(e['scenario_id'])
        if len(chosen) == requested: break
    if len(chosen) < 2:
        raise ValueError('Not enough distinct examples outside the target person')
    return {'version': VERSION, 'person_id': person_id, 'age_scope': scope,
            'seed': seed, 'maximum': maximum, 'library_sha256': digest(library),
            'eligible_ids': sorted(e['id'] for e in eligible),
            'selected_ids': [e['id'] for e in chosen],
            'source_subject_ids': [e['subject_id'] for e in chosen],
            'block': {'instruktion': INSTRUCTION, 'exempel': [copy.deepcopy(e['prompt']) for e in chosen]}}


def augment(payload, selection):
    if not isinstance(payload, dict) or KEY in payload:
        raise ValueError('Expected a life payload without an example block')
    if selection.get('version') != VERSION or len(selection.get('selected_ids', [])) < 2:
        raise ValueError('Invalid example selection')
    result = copy.deepcopy(payload)
    result[KEY] = copy.deepcopy(selection['block'])
    return result
