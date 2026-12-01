"""Verify and normalize the three saved Codex editorial-reading schemas.

Checks evidence identity, pointers, quotes/values and declared reading coverage.
It does not independently establish that a reviewer read a text, validate their
interpretation, or turn their judgments into human review/cohort acceptance.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
from rich_writer_interface import FIELD_MAP, LIST_MAP

VERSION = 'broad-editorial-evidence-verification-0.1'
DECODE = 'JSON.parse(receipt.request.messages[1].content)'


def typed_equal(left, right):
    return json.dumps(left, sort_keys=True, ensure_ascii=False) == json.dumps(right, sort_keys=True, ensure_ascii=False)


def pointer(document, path):
    if path == '':
        return document
    if not isinstance(path, str) or not path.startswith('/'):
        raise ValueError('Invalid JSON pointer: ' + str(path))
    value = document
    for token in path[1:].split('/'):
        if re.search(r'~(?![01])', token):
            raise ValueError('Invalid JSON pointer escaping')
        token = token.replace('~1', '/').replace('~0', '~')
        if isinstance(value, list):
            if not re.fullmatch(r'0|[1-9][0-9]*', token):
                raise ValueError('Invalid JSON array index')
            value = value[int(token)]
        else:
            value = value[token]
    return value


def verify_readings(run):
    run = Path(run).resolve()
    hashes, documents = {}, {}

    def source(relative, expected=None):
        path = Path(relative)
        path = path.resolve() if path.is_absolute() else (run / path).resolve()
        # Reviewed sources may be sibling reference runs, but never arbitrary external files.
        if not path.is_relative_to(ROOT):
            raise ValueError('Editorial source outside repository: ' + str(path))
        data = path.read_bytes()
        actual = hashlib.sha256(data).hexdigest()
        if expected is not None and actual != expected:
            raise ValueError('Editorial source hash mismatch: ' + str(relative))
        key = str(path.relative_to(ROOT))
        if key in hashes and hashes[key] != actual:
            raise ValueError('Source changed during editorial verification')
        hashes[key] = actual
        if path not in documents:
            documents[path] = data
        return path

    def document(path):
        raw = documents[path].decode()
        return [json.loads(line) for line in raw.splitlines() if line.strip()] if path.suffix == '.jsonl' else json.loads(raw)

    sampled = document(source('sampled.json'))
    sample_ids = [row['id'] for row in sampled]
    if len(set(sample_ids)) != len(sample_ids):
        raise ValueError('Duplicate sampled ID')
    manifest = document(source('manifest.json'))
    if len(sample_ids) != manifest['n']:
        raise ValueError('Sample/manifest count differs')
    cases, seen, counts = [], set(), Counter()
    for review_path in sorted((run / 'editorial_reviews').glob('slice*/*.json')):
        review_source = source(review_path)
        review = document(review_source)
        ident = review['id']
        if ident in seen or ident not in sample_ids or review_path.stem != ident:
            raise ValueError('Foreign, duplicate or misnamed editorial ID: ' + ident)
        seen.add(ident)
        ordinal = sample_ids.index(ident) + 1
        slice_number = (ordinal - 1) % 3 + 1
        if review_path.parent.name != 'slice' + str(slice_number) or review.get('reviewer_slice') != slice_number:
            raise ValueError('Review slice differs from sampled order: ' + ident)
        for key, wanted in (('ordinal', ordinal), ('sample_ordinal', ordinal), ('sample_index', ordinal - 1)):
            if key in review and review[key] != wanted:
                raise ValueError('Review ordinal mismatch: ' + ident)
        profile_relative = f'profiles/{ident}.json'
        profile_path = source(profile_relative, review['profile_sha256'])
        profile = document(profile_path)
        if profile.get('id') != ident:
            raise ValueError('Profile/review ID mismatch')
        bindings = {'profile': (profile_path, None)}
        for relative, expected in review.get('source_sha256', {}).items():
            bindings[relative] = (source(relative, expected), None)
        for alias, binding in review.get('source_bindings', {}).items():
            decode = binding.get('decode')
            if decode not in (None, DECODE):
                raise ValueError('Unsupported editorial source decode: ' + str(decode))
            entry = (source(binding['path'], binding['sha256']), decode)
            if alias in bindings and bindings[alias] != entry:
                raise ValueError('Conflicting editorial alias: ' + alias)
            bindings[alias] = entry
        for relative, expected in review.get('external_source_bindings', {}).items():
            entry = (source(ROOT / relative, expected), None)
            if relative in bindings and bindings[relative] != entry:
                raise ValueError('Conflicting external editorial alias: ' + relative)
            bindings[relative] = entry
        if 'reference' in review:
            source(review['reference']['path'], review['reference']['sha256'])
        coverage = review.get('coverage', {})
        fields = coverage.get('fields_read', review.get('fields_read', []))
        lists = coverage.get('lists_read', review.get('lists_read', []))
        if (len(fields) != 11 or set(fields) != set(FIELD_MAP.values()) or
                len(lists) != 2 or set(lists) != set(LIST_MAP.values())):
            raise ValueError('Whole-portrait coverage declaration incomplete: ' + ident)
        if review.get('status') not in ('complete', 'complete_whole_person_reading'):
            raise ValueError('Unsupported completed-reading status: ' + ident)
        if any(not isinstance(profile.get('texts', {}).get(f), str) for f in fields) or any(not isinstance(profile.get(k), list) for k in lists):
            raise ValueError('Claimed read fields absent in profile: ' + ident)

        def reference(ref):
            if 'binding' in ref and 'path' in ref and ref['binding'] != ref['path']:
                raise ValueError('Conflicting editorial evidence binding/path')
            alias = ref.get('binding', ref.get('path', 'profile'))
            if alias not in bindings:
                raise ValueError('Unbound editorial evidence alias: ' + alias)
            path, decode = bindings[alias]
            doc = document(path)
            if decode:
                doc = json.loads(doc['receipt']['request']['messages'][1]['content'])
            try:
                value = pointer(doc, ref['json_pointer'])
            except (KeyError, IndexError, TypeError, ValueError) as error:
                raise ValueError(f'{ident}: unresolved evidence pointer {alias}{ref["json_pointer"]}') from error
            if ('quote' in ref) == ('value' in ref):
                raise ValueError('Evidence needs exactly quote or value')
            if 'quote' in ref:
                if not isinstance(value, str) or not isinstance(ref['quote'], str) or not ref['quote'] or ref['quote'] not in value:
                    raise ValueError(f'{ident}: exact quote mismatch at {alias}{ref["json_pointer"]}')
                counts['quotes'] += 1
            else:
                if not typed_equal(value, ref['value']):
                    raise ValueError(f'{ident}: typed value mismatch at {alias}{ref["json_pointer"]}')
                counts['values'] += 1
            counts['references'] += 1
            return {**ref, 'binding': str(path.relative_to(ROOT)), **({'decode': decode} if decode else {})}

        # Validate every nested reference, including trait traces, not just findings.
        def normalized(value):
            if isinstance(value, dict):
                if 'json_pointer' in value:
                    return reference(value)
                return {k: normalized(v) for k, v in value.items()}
            if isinstance(value, list):
                return [normalized(item) for item in value]
            return value

        checked = normalized(review)
        findings = []
        for i, finding in enumerate(checked.get('findings', [])):
            if 'references' in finding and 'evidence' in finding:
                raise ValueError('Ambiguous finding evidence list')
            refs = finding.get('references', finding.get('evidence', []))
            if not refs:
                raise ValueError('Finding has no bound evidence: ' + ident)
            findings.append({'id': f'{ident}:{i+1}', 'kind': finding.get('kind', finding.get('classification')),
                'field': finding.get('field'), 'comment': finding.get('comment'),
                'severity': finding.get('severity'), 'references': refs})
        trace_key = next((key for key in ('selected_trait_trace', 'selected_uncommon_trait_trace') if key in checked), None)
        traces = []
        for trace in checked.get(trace_key, []) if trace_key else []:
            refs = trace.get('references', trace.get('evidence', []))
            traces.append({k: v for k, v in trace.items() if k not in ('references', 'evidence')} | {'references': refs})
        judgment = checked.get('whole_portrait_judgment', checked.get('whole_person_judgment', checked.get('summary')))
        cases.append({'id': ident, 'name': review.get('name'), 'ordinal': ordinal, 'reviewer_slice': slice_number,
            'review_file': str(review_path.relative_to(run)), 'review_sha256': hashlib.sha256(documents[review_source]).hexdigest(),
            'profile_sha256': review['profile_sha256'], 'reviewer': review.get('reviewer'),
            'coverage': {'fields_read': fields, 'lists_read': lists, 'declaration_verified_against_available_fields': True},
            'whole_portrait_judgment': judgment, 'quality_label_as_recorded': checked.get('whole_portrait_quality'),
            'strengths': checked.get('strengths', []), 'dimension_notes': checked.get('dimension_notes', {}),
            'findings': findings, 'selected_trait_traces': traces, 'limits': checked.get('limits')})
    cases.sort(key=lambda c: c['ordinal'])
    for relative, expected in hashes.items():
        if hashlib.sha256((ROOT / relative).read_bytes()).hexdigest() != expected:
            raise ValueError('Editorial source changed during final verification: ' + relative)
    return {'version': VERSION, 'evidence_integrity_passed': True,
            'cohort_accepted': False, 'review_kind': 'Codex editorial judgments; not independent human validation or an API judge',
            'coverage': {'sampled_people': len(sampled), 'whole_portraits_reviewed': len(cases),
                'text_fields_declared_read': len(cases)*11, 'lists_declared_read': len(cases)*2,
                'unreviewed_ids': [ident for ident in sample_ids if ident not in seen],
                'all_sampled_people_reviewed': len(cases) == len(sampled)},
            'verification_counts': {**dict(counts), 'source_files': len(hashes),
                'review_files': len(cases), 'findings': sum(len(c['findings']) for c in cases),
                'trait_traces': sum(len(c['selected_trait_traces']) for c in cases)},
            'cases': cases, 'source_sha256_repository_relative': hashes,
            'verifier_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'limits': ['Exact evidence verification does not validate the editorial interpretation or independently observe the act of reading.',
                       'Different reviewers use different finding categories; do not turn category totals into a quality score.',
                       'Unreviewed IDs include pending or failed biographies. This artifact neither drops them nor claims a cohort pass.']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = verify_readings(args.run)
    output = args.output or args.run / 'editorial_review_audit.json'
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'evidence_integrity_passed': True, 'coverage': result['coverage'], 'counts': result['verification_counts']}))


if __name__ == '__main__':
    main()
