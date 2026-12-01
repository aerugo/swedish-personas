"""Inventory selected uncommon anchors for exhaustive manual retention tracing.

Reads saved selection metadata only. No new draws, probability calculations,
text matching, inference or automatic must-mention rule.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
from rich_pipeline import digest
from rich_writer_interface import FIELD_MAP, LIST_MAP

VERSION = 'selected-trait-retention-inventory-0.1'
MAX_PREVALENCE = 0.10
MIN_UNKNOWN_SALIENCE = 0.70
KNOWN_BASES = {'source_eligible_marginal', 'source_conditional_or_derived_partition',
               'source_sex_conditional', 'evidence_informed_approximate_model_prior',
               'model_prior_any_parent_loss', 'source_cohort_cumulative_with_transport_assumptions',
               'model_assignment_distribution_conditioning_unresolved'}


def inventory(run):
    run = Path(run).resolve()
    bindings = {}
    def read(relative):
        data = (run / relative).read_bytes()
        bindings[relative] = hashlib.sha256(data).hexdigest()
        return json.loads(data)
    rows, manifest = read('sampled.json'), read('manifest.json')
    if digest(rows) != manifest['sample_sha256'] or len(rows) != manifest['n']:
        raise ValueError('Sample identity mismatch')
    ids = [row['id'] for row in rows]
    if len(set(ids)) != len(ids):
        raise ValueError('Duplicate sampled ID')
    saved_ids = {p.stem for p in (run / 'profiles').glob('*.json')}
    if not saved_ids <= set(ids):
        raise ValueError('Foreign profile files')
    failures = read('failures.json') if (run / 'failures.json').exists() else []
    failure_ids = {row['id'] for row in failures}
    people, bases = [], Counter()
    for ordinal, row in enumerate(rows, 1):
        ident = row['id']
        person = {'id': ident, 'name': row['base'].get('name'), 'ordinal': ordinal,
                  'reviewer_slice': (ordinal - 1) % 3 + 1, 'status': 'profile_available' if ident in saved_ids else 'failed_without_profile' if ident in failure_ids else 'profile_not_yet_available',
                  'profile_path': f'profiles/{ident}.json', 'selected_low_prevalence': [],
                  'selected_high_salience_unknown_prevalence': []}
        people.append(person)
        if ident not in saved_ids:
            continue
        profile = read(person['profile_path'])
        if profile['id'] != ident:
            raise ValueError('Profile ID mismatch')
        person['profile_sha256'] = bindings[person['profile_path']]
        person['context_paths'] = {'base': '/base', 'components': '/selected_components',
            'life': '/life_record', 'fixed_work': '/established_work',
            'texts': {key: '/texts/' + key for key in FIELD_MAP.values()},
            'lists': {key: '/' + key for key in LIST_MAP.values()}}
        components = {value['id']: i for i, value in enumerate(profile['selected_components'])}
        if len(components) != len(profile['selected_components']):
            raise ValueError('Duplicate selected components')
        selected = profile['narrative_selection']['anchors']['selected']
        candidates = {value['id']: value for value in profile['narrative_selection']['anchors']['candidates']}
        if len({a['id'] for a in selected}) != len(selected):
            raise ValueError('Duplicate selected anchors')
        for index, anchor in enumerate(selected):
            if anchor.get('selected') is not True or anchor != candidates.get(anchor['id']):
                raise ValueError('Selected anchor differs from saved candidate: ' + ident + '/' + anchor['id'])
            p = anchor.get('prevalence', {}).get('probability')
            floor = anchor.get('salience', {}).get('floor', 0)
            if p is not None and (type(p) not in (int, float) or not math.isfinite(p) or not 0 <= p <= 1):
                raise ValueError('Invalid saved prevalence')
            low = p is not None and p <= MAX_PREVALENCE
            high_unknown = p is None and type(floor) in (int, float) and floor >= MIN_UNKNOWN_SALIENCE
            if not low and not high_unknown:
                continue
            prevalence = anchor['prevalence']
            if low and (prevalence.get('basis') not in KNOWN_BASES or not prevalence.get('source_ids')):
                raise ValueError('Low prevalence lacks a known reviewed adapter/source: ' + ident + '/' + anchor['id'])
            refs = set(anchor.get('anchor_ids', [])) | {anchor['id']}
            item = {'anchor_id': anchor['id'], 'description': anchor['content'], 'value': anchor.get('value'),
                'origin': anchor.get('origin'), 'anchor_ids': anchor.get('anchor_ids', []),
                'selected_pointer': f'/narrative_selection/anchors/selected/{index}',
                'anchor_sha256': digest(anchor), 'saved_prevalence': prevalence,
                'saved_salience': anchor.get('salience'),
                'component_pointers': ['/selected_components/' + str(components[k]) for k in sorted(refs) if k in components],
                'direct_life_detail_pointers': ['/life_record/details/' + str(i) for i, detail in enumerate(profile.get('life_record', {}).get('details', [])) if refs & set(detail.get('anchor_ids', []))],
                'direct_major_attribute_pointers': ['/life_record/major_attributes/' + str(i) for i, major in enumerate(profile.get('life_record', {}).get('major_attributes', [])) if refs & set(major.get('component_ids', []))],
                'trace_status': 'unreviewed'}
            if low:
                person['selected_low_prevalence'].append(item)
                bases[prevalence['basis']] += 1
            else:
                person['selected_high_salience_unknown_prevalence'].append(item)
        person['inventory_entry_sha256'] = digest(person)
    for relative, expected in bindings.items():
        if hashlib.sha256((run / relative).read_bytes()).hexdigest() != expected:
            raise ValueError('Inventory source changed during read: ' + relative)
    available = [p for p in people if p['status'] == 'profile_available']
    return {'version': VERSION, 'created_utc': datetime.now(timezone.utc).isoformat(),
        'definition': {'selected_probability_at_most': MAX_PREVALENCE,
            'probability': 'Exact saved reviewed-adapter event probability within its recorded scope, including explicitly labelled model priors; not automatically an empirical prevalence, whole-person likelihood or newly inferred Sweden-wide rate.',
            'high_salience_unknown_minimum_saved_floor': MIN_UNKNOWN_SALIENCE,
            'unknown_prevalence': 'Separate review context only; never added to the low-prevalence denominator.',
            'denominator': 'Selected anchors with a reviewed saved event probability <=0.10, among available profiles. One person can contribute multiple distinct anchors.',
            'not_covered': 'Unselected rare assignments, all other common anchors, and traits without a reviewed prevalence adapter are outside this low-prevalence denominator.'},
        'counts': {'sampled_people': len(rows), 'profiles_available': len(available),
            'people_with_selected_low_prevalence': sum(bool(p['selected_low_prevalence']) for p in available),
            'selected_low_prevalence_anchors': sum(len(p['selected_low_prevalence']) for p in available),
            'selected_high_salience_unknown_anchors': sum(len(p['selected_high_salience_unknown_prevalence']) for p in available),
            'low_prevalence_by_saved_basis': dict(bases)},
        'people': people, 'source_sha256': bindings,
        'inventory_code_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'review_supplement': {'file': 'editorial_reviews/retention/sliceN/ID.json',
            'required_identity': ['id', 'profile_sha256', 'inventory_entry_sha256'],
            'selected_low_prevalence_traces': [{'anchor_id': 'exact inventory anchor ID', 'anchor_sha256': 'exact inventory anchor hash',
                'life_status': 'retained|partial|absent|uncertain', 'biography_status': 'retained|partial|absent|uncertain',
                'comment': 'Short semantic reading: scope, relationship to the person, and any unresolved issue.',
                'references': [{'binding': 'profile', 'json_pointer': '/life_record/... or /texts/...', 'quote': 'exact excerpt, or value for a structured source'}]}],
            'coverage': 'Read life material and all eleven fields before judging absence. Trace every selected_low_prevalence entry exactly once, including an explicit empty list if none.',
            'high_salience_unknown_traces': 'Optional separate list using the same schema; do not silently mix into the uncommon denominator.',
            'meaning': 'Retained: the event meaning survives; partial: recognisable but materially narrowed/blurred; absent: no meaningful reference anywhere; uncertain: the reading does not establish a defensible classification.',
            'no_enforcement': 'Omission is an observation, not automatic failure or an instruction to insert every trait. No keyword matching or new model call.'},
        'limits': ['Current snapshot, not a completed cohort unless all profiles are available.',
            'Direct life references are structural pointers, not automatic retention judgments; indirect or unanchored prose must also be read.',
            'No manual literary/semantic outcomes are assigned by this inventory.']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = inventory(args.run)
    output = args.output or args.run / 'selected_trait_inventory.json'
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(result['counts']))


if __name__ == '__main__':
    main()
