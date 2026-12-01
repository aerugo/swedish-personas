"""Verify reading coverage, file bindings and exact evidence, not editorial truth."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FIELDS = ('persona', 'cultural_background', 'professional_persona', 'skills_and_expertise',
          'hobbies_and_interests', 'career_goals_and_ambitions', 'sports_persona',
          'arts_persona', 'travel_persona', 'culinary_persona', 'healthcare_persona')
LISTS = ('skills_and_expertise_list', 'hobbies_and_interests_list')
KINDS = {'strength', 'clear_error', 'source_conflict', 'omission',
         'editorial_preference', 'compatible_fiction', 'unresolved'}


def pointer(value, path):
    if path == '':
        return value
    if not isinstance(path, str) or not path.startswith('/'):
        raise ValueError('Invalid JSON pointer')
    for key in path[1:].split('/'):
        key = key.replace('~1', '/').replace('~0', '~')
        value = value[int(key)] if isinstance(value, list) else value[key]
    return value


def verify(run):
    run = Path(run).resolve()
    files, reviews, findings, references = {}, {}, Counter(), Counter()
    documents, summaries = {}, []

    def read(relative, expected=None):
        path = (ROOT / relative).resolve()
        if not path.is_relative_to(ROOT):
            raise ValueError('Evidence path escapes repository')
        raw = path.read_bytes()
        sha = hashlib.sha256(raw).hexdigest()
        if expected is not None and expected != sha:
            raise ValueError('Changed evidence: ' + relative)
        if relative in files and files[relative] != sha:
            raise ValueError('Evidence changed while verifying: ' + relative)
        files[relative] = sha
        if relative not in documents:
            if path.suffix == '.jsonl':
                documents[relative] = [json.loads(line) for line in raw.decode().splitlines() if line.strip()]
            elif path.suffix == '.json':
                documents[relative] = json.loads(raw)
            else:
                documents[relative] = raw.decode()
        return documents[relative]

    profiles = [json.loads(line) for line in (run / 'profiles.jsonl').read_text().splitlines() if line.strip()]
    expected_ids = {p['id'] for p in profiles}
    for review_path in sorted((run / 'editorial_reviews').glob('*.json')):
        relative = str(review_path.relative_to(ROOT))
        review = read(relative)
        bindings = review.get('source_sha256', {})
        if not review.get('scope') or not bindings:
            raise ValueError('Missing scope or bindings: ' + relative)
        for path, sha in bindings.items():
            read(path, sha)
        for person in review['profiles']:
            ident = person['id']
            if ident in reviews or ident not in expected_ids:
                raise ValueError('Duplicate or foreign reviewed person: ' + ident)
            if set(person['read_fields']) != set(FIELDS) or len(person['read_fields']) != 11:
                raise ValueError('Incomplete field reading: ' + ident)
            if set(person['read_lists']) != set(LISTS) or len(person['read_lists']) != 2:
                raise ValueError('Incomplete list reading: ' + ident)
            profile_relative = str((run / 'profiles' / (ident + '.json')).relative_to(ROOT))
            if profile_relative not in bindings:
                raise ValueError('Unbound reviewed profile: ' + ident)
            if not person.get('whole_portrait_judgment'):
                raise ValueError('Missing whole portrait reading: ' + ident)
            for finding in person['findings']:
                if finding['kind'] not in KINDS or not finding.get('claim') or not finding.get('evidence'):
                    raise ValueError('Malformed finding: ' + ident)
                findings[finding['kind']] += 1
                for ref in finding['evidence']:
                    if ref['path'] not in bindings:
                        raise ValueError('Unbound reference: ' + ref['path'])
                    value = pointer(documents[ref['path']], ref['pointer'])
                    references['references'] += 1
                    if 'quote' in ref:
                        if not isinstance(value, str) or not ref['quote'] or ref['quote'] not in value:
                            raise ValueError('Quote mismatch: ' + str(ref))
                        references['quotes'] += 1
                    if 'value' in ref:
                        if value != ref['value'] or type(value) != type(ref['value']):
                            raise ValueError('Value mismatch: ' + str(ref))
                        references['values'] += 1
                    if 'quote' not in ref and 'value' not in ref:
                        raise ValueError('Reference contains no checked quote/value')
            reviews[ident] = relative
            summaries.append({'id': ident, 'name': person['name'], 'review_file': relative,
                              'whole_portrait_judgment': person['whole_portrait_judgment']})
    missing = sorted(expected_ids - set(reviews))
    return {'passed': not missing, 'scope': 'Exact evidence and declared complete reading coverage; not independent literary, semantic or population validation.',
            'completed_profiles': len(profiles), 'whole_portraits_reviewed': len(reviews),
            'fields_declared_read': len(reviews) * 11, 'lists_declared_read': len(reviews) * 2,
            'unreviewed_ids': missing, 'findings_by_kind': dict(findings), **references,
            'source_sha256': files, 'per_person_readings': summaries,
            'profiles_jsonl_sha256': hashlib.sha256((run / 'profiles.jsonl').read_bytes()).hexdigest()}


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', type=Path, required=True)
    args = ap.parse_args()
    result = verify(args.run)
    (args.run / 'editorial_review_audit.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k not in {'source_sha256', 'per_person_readings'}}))
    raise SystemExit(0 if result['passed'] else 1)
