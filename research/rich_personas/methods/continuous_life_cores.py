"""Reconciled fixed cores for the declared four-person continuous-life experiment.

Offline research preparation only. Never changes source profiles or calls a model.
Old prose/details remain in archive-only source_profile, never in core. The one
archived background entrypoint is carried separately and cannot reference a new
material note by its old ID. Returned cases are independent of source-run location.
"""
import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(Path(__file__).parent))
from rich_pipeline import validate_life, LIFE_SCHEMA_VERSION
from rich_family import validate_family, family_diagnostics
from rich_work import load_frozen_assets, work_context, validate_work
from writer_demonstration_run import source_cases

VERSION = 'continuous-fixed-life-cores-0.1'
BASELINE = ROOT / 'artifacts/rich/gemma_notes_work_v1_replay8'
HOUSEHOLD_DEFINITION_SOURCE = {
    'url': 'https://www.statistikdatabasen.scb.se/pxweb/sv/ssd/START__BE__BE0101__BE0101S/HushallT06CKM/',
    'publisher': 'Statistics Sweden (SCB)',
    'locator': 'Viktiga fotnoter: household-position definitions, especially other person',
    'verified_on': '2026-11-29',
    'meaning': 'Other person excludes positions classified as child, lone parent, cohabiting partner or married/registered partner within the household.',
    'scope': 'Definition constrains household-role compatibility only; it does not establish this fictional person’s address, spouse residence or another resident.',
}
CASE_IDS = (
    '6ae817a8c3c32d8710723db306e19254',
    'b5aff478f73fa113f523f4fd1abc0d88',
    'efb5ebbcacb7983850909e61fd81a7e4',
    '19a83db5769a9e637dd6ada04fcb4f97',
)


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(',', ':')).encode()).hexdigest()


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def at(value, pointer):
    for key in pointer.lstrip('/').split('/'):
        value = value[int(key)] if isinstance(value, list) else value[key.replace('~1', '/').replace('~0', '~')]
    return value


def component_ref(profile, ident):
    return '/selected_components/' + str(next(i for i, c in enumerate(profile['selected_components']) if c['id'] == ident))


def evidence(profile, *pointers):
    return [{'source_profile_json_pointer': p, 'value': copy.deepcopy(at(profile, p))} for p in pointers]


