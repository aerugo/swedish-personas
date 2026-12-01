"""Offline input inventory; lexical and token diagnostics do not establish causes."""
import hashlib
import json
import re
from pathlib import Path

from staged_final_writer_run import ROOT, frozen, sha
from rich_request_budget import _assets
from rich_request_representation import payload_text

RUN = ROOT / 'artifacts/rich/gemma_staged_final_pair3'
PATTERN = r'trygg|lugn|ordning|precision|stabili|balans|återhämt|koppla av'


def strings(value, path='$'):
    if isinstance(value, dict):
        for key, child in value.items():
            yield from strings(child, path + '.' + key)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from strings(child, path + '[%d]' % index)
    elif isinstance(value, str):
        yield path, value


def objects(value, path='$'):
    if isinstance(value, dict):
        yield path, value
        for key, child in value.items():
            yield from objects(child, path + '.' + key)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from objects(child, path + '[%d]' % index)


def main():
    _, cases = frozen(RUN)
    tokenizer, _, _, assets, runtime = _assets()
    def tokens(value):
        return len(tokenizer.encode(payload_text(value)).ids)
    result = {'scope': 'Exact frozen writer inputs. No inference, mutation or causal inference.',
        'cases_sha256': sha(RUN / 'cases.json'), 'tokenizer_assets': assets,
        'runtime': runtime, 'regex': PATTERN,
        'counting': 'Independent compact-JSON subtree tokenizations, without chat template; not additive shares or provider request counts.',
        'limitations': [
            'Lexical matches are not a semantic or prevalence measure and miss paraphrases.',
            'Ordningsbot is a false positive for order; emotional stability is measurement terminology.',
            'Personality is deliberately a silent constraint, not a narrative checklist. Its placement is not an established defect.',
            'Input size and prose quality association here does not establish that context size caused the writing failures.'
        ], 'cases': []}
    for case in cases:
        payload = case['payload']
        matches = [{'path': path, 'text': text} for path, text in strings(payload)
                   if re.search(PATTERN, text, re.I)]
        personality = [{'path': path, 'id': obj['id'], 'tokens': tokens(obj),
                        'projection': obj.get('projection'), 'keys': list(obj)}
                       for path, obj in objects(payload)
                       if obj.get('id') in ('personality_big_five', 'personality_bfas_aspects')]
        result['cases'].append({'id': case['id'], 'name': case['source_profile']['base']['name'],
            'payload_tokens': tokens(payload),
            'subtree_tokens': {key: tokens(value) for key, value in payload.items()},
            'lexical_matches': matches, 'personality_rows': personality})
    result['script_sha256'] = sha(Path(__file__))
    path = RUN / 'input_audit.json'
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'cases': len(cases), 'audit_sha256': sha(path),
        'payload_tokens': [c['payload_tokens'] for c in result['cases']]}))


if __name__ == '__main__':
    main()
