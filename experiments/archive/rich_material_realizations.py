"""Research-only optional fictional expansions, never statistical assignments.

Conservative lexical/structured eligibility is an engineering adapter, not a
semantic validator. No new model call, source fact, priority or personality
score is introduced. Whole old notes remain visible; additions may be omitted
or developed by the ordinary writer. Unsupported contexts get no addition.
"""
import copy
import hashlib
import json

VERSION = 'optional-everyday-realizations-0.1'
PROBABILITY = .60
MAX_ADDITIONS = 3


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def unit(*parts):
    return int(digest(parts)[:13], 16) / float(16 ** 13)


def eligible(note, profile):
    """These seven narrow adapters intentionally leave unknown cases alone."""
    if note.get('origin') != 'fictional_elaboration':
        return []
    text = note['text'].lower()
    ids = set(note.get('anchor_ids', []))
    age = profile['base']['age']
    family = profile['life_record']['household']['members']
    choices = []
    if 'läser' in text and 'högt' in text and 'för' in text:
        # Require explicit child listeners in current household; names/pronouns
        # are not generated or used to infer new relationships.
        listeners = [m for m in family if m['id'] != 'self' and m['co_resident']
                     and 3 <= m['age'] <= 12 and m['name'].lower() in text]
        if listeners or (3 <= age <= 12 and profile['life_record']['preferred_name'].lower() in text):
            choices.append('child_reading')
    if 3 <= age <= 12 and 'lego' in text and ('med ' in text or ' och ' in text) and 'leker' in text:
        if any(m['id'] in ids and m['id'] != 'self' and m['co_resident'] and 3 <= m['age'] <= 12 for m in family):
            choices.append('shared_blocks')
    if 3 <= age <= 10 and 'hjälp' in text and 'knyta skorna' in text:
        if any(m['id'] in ids and m['id'] != 'self' and m['age'] > age for m in family):
            choices.append('shoelaces')
    children = [m for m in family if m['registered_own_child']]
    if (age >= 18 and len(children) == 2 and all(not m['co_resident'] and 2 <= m['age'] <= 10 for m in children)
            and len({m['age'] for m in children}) == 2
            and 'registered_own_child_count_group' in ids and 'träffar dem' in text and 'andra förälder' in text):
        choices.append('nonresident_child_contact')
    if age >= 16 and (('hjälper' in text and 'digitala ärenden' in text)
                      or ('visar' in text and 'github' in text)):
        choices.append('digital_help')
    if age >= 16 and 'som_board_games' in ids and 'spelkväll' in text and 'vänner' in text:
        choices.append('shared_board_game')
    if age >= 16 and 'household_pet_dog' in ids and 'hund' in text and 'hemarbete' in text:
        choices.append('dog_homework')
    return choices


def build(payload, profile, library, seed=202611291177):
    if library.get('version') != 'everyday-realization-library-0.1':
        raise ValueError('Unsupported fictional realization library')
    if type(seed) is not int:
        raise ValueError('Seed must be an integer')
    expected = {d['id']: d for d in profile['life_record']['details']}
    original = payload.get('berattelsematerial')
    if not isinstance(original, list):
        raise ValueError('Expected full writer material')
    for n in original:
        d = expected.get(n.get('id'))
        required = ('id', 'text', 'anchor_ids', 'origin')
        if (not d or any(n.get(k) != d.get(k) for k in required)
                or any(n[k] != d[k] for k in ('significance', 'entrypoint_candidate') if k in n)):
            raise ValueError('Writer material differs from archived life note')
    candidate = copy.deepcopy(payload)
    options = []
    for n in original:
        for bank in eligible(n, profile):
            if bank not in library['banks'] or not library['banks'][bank]:
                raise ValueError('Missing realization bank')
            key = (VERSION, seed, profile['id'], n['id'], bank)
            options.append({'note_id': n['id'], 'bank': bank,
                            'inclusion_draw': unit(*key, 'include'),
                            'order_draw': unit(*key, 'order'),
                            'variant_draw': unit(*key, 'variant')})
    # At most one addition per note and bank. Capping is transparent; there is
    # no minimum, exception quota, quality reroll or preference for friction.
    accepted, seen_notes, seen_banks = [], set(), set()
    for option in sorted(options, key=lambda x: (x['order_draw'], x['note_id'], x['bank'])):
        selected = (option['inclusion_draw'] < PROBABILITY and len(accepted) < MAX_ADDITIONS
                    and option['note_id'] not in seen_notes and option['bank'] not in seen_banks)
        option['selected'] = selected
        if selected:
            accepted.append(option);seen_notes.add(option['note_id']);seen_banks.add(option['bank'])
    edits = []
    for option in accepted:
        variants = library['banks'][option['bank']]
        variant = min(int(option['variant_draw'] * len(variants)), len(variants) - 1)
        new_text = variants[variant].format(focal=profile['life_record']['preferred_name'])
        n = next(n for n in candidate['berattelsematerial'] if n['id'] == option['note_id'])
        before = n['text'];n['text'] = before + ' ' + new_text
        edits.append({'note_id': n['id'], 'bank': option['bank'], 'variant': variant,
                      'before': before, 'addition': new_text, 'after': n['text'],
                      'origin': 'fictional_elaboration', 'prioriterad': n['prioriterad']})
    ledger = {'version': VERSION, 'seed': seed, 'person_id': profile['id'],
              'source_payload_sha256': digest(payload), 'profile_sha256': digest(profile),
              'library_sha256': digest(library), 'candidate_sha256': digest(candidate),
              'base_inclusion_probability': PROBABILITY, 'maximum_additions': MAX_ADDITIONS,
              'scope': 'Editorial fiction probabilities; not empirical behavior prevalence or trait effects.',
              'options': options, 'edits': edits}
    return candidate, ledger


def restore(candidate, ledger, profile, library):
    original = copy.deepcopy(candidate)
    for edit in ledger['edits']:
        n = next(n for n in original['berattelsematerial'] if n['id'] == edit['note_id'])
        if n['text'] != edit['after']:
            raise ValueError('Changed fictional realization')
        n['text'] = edit['before']
    rebuilt, expected = build(original, profile, library, ledger['seed'])
    if expected != ledger or rebuilt != candidate:
        raise ValueError('Changed realization provenance or source')
    return original