def reconcile(profile):
    """Make only the declared shared corrections; all untouched keys stay exact."""
    core = copy.deepcopy(profile['life_record'])
    old_details = core.pop('details')
    changes = [{
        'source_json_pointer': '/life_record/details', 'core_json_pointer': '/details',
        'operation': 'exclude_material_from_core', 'old': old_details, 'new_present': False,
        'reason': 'Both arms generate fresh material. Archived notes are not fixed history; the separately bound background entrypoint is the single declared material exception.',
        'evidence': [],
    }]
    reviews = []

    def replace(pointer, new, reason, refs):
        old = copy.deepcopy(at(core, pointer))
        parent_pointer, key = pointer.rsplit('/', 1)
        parent = at(core, parent_pointer) if parent_pointer else core
        parent[int(key) if isinstance(parent, list) else key] = copy.deepcopy(new)
        changes.append({'source_json_pointer': '/life_record' + pointer,
                        'core_json_pointer': pointer, 'operation': 'replace',
                        'old': old, 'new_present': True, 'new': copy.deepcopy(new),
                        'reason': reason, 'evidence': evidence(profile, *refs)})

    if profile['id'] == CASE_IDS[0]:
        reviews.append({
            'status': 'preserved_compatible_ambiguity',
            'source_json_pointer': '/life_record/timeline/1',
            'reason': 'Avslutade grundskolans tidiga år at age14 does not explicitly assert completion of nine years. Retain the event and age; do not replace it with an invented qualification. The archived ninth-grade detail is excluded with all details. Highest completed education remains shorter than nine years.',
            'evidence': evidence(profile, '/life_record/timeline/1', '/base/education_level', '/base/grounded_dossier/facts/4'),
        })
        reviews.append({
            'status': 'preserved_unusual_compatible_combination',
            'reason': 'Resident Leo is a social child, not a registered own child. Church membership, belief, unaffiliated self-description and low religious importance are different measures; none is overwritten.',
            'evidence': evidence(profile, '/life_record/household/members/2',
                *(component_ref(profile, x) for x in ('registered_own_child_count_group', 'church_of_sweden_membership', 'belief_in_god', 'personal_religious_affiliation', 'religion_personal_importance'))),
        })
    elif profile['id'] == CASE_IDS[1]:
        replace('/household/description',
                'Bor ensam i en lägenhet i Falun; är gift med Lars, som bor på annan adress.',
                'Disambiguate living alone from unmarried/separated civil status using both fixed marriage and the nonresident spouse; do not invent the reason for separate homes.',
                ['/base/marital_status', component_ref(profile, 'household_person_position'), '/life_record/household/members/1'])
        reviews.append({
            'status': 'preserved_compatible_family_chronology',
            'reason': 'Three nonresident children and all three linked births agree with current ages. No added grandchildren, life events or explanation of the separate homes.',
            'evidence': evidence(profile, '/life_record/household/members', '/life_record/timeline', component_ref(profile, 'registered_own_child_count_group')),
        })
    elif profile['id'] == CASE_IDS[2]:
        reviews.append({
            'status': 'preserved_without_substantive_change',
            'reason': 'Preserve preschool context and all four household members/ages. New play may be fictional, but no clinical growth, ideal health or developmental advantage is established by this core.',
            'evidence': evidence(profile, '/life_record/current_activity', '/life_record/household', '/base/grounded_dossier/field_states/healthcare_persona'),
        })
    elif profile['id'] == CASE_IDS[3]:
        economy_index = next(i for i, a in enumerate(core['major_attributes']) if a['attribute'] == 'ekonomisk status')
        econ = '/major_attributes/' + str(economy_index)
        refs = [component_ref(profile, x) for x in ('ulf_E216', 'ulf_E222', 'ulf_E640', 'ulf_economic_ease')]
        replace(econ + '/component_ids', ['ulf_E216', 'ulf_E222', 'ulf_E640', 'ulf_economic_ease'],
                'Bind the retained limited-margin summary to the actual cash-margin measure and the simultaneously preserved economic-ease response.', refs)
        replace(econ + '/reason',
                'Har inte råd att laga en måltid med kött, kyckling, fisk eller vegetariskt alternativ varannan dag, eller att varje vecka spendera en mindre summa på sig själv. Kan inte klara en oväntad utgift på 14 000 kronor inom en månad utan lån eller hjälp. Uppger samtidigt att det är lätt eller mycket lätt att få hushållsekonomin att gå ihop.',
                'Replace a loose protein-rich-meals/general-weekly-expenses explanation with the scoped source definitions; neither economic ease nor a particular constraint cancels the other.', refs)
        reviews.append({
            'status': 'preserved_supported_base_health',
            'reason': 'Base fact f008 really assigns the BMI30-or-higher self-report category. Preserve it unchanged. A struggle with weight is optional compatible fiction, not an empirical consequence, mandatory material or an intrinsically invalid detail.',
            'evidence': evidence(profile, '/base/grounded_dossier/facts/7'),
        })
        reviews.append({
            'status': 'preserved_compatible_family_chronology',
            'reason': 'Leo is eight and nonresident. Birth when Fredrik was32 and leaving the household when he was34 are arithmetically compatible; do not invent an adult child or grandchildren.',
            'evidence': evidence(profile, '/life_record/household/members/2', '/life_record/timeline/3', '/life_record/timeline/4'),
        })
        household = copy.deepcopy(core['household'])
        household['description'] = ('Fredrik är gift med Maria, som bor på annan adress. '
                                    'Han delar en hyresrätt i Borgholm med en annan vuxen.')
        household['members'][1]['co_resident'] = False
        household['members'].append({
            'id': 'r3', 'name': None, 'relation': 'annan vuxen i det delade boendet',
            'age': None, 'co_resident': True, 'registered_own_child': False,
            'household_child_position': False,
        })
        replace('/household', household,
                'Shared fictional reconciliation in both experimental arms: retain marriage, but Maria lives elsewhere; Fredrik shares the rental home with an unnamed adult whose age and gender are not established. This resolves the fixed Bbild role without changing empirical draws, Leo, timeline, marriage quality or inventing a reason for separate addresses.',
                ['/base/marital_status', component_ref(profile, 'household_person_position'),
                 component_ref(profile, 'household_resident_child_count_group'), '/life_record/household'])
        changes[-1]['origin'] = 'shared_fictional_reconciliation'
        changes[-1]['definition_evidence'] = copy.deepcopy(HOUSEHOLD_DEFINITION_SOURCE)
        reviews.append({
            'status': 'resolved_by_shared_fictional_reconciliation',
            'reason': 'SCB defines Bbild as neither household partner nor child/lone parent. A co-resident spouse therefore conflicts with the assigned role even if another adult were added. The source constrains the role; nonresident Maria and the unspecified resident adult are a deliberately shared fictional setup, not sourced individual facts. All events and ages already established remain unchanged.',
            'evidence': evidence(profile, component_ref(profile, 'household_person_position'), '/life_record/household'),
            'definition_evidence': copy.deepcopy(HOUSEHOLD_DEFINITION_SOURCE),
        })
    return core, {'changes': changes, 'reviewed_preservations_and_open_issues': reviews}


