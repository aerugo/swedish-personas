"""Finite references for fixed-core material; spelling repair is not fact repair.

No lookup uses narrative text. A catalog is bound to the actual supplied base,
components, fixed core and established work. Context links cannot become
component evidence or receive a statistical rarity bonus.
"""
import copy
import hashlib
import json

VERSION = 'fixed-core-references-0.1'
CORE_KEYS = ('preferred_name', 'pronouns', 'current_activity', 'family_accounting',
             'household', 'timeline', 'major_attributes')
CONTEXT_IDS = {'context:fixed_core': None,
               **{'context:' + k: k for k in CORE_KEYS},
               'context:household.members': 'household.members'}

INSTRUCTION = '''reference_catalog anger vilka indata-id som finns. Använd exakt dessa
id i anchor_ids, eller ett annat nytt detalj-id när anteckningarna faktiskt hör
ihop. En hushållsmedlem har sitt korta id, exempelvis r1. context:-id länkar till
redan fastlagd fiktiv livskontext, inte till statistiska källor. De får inte användas
som component_ids för att ge ett nytt påstående empiriskt ursprung. En giltig
länk bevisar inte att allt i meningen följer av underlaget. Skapa inte egna
sökvägar eller komponent-id; förenliga vardagliga påhitt får ha tom anchor_ids.'''


def digest(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def fixed_context_ids(life, core):
    """Accept supplied context only when the assembled life preserves it exactly."""
    if not isinstance(core, dict) or set(core) != set(CORE_KEYS):
        raise ValueError('Fixed context must contain the complete established core')
    if not isinstance(core['household'], dict) or not isinstance(core['household'].get('members'), list):
        raise ValueError('Fixed context needs household members')
    if not isinstance(core['major_attributes'], list) or not isinstance(core['timeline'], list):
        raise ValueError('Fixed context needs a ledger and timeline')
    for k in CORE_KEYS:
        value = life.get(k)
        # A valid separately declared addition may extend, but not replace, the ledger.
        if k == 'major_attributes' and isinstance(value, list):
            value = value[:len(core[k])]
        if digest(value) != digest(core[k]):
            raise ValueError('Assembled life changed fixed context: ' + k)
    return set(CONTEXT_IDS)


def catalog(base, assignments, core, established_work=None):
    from rich_pipeline import base_context
    fixed_context_ids(core, core)
    base_values = base_context(base, precise=True)
    records = {}

    def add(ident, kind, pointer, value):
        if not isinstance(ident, str) or not ident or ident in records:
            raise ValueError('Duplicate or invalid reference identifier: ' + str(ident))
        records[ident] = {'id': ident, 'kind': kind, 'pointer': pointer, 'value_sha256': digest(value)}

    for i, component in enumerate(assignments):
        add(component['id'], 'component', '/components/' + str(i), component)
    for k, v in base_values.items():
        add('base:' + k, 'base', '/base/' + k.replace('~', '~0').replace('/', '~1'), v)
    for i, member in enumerate(core['household']['members']):
        add(member['id'], 'established_member', '/fixed_core/household/members/' + str(i), member)
    for ident, path in CONTEXT_IDS.items():
        value = core
        if path:
            for k in path.split('.'): value = value[k]
        add(ident, 'established_context', '/fixed_core' + ('/' + path.replace('.', '/') if path else ''), value)
    if (isinstance(established_work, dict) and established_work.get('status') == 'validated'
            and isinstance(established_work.get('work'), dict) and established_work['work'].get('tasks')):
        add('established_work', 'established_work', '/established_work', established_work)
    aliases = {}

    def alias(name, target):
        if name in records and name != target:
            raise ValueError('Alias collides with canonical reference: ' + name)
        if name in aliases and aliases[name] != target:
            raise ValueError('Ambiguous alias: ' + name)
        if name != target: aliases[name] = target

    alias('fixed_core', 'context:fixed_core')
    for ident, path in CONTEXT_IDS.items():
        if path:
            alias('fixed_core:' + path, ident)
            alias('fixed_core.' + path, ident)
    for member in core['household']['members']:
        for prefix in ('household.members:', 'household.members.', 'fixed_core:household.members.',
                       'fixed_core.household.members.'):
            alias(prefix + member['id'], member['id'])
    # Case-only matches are accepted only when unique across canonical IDs and
    # aliases. Ambiguous case collisions remain unresolved, even for components.
    folded = {}
    for name, target in [(k, k) for k in records] + list(aliases.items()):
        folded.setdefault(name.casefold(), set()).add(target)
    result = {'version': VERSION, 'records': records, 'aliases': aliases,
              'case_aliases': {k: next(iter(v)) for k, v in folded.items() if len(v) == 1},
              # Record pointers address this canonical input envelope: projected
              # base, full assignment list, fixed core and separately supplied work.
              # They are not pointers into the model's compact component payload.
              'binding_sha256': digest({'base': base_values, 'components': assignments, 'fixed_core': core,
                                        'established_work': established_work}),
              'raw_base_sha256': digest(base)}
    result['catalog_sha256'] = digest(result)
    return result


def verify_catalog(value):
    if not isinstance(value, dict) or value.get('version') != VERSION or value.get('catalog_sha256') != digest({k:v for k,v in value.items() if k != 'catalog_sha256'}):
        raise ValueError('Reference catalog integrity check failed')


def prompt_catalog(value):
    """Only IDs go to the model; detailed bindings and aliases remain in receipts."""
    verify_catalog(value)
    return {'version': VERSION, 'catalog_sha256': value['catalog_sha256'],
            **{kind: [r['id'] for r in value['records'].values() if r['kind'] == kind]
               for kind in ('component', 'base', 'established_member', 'established_context', 'established_work')}}


def normalize_references(raw, value):
    """Copy, resolve only known spellings and log every changed array position.

    Unknowns survive for validation. Prose, source labels, ledger values, IDs,
    ordering, duplicate links and selected-entrypoint flags remain untouched.
    """
    verify_catalog(value)
    result = copy.deepcopy(raw); changes = []
    if not isinstance(result, dict) or not isinstance(result.get('details'), list):
        return result, changes
    dynamic_ids = {d.get('id') for d in result['details'] if isinstance(d, dict) and isinstance(d.get('id'), str)}
    dynamic_folded = {ident.casefold() for ident in dynamic_ids}
    for i, detail in enumerate(result['details']):
        if not isinstance(detail, dict) or not isinstance(detail.get('anchor_ids'), list): continue
        for j, old in enumerate(detail['anchor_ids']):
            if not isinstance(old, str) or old in value['records'] or old in dynamic_ids: continue
            new = value['aliases'].get(old, value['case_aliases'].get(old.casefold()))
            if new is None or new == old: continue
            # A new note may occupy a spelling in the same namespace. Do not
            # turn an ambiguous link to that note into a link to a source/member.
            if old.casefold() in dynamic_folded or new.casefold() in dynamic_folded: continue
            detail['anchor_ids'][j] = new
            changes.append({'path': '/details/' + str(i) + '/anchor_ids/' + str(j),
                            'before': old, 'after': new, 'target': copy.deepcopy(value['records'][new]),
                            'catalog_sha256': value['catalog_sha256'],
                            'basis': 'explicit_alias' if old in value['aliases'] else 'unique_case_only_match'})
    return result, changes
