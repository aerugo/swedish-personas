"""Offline reconstruction, source-scope evidence and output checks for the pilot."""
import hashlib
import json
from material_enrichment_run import ROOT, ARMS, verify, read
from rich_pipeline import parse_json
from rich_writer_interface import normalize_prose

RUN = ROOT / 'artifacts/rich/gemma_enriched_material_pair3'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def diff(a, b, path=''):
    if type(a) is not type(b):
        return [path]
    if isinstance(a, dict):
        assert set(a) == set(b)
        return [p for k in a for p in diff(a[k], b[k], path + '/' + k)]
    if isinstance(a, list):
        assert len(a) == len(b)
        return [p for i, (x, y) in enumerate(zip(a, b)) for p in diff(x, y, path + '/' + str(i))]
    return [] if a == b else [path]


def main():
    manifest, cases = verify(RUN)
    initial = read(RUN / 'initial_reading.json')
    key = read(RUN / 'mask_key.json')
    rows = []; evidence = []; usage = dict(responses=0, prompt_tokens=0, completion_tokens=0, total_tokens=0)
    for i, case in enumerate(cases):
        original, changed = case['profiles']['control'], case['profiles']['enriched']
        paths = diff(case['payloads']['control'], case['payloads']['enriched'])
        assert len(paths) == 5 and all(p.startswith('/berattelsematerial/') and p.endswith('/text') for p in paths)
        for field in ('base', 'initial_components', 'selected_components', 'work_record', 'established_work'):
            assert original[field] == changed[field]
        assert {k:v for k,v in original['life_record'].items() if k != 'details'} == {
            k:v for k,v in changed['life_record'].items() if k != 'details'}
        assert case['payloads']['control']['redaktionell_ingang'] == case['payloads']['enriched']['redaktionell_ingang']
        fields = []
        for arm in ARMS:
            folder = RUN / 'arms' / arm / 'stages' / case['id']
            attempts = list(folder.glob('prose.attempt*.json'))
            assert len(attempts) == 1 and attempts[0].name == 'prose.attempt1.json'
            receipt = read(attempts[0])['receipt']
            request = receipt['request']
            assert request['model'] == manifest['model'] and request['temperature'] == .7 and request['max_tokens'] == 8192
            normalized = normalize_prose(parse_json(receipt['text']))
            profile = read(RUN / 'arms' / arm / 'profiles' / (case['id'] + '.json'))
            for field, value in normalized.items():
                assert profile[field] == value
            assert len(profile['texts']) == 11 and all(profile['texts'].values())
            assert profile['skills_and_expertise_list'] and profile['hobbies_and_interests_list']
            fields.append({'arm': arm, 'fields': 11, 'lists': 2, 'attempt_sha256': sha(attempts[0])})
            usage['responses'] += 1
            for k in ('prompt_tokens', 'completion_tokens', 'total_tokens'):
                usage[k] += receipt['usage'][k]
        reading = initial['people'][i]
        assert reading['id'] == case['id']
        rows.append({'id': case['id'], 'payload_changed_paths': paths, 'fields': fields,
                     'preferred_arm': key['mapping'][case['id']][reading['preferred_label']],
                     'editorial_strength': reading['strength']})
        # Save exact paths and values rather than relying on names in commentary.
        for j, component in enumerate(original['selected_components']):
            if component['id'] in ('parental_education_background', 'health_good_general_health', 'health_good_mental_wellbeing'):
                evidence.append({'id': case['id'], 'path': '/source_profile/selected_components/' + str(j),
                                 'component_id': component['id'], 'value': component['value'],
                                 'origin': component['origin'], 'source_ids': component['source_ids']})
        if case['id'] == '6def08c10a9353711fd04ba74a761e5e':
            health = [c['id'] for c in original['selected_components'] if c['id'].startswith('health_')]
            evidence.append({'id': case['id'], 'health_component_ids': health,
                             'scope': 'No assigned healthy-child observation; both writers add frisk.'})
    assert usage == read(RUN / 'summary.json')['usage']
    assert key['profile_hashes'] == {a:sha(RUN / 'arms' / a / 'profiles.jsonl') for a in ARMS}
    result = {'cases': rows, 'usage': usage, 'source_scope_evidence': evidence,
              'scope_correction': 'Olof has assigned good general health and wellbeing. The frozen plan grouped his reassurance too broadly among draft defects; it is not an unsupported health assignment.',
              'decision': 'Advance only to an automatic-material development test: two clear relative gains including Elias, and a modest gain without material whole-portrait regression for Olof. No production acceptance.',
              'cases_sha256': sha(RUN / 'cases.json'), 'initial_reading_sha256': sha(RUN / 'initial_reading.json')}
    (RUN / 'execution_verification.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'people':len(rows), 'fields':66, 'lists':12, 'responses':usage['responses'], 'source_evidence_entries':len(evidence)}))


if __name__ == '__main__':
    main()