def fixed_entrypoint(prior):
    plan = prior['entrypoint_plan']
    selected = plan['selected']
    return {
        'version': VERSION + '/archived-entrypoint',
        'target_field': plan['target_field'], 'text': selected['text'],
        'anchor_ids': copy.deepcopy(selected['anchor_ids']), 'origin': selected['origin'],
        'archived_detail_id': selected['detail_id'],
        'archived_plan_sha256': digest(plan), 'archived_life_sha256': digest(prior['life_record']),
        'content_sha256': hashlib.sha256(selected['text'].encode()).hexdigest(),
        'meaning': 'Gemensam fryst redaktionell ingång från det tidigare underlaget. archived_detail_id hör endast till det arkiverade livet och identifierar ingen ny materialanteckning. Uppgiften är redaktionellt stoff, inte ytterligare statistisk evidens.',
    }


def validate_case(case, assets):
    prior, core, row = case['source_profile'], case['core'], case['row']
    assert prior['id'] == row['id'] == case['id']
    assert prior['base'] == row['base']
    assert prior['initial_components'] == row['components']['assignments']
    assert case['anchors'] == prior['narrative_selection']['anchors']
    assert case['established_work'] == prior['established_work']
    assert 'details' not in core and 'life_account_sv' not in core and 'texts' not in core
    # Existing validate_life returns early without material. A temporary sentinel
    # lets its real core checks run; it is never saved as experimental material.
    temporary = copy.deepcopy(core)
    temporary['details'] = [{'id': 'validation_only_age',
        'text': 'Personens fastställda ålder är ' + str(row['base']['age']) + ' år.',
        'anchor_ids': ['base:age'], 'origin': 'derived', 'significance': 'incidental'}]
    errors = validate_life(temporary, row, prior['selected_components'],
                          schema_version=LIFE_SCHEMA_VERSION, context_references=True,
                          established_work=case['established_work'])
    family_errors = validate_family(core, row['base'], prior['selected_components'], require_schema=True)
    if errors or family_errors:
        raise ValueError(case['id'] + ': invalid fixed core: ' + repr(errors + family_errors))
    assert work_context(prior['work_record'], assets) == case['established_work']
    work = prior['work_record']['work']
    if work is not None:
        validate_work(work, prior['work_record']['occupation_code'], assets['catalogue'])
    assert fixed_entrypoint(prior) == case['entrypoint']
    return {'life_schema': LIFE_SCHEMA_VERSION, 'validate_life_errors': errors,
        'validate_family_errors': family_errors,
        'family_diagnostics': family_diagnostics(core, row['base'], prior['selected_components'], require_schema=True),
        'work_catalogue_validated': work is not None, 'work_context_exactly_preserved': True,
        'base_initial_components_anchors_unchanged': True,
        'scope': 'Structural life checks, explicit family counts and linked-event arithmetic, plus original work-catalogue validation. These do not prove all free-text meanings or source compatibility. A validation-only age detail was used transiently, not persisted.',
    }


