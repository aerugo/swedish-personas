"""Verify saved manual uncommon-anchor traces without inferring retention.

Checks complete eligible-anchor sets, immutable evidence, exact quotes/values
and declared whole-life/whole-portrait reading. Judgments remain Codex readings.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from broad48_selected_trait_inventory import inventory, digest
from verify_broad48_editorial import ROOT, FIELD_MAP, LIST_MAP, DECODE, pointer, typed_equal

VERSION = 'selected-trait-retention-verification-0.1'
STATUSES = {'retained', 'partial', 'absent', 'uncertain'}


def verify_retention(run):
    run = Path(run).resolve()
    hashes = {}

    def read(relative, expected=None):
        path = Path(relative)
        path = path.resolve() if path.is_absolute() else (run / path).resolve()
        if not path.is_relative_to(ROOT):
            raise ValueError('Retention source outside repository')
        data = path.read_bytes()
        actual = hashlib.sha256(data).hexdigest()
        if expected is not None and actual != expected:
            raise ValueError('Retention source hash mismatch: ' + str(relative))
        key = str(path.relative_to(ROOT))
        if key in hashes and hashes[key] != actual:
            raise ValueError('Retention source changed during verification')
        hashes[key] = actual
        return json.loads(data), key, actual

    saved, _, inventory_hash = read('selected_trait_inventory.json')
    for relative in ('manifest.json', 'sampled.json'):
        read(relative, saved['source_sha256'][relative])
    fresh = inventory(run)
    fresh_people = {p['id']: p for p in fresh['people']}
    people = {p['id']: p for p in saved['people']}
    if len(people) != len(saved['people']) or set(people) != set(fresh_people):
        raise ValueError('Inventory sample identity differs')
    # A growing run may now contain additional profiles. The saved inventory is
    # a snapshot; every entry it calls available must still reproduce exactly.
    available = {ident: p for ident, p in people.items() if p['status'] == 'profile_available'}
    for ident, person in available.items():
        without_hash = {k: v for k, v in person.items() if k != 'inventory_entry_sha256'}
        if digest(without_hash) != person['inventory_entry_sha256'] or not typed_equal(person, fresh_people[ident]):
            raise ValueError('Inventory entry differs from current profile: ' + ident)
        read(person['profile_path'], person['profile_sha256'])
    reviewed, cases, counts = set(), [], Counter()
    life_counts, bio_counts = Counter(), Counter()
    for path in sorted((run / 'editorial_reviews' / 'retention').glob('slice*/*.json')):
        review, review_file, review_hash = read(path)
        ident = review['id']
        if ident in reviewed or ident not in available or path.stem != ident:
            raise ValueError('Duplicate, unavailable or misnamed retention review: ' + ident)
        person = available[ident]
        if path.parent.name != 'slice' + str(person['reviewer_slice']) or review.get('reviewer_slice') != person['reviewer_slice']:
            raise ValueError('Retention review slice differs')
        for key in ('profile_sha256', 'inventory_entry_sha256'):
            if review.get(key) != person[key]:
                raise ValueError('Retention identity mismatch: ' + key)
        if review.get('status') != 'complete_selected_low_prevalence_trace':
            raise ValueError('Retention review is not declared complete')
        coverage = review.get('coverage', {})
        if not isinstance(coverage, dict):
            raise ValueError('Retention coverage needs structured declarations')
        fields, lists = coverage.get('fields_read', []), coverage.get('lists_read', [])
        if (len(fields) != 11 or set(fields) != set(FIELD_MAP.values()) or
                len(lists) != 2 or set(lists) != set(LIST_MAP.values()) or
                coverage.get('complete_life_material_read') is not True or
                coverage.get('all_eligible_selected_low_prevalence_anchors_traced') is not True):
            raise ValueError('Retention whole-life/whole-portrait coverage incomplete')
        profile, profile_path, _ = read(person['profile_path'], person['profile_sha256'])
        if any(not isinstance(profile.get('texts', {}).get(f), str) for f in fields) or any(not isinstance(profile.get(k), list) for k in lists):
            raise ValueError('Declared retention fields absent from profile')
        bindings = {'profile': (profile, profile_path, None)}
        for relative, expected in review.get('source_sha256', {}).items():
            doc, key, _ = read(relative, expected)
            bindings[relative] = (doc, key, None)
        for alias, binding in review.get('source_bindings', {}).items():
            decode = binding.get('decode')
            if decode not in (None, DECODE):
                raise ValueError('Unsupported retention source decode')
            doc, key, _ = read(binding['path'], binding['sha256'])
            if decode:
                doc = json.loads(doc['receipt']['request']['messages'][1]['content'])
            if alias in bindings and (bindings[alias][1:] != (key, decode) or not typed_equal(bindings[alias][0], doc)):
                raise ValueError('Conflicting retention source alias')
            bindings[alias] = (doc, key, decode)

        def reference(ref):
            alias = ref.get('binding', 'profile')
            if alias not in bindings:
                raise ValueError('Unbound retention evidence alias')
            doc, key, decode = bindings[alias]
            try:
                value = pointer(doc, ref['json_pointer'])
            except (KeyError, IndexError, TypeError, ValueError) as error:
                raise ValueError('Unresolved retention evidence pointer') from error
            if ('quote' in ref) == ('value' in ref):
                raise ValueError('Retention evidence needs exactly quote or value')
            if 'quote' in ref:
                quote = ref['quote']
                if not isinstance(value, str) or not isinstance(quote, str) or not quote or quote not in value:
                    raise ValueError('Retention exact quote mismatch')
                counts['quotes'] += 1
            else:
                if not typed_equal(value, ref['value']):
                    raise ValueError('Retention typed value mismatch')
                counts['values'] += 1
            counts['references'] += 1
            return {**ref, 'binding': key, **({'decode': decode} if decode else {})}

        def trace_set(key, inventory_key, exhaustive):
            expected = {a['anchor_id']: a for a in person[inventory_key]}
            if exhaustive and key not in review:
                raise ValueError('Retention review requires an explicit trace list, including empty')
            traces = review.get(key, [])
            if not isinstance(traces, list):
                raise ValueError('Retention traces must be a list')
            ids = [t['anchor_id'] for t in traces]
            if len(ids) != len(set(ids)) or not set(ids) <= set(expected) or (exhaustive and set(ids) != set(expected)):
                raise ValueError('Retention eligible-anchor set incomplete or foreign')
            result = []
            for trace in traces:
                anchor = expected[trace['anchor_id']]
                if trace.get('anchor_sha256') != anchor['anchor_sha256']:
                    raise ValueError('Retention anchor hash mismatch')
                if 'saved_prevalence' in trace and not typed_equal(trace['saved_prevalence'], anchor['saved_prevalence']):
                    raise ValueError('Retention saved prevalence changed')
                if 'assignment_origin' in trace and trace['assignment_origin'] != anchor['origin']:
                    raise ValueError('Retention assignment origin changed')
                if trace.get('life_status') not in STATUSES or trace.get('biography_status') not in STATUSES:
                    raise ValueError('Unsupported retention status')
                if not isinstance(trace.get('comment'), str) or not trace['comment'].strip():
                    raise ValueError('Retention trace needs semantic reading comment')
                refs = trace.get('references', [])
                if not isinstance(refs, list) or not refs:
                    raise ValueError('Retention trace lacks bound evidence')
                checked = [reference(ref) for ref in refs]
                result.append({**trace, 'saved_prevalence': anchor['saved_prevalence'], 'references': checked})
                if exhaustive:
                    life_counts[trace['life_status']] += 1
                    bio_counts[trace['biography_status']] += 1
            return result

        low = trace_set('selected_low_prevalence_traces', 'selected_low_prevalence', True)
        unknown = trace_set('high_salience_unknown_traces', 'selected_high_salience_unknown_prevalence', False)
        reviewed.add(ident)
        cases.append({'id': ident, 'name': person['name'], 'ordinal': person['ordinal'],
            'reviewer_slice': person['reviewer_slice'], 'review_file': review_file, 'review_sha256': review_hash,
            'profile_sha256': person['profile_sha256'], 'inventory_entry_sha256': person['inventory_entry_sha256'],
            'coverage': coverage, 'selected_low_prevalence_traces': low, 'high_salience_unknown_traces': unknown})
    for relative, expected in hashes.items():
        if hashlib.sha256((ROOT / relative).read_bytes()).hexdigest() != expected:
            raise ValueError('Retention source changed during final verification')
    cases.sort(key=lambda c: c['ordinal'])
    return {'version': VERSION, 'evidence_integrity_passed': True, 'cohort_accepted': False,
        'review_kind': 'Codex semantic readings; not independent human validation or an API judge',
        'inventory_sha256': inventory_hash,
        'coverage': {'sampled_people': len(people), 'inventory_profiles_available': len(available),
            'profiles_with_completed_retention_review': len(cases),
            'eligible_selected_low_prevalence_anchors': sum(len(p['selected_low_prevalence']) for p in available.values()),
            'reviewed_selected_low_prevalence_anchors': sum(len(c['selected_low_prevalence_traces']) for c in cases),
            'unreviewed_available_ids': [p['id'] for p in saved['people'] if p['id'] in available and p['id'] not in reviewed],
            'all_available_profiles_reviewed': len(cases) == len(available),
            'new_profiles_after_inventory': [p['id'] for p in fresh['people'] if p['status'] == 'profile_available' and p['id'] not in available]},
        'recorded_outcomes': {'life': dict(life_counts), 'biography': dict(bio_counts)},
        'verification_counts': {**dict(counts), 'source_files': len(hashes)}, 'cases': cases,
        'source_sha256_repository_relative': hashes,
        'verifier_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'limits': ['Coverage is a verified declaration, not independent observation that reading occurred.',
            'Exact evidence verification does not validate the semantic retention judgment, including an absence judgment.',
            'The denominator is the saved event probability and scope, not a whole-person joint likelihood. Unknown-prevalence anchors remain separate.',
            'Omission is not automatic failure. No semantic inference, text matching, quality threshold or cohort acceptance is performed.']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = verify_retention(args.run)
    output = args.output or args.run / 'retention_review_audit.json'
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: result[k] for k in ('coverage', 'recorded_outcomes', 'verification_counts')}))


if __name__ == '__main__':
    main()
