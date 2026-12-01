"""Offline, research-only extraction; no persona sampling or source mutation."""
import hashlib
import itertools
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RAW = HERE / 'raw'
STATES = ('Sambo4', 'Sambo5', 'Sambo6', 'EnsamMor', 'EnsamFar', 'Annan')
SUPPORT = {'SBMB25': ('Sambo4', 'Sambo5', 'Sambo6', 'Annan'),
           'ESMB25': ('EnsamMor', 'EnsamFar', 'Annan')}


def load(name):
    return json.loads((RAW / name).read_text())


def cell(table, **coords):
    assert set(coords) == set(table['id']), 'All source coordinates must be explicit'
    offset = 0
    for key, size in zip(table['id'], table['size']):
        index = table['dimension'][key]['category']['index']
        offset = offset * size + index[coords[key]]
    values = table['value']
    return values.get(str(offset)) if isinstance(values, dict) else values[offset]


def counts(table, age, sex, background):
    return {state: cell(table, Kon=sex, Alder=str(age), Familjetyp=state,
                        UtlBakgrund=background, UtbNivaForalder='30',
                        ContentsCode='000000UJ', Tid='2025') for state in STATES}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    table = load('LE0102T17_data.json')
    regional = load('LE0102T18N23_data.json')
    for name in ('LE0102T17', 'LE0102T18N23'):
        receipt = load(name + '_receipt.json')
        for suffix, key in [('data', 'response_sha256'), ('query', 'query_sha256'), ('metadata', 'metadata_sha256')]:
            assert digest(RAW / (name + '_' + suffix + '.json')) == receipt[key]
    checks = []
    for sex, age, state in itertools.product(('5+6', '5', '6'), ('0-17', '0-21'), STATES):
        a = counts(table, age, sex, 'TotalC')[state]
        b = cell(regional, Region='00', Kon=sex, Alder=age, Familjetyp=state,
                 ContentsCode='000001FD', Tid='2025')
        assert a == b, (sex, age, state, a, b)
        checks.append({'sex': sex, 'age': age, 'state': state, 'count': a})
    rows = []
    for age, sex, background in itertools.product(range(18), ('5', '6'), ('1', '2')):
        c = counts(table, age, sex, background)
        assert all(type(n) is int and n >= 0 for n in c.values()), c
        n = sum(c.values())
        assert n > 0
        models = {}
        for kind, support in SUPPORT.items():
            denom = sum(c[s] for s in support)
            assert denom > 0
            models[kind] = {'origin': 'model_prior_assignment', 'compatible_states': list(support),
                            'compatible_count_sum': denom,
                            'probabilities': {s: c[s] / denom for s in support},
                            'empirical_household_family_joint': False,
                            'parental_loss_conditional_observed': False}
        rows.append({'age': age, 'registered_sex_code': sex, 'background_code': background,
                     'parent_education_code': '30', 'source_counts': c, 'source_denominator': n,
                     'source_probabilities': {s: count / n for s, count in c.items()},
                     'proposed_compatible_pool_models': models})
    older_missing = []
    for age, sex, background in itertools.product(range(18, 22), ('5', '6'), ('1', '2')):
        c = counts(table, age, sex, background)
        if any(v is None for v in c.values()):
            older_missing.append({'age': age, 'sex': sex, 'background': background,
                                  'missing_states': [k for k,v in c.items() if v is None]})
    paths = sorted(p for p in RAW.iterdir() if p.is_file())
    source_hashes = {str(p.relative_to(ROOT)): digest(p) for p in paths}
    candidate = {
        'version': 'child-registered-family-role-research-0.1', 'status': 'research_candidate_not_activated',
        'component_id_proposal': 'child_registered_family_type',
        'source': {'id': 'scb_child_family_type_2025', 'publisher': 'SCB', 'table': 'LE0102T17',
                   'url': 'https://www.statistikdatabasen.scb.se/pxweb/sv/ssd/START__LE__LE0102__LE0102B/LE0102T17/',
                   'reference_period': '31 December 2025', 'year': 2025, 'unit': 'registered_home_living_child_or_young_person',
                   'source_universe': 'Hemmaboende barn och unga 0–21 år in Barnregistret; rows here restricted to ages0–17.',
                   'table_updated': table.get('updated'), 'parent_education': 'total; not the focal child education',
                   'geography': 'Sweden national; no inferred municipality conditional',
                   'states': table['dimension']['Familjetyp']['category']['label'],
                   'measurement_boundary': ['Register family type, not actual time-sharing residence or legal custody.',
                     'Original parents include biological or adoptive parents.',
                     'No cause, separation date, nonresident-parent contact, bereavement or relationship quality inferred.',
                     'Annan is not an orphan/foster-care diagnosis and remains compatible with BBarn.']},
        'proposed_eligibility': {'age_inclusive': [0, 17], 'household_position': 'BBarn',
            'household_types': list(SUPPORT),
            'registered_sex_mapping': {'1': '5', '2': '6'},
            'background_mapping': {'utrikes född': '1', 'inrikes född med två utrikes födda föräldrar': '1',
              'inrikes född med två inrikes födda föräldrar': '2',
              'inrikes född med en inrikes och en utrikes född förälder': '2'},
            'parental_loss_by_current_age_required_value': 'none',
            'positive_loss_policy': 'unavailable_parent_identity_scope_unresolved; preserve existing assignments',
            'unknown_loss_policy': 'unavailable_missing_or_ambiguous_parental_loss_scope',
            'unsupported_household_policy': 'unavailable; do not replace existing household state or force nuclear family',
            'unknown_or_missing_cell_policy': 'unavailable; never null-to-zero or substitute total sex/background silently'},
        'model_assumptions': [
            'Joining Barnregistret family types to independently sampled Hushallsregister types is modeled; BBarn is not identical to Barnregistret home-living eligibility.',
            'Compatibility support only: SBMB25 retains both-original/mother-step/father-step/Annan; ESMB25 retains lone-mother/lone-father/Annan.',
            'Within each retained support the empirical relative weights are preserved. The resulting conditional is not a published household-by-family distribution.',
            'Applying all-child source weights after a no-parental-loss gate is an unmeasured transport; no loss-specific empirical conditional is claimed.',
            'Excluded positive-loss cases remain valid personas; no family state is erased or replaced based on an unresolved biological/adoptive parent linkage.',
            'Source register inference can miss unmarried same-sex couples without shared children; its inference rules must not become fictional-family prohibitions.'
        ],
        'rarity_policy': {'empirical_probability': 'source_probabilities[selected_state]',
                          'empirical_denominator': 'source_denominator; exact age/registered sex/background, parent education total',
                          'selection_probability': 'proposed_compatible_pool_models[household_type].probabilities[selected_state]',
                          'do_not_claim': 'The empirical source probability is not a national all-person rate or household/loss-conditioned prevalence.'},
        'source_sha256': source_hashes, 'cells': rows}
    audit = {'status': 'offline_source_extraction_verified_not_population_or_prose_acceptance',
             'complete_eligible_age_sex_background_cells': len(rows),
             'eligible_published_state_counts': len(rows) * len(STATES),
             'national_cross_table_counts_agree': len(checks),
             'cross_table_checks': checks, 'age18_21_total_cells': 16,
             'age18_21_incomplete_cells': older_missing,
             'all_raw_table_missing_cells': sum(v is None for v in table['value']),
             'source_sha256': source_hashes}
    assert len(rows) == 72 and len(checks) == 36
    for name, value in [('family_role_candidate.json', candidate), ('source_audit.json', audit)]:
        (HERE / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: audit[k] for k in ('complete_eligible_age_sex_background_cells', 'eligible_published_state_counts', 'national_cross_table_counts_agree', 'all_raw_table_missing_cells')}))
    print('older incomplete', len(older_missing))


if __name__ == '__main__':
    main()