def build_cases(source_run=BASELINE):
    source_run = Path(source_run).resolve()
    manifest, registry, old_cases, checks, source_hashes = source_cases(source_run)
    by_id = {case['id']: case for case in old_cases}
    assert set(CASE_IDS) <= set(by_id)
    assets = load_frozen_assets(source_run, manifest['prelife_work'])
    cases = []
    for ident in CASE_IDS:
        old = by_id[ident]
        prior = copy.deepcopy(old['source_profile'])
        core, reconciliation = reconcile(prior)
        case = {
            'id': ident, 'row': copy.deepcopy(old['row']), 'source_profile': prior,
            'core': core, 'core_sha256': digest(core), 'anchors': copy.deepcopy(old['anchors']),
            'established_work': copy.deepcopy(old['established_work']),
            'entrypoint': fixed_entrypoint(prior), 'source_hashes': dict(source_hashes),
            'reconciliation': reconciliation,
            'source_validation': next(copy.deepcopy(c) for c in checks if c['id'] == ident),
        }
        case['validation'] = validate_case(case, assets)
        # Recover the exact archived life by reversing only the recorded changes.
        restored = copy.deepcopy(core)
        for change in reversed(reconciliation['changes']):
            pointer = change['core_json_pointer']
            parent_pointer, key = pointer.rsplit('/', 1)
            parent = at(restored, parent_pointer) if parent_pointer else restored
            parent[int(key) if isinstance(parent, list) else key] = copy.deepcopy(change['old'])
        assert restored == prior['life_record'], 'Unlogged change to archived life core'
        cases.append(case)
    return cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-run', type=Path, default=BASELINE)
    args = parser.parse_args()
    cases = build_cases(args.source_run)
    methods = Path(__file__).parent
    output = {'version': VERSION, 'status': 'ready_for_freeze',
              'source_run': str(args.source_run.resolve()), 'case_ids': list(CASE_IDS),
              'builder_sha256': file_hash(__file__), 'cases_sha256': digest(cases), 'cases': cases}
    reconciliation = {'version': VERSION, 'status': 'ready_for_freeze',
        'source_run': str(args.source_run.resolve()), 'case_ids': list(CASE_IDS),
        'builder_sha256': file_hash(__file__), 'cases_sha256': digest(cases),
        'policy': 'No base, initial/selected component, anchor, work, established family age or linked event is resampled. Fredrik’s household-role mismatch is resolved by the explicitly logged shared fictional setup; the source definition does not establish its personal details. Archived details and finished prose are excluded from model material. Only the separately bound background entrypoint carries old material. Validator success is not a prose-quality or population acceptance.',
        'cases': [{'id': c['id'], 'name': c['source_profile']['base']['name'],
                   'source_profile_path': 'profiles/' + c['id'] + '.json',
                   'source_profile_file_sha256': c['source_hashes']['profiles/' + c['id'] + '.json'],
                   'core_sha256': c['core_sha256'], 'entrypoint': c['entrypoint'],
                   **c['reconciliation'], 'validation': c['validation']} for c in cases]}
    (methods / 'continuous_life_cores.json').write_text(json.dumps(output, ensure_ascii=False, indent=2) + '\n')
    (methods / 'continuous_life_reconciliation.json').write_text(json.dumps(reconciliation, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'cases': len(cases), 'ids': list(CASE_IDS), 'cases_sha256': digest(cases),
        'life_family_validations': len(cases), 'work_validations': sum(c['validation']['work_catalogue_validated'] for c in cases),
        'unresolved_reviews': sum(x['status'] == 'unresolved_requires_root_review' for c in cases for x in c['reconciliation']['reviewed_preservations_and_open_issues']),
        'inference_calls': 0}, ensure_ascii=False))

if __name__ == '__main__':
    main()
