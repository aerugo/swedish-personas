"""Read actual 0.29/0.30 classifier receipts, counting replayed calls once."""
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'artifacts/rich/saved_edit_policy_v1'
OUT.mkdir(exist_ok=True)
calls, runs = {}, []
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
for path in sorted((ROOT / 'artifacts/rich').glob('*/manifest.json')):
    m = json.loads(path.read_text())
    if m.get('recipe') not in ('rich-swedish-development-0.29', 'rich-swedish-development-0.30'):
        continue
    attempts = sorted((path.parent / 'stages').glob('*/believability.attempt*.json'))
    if not attempts:
        continue
    editor = list((path.parent / 'stages').glob('*/editor.attempt*.json'))
    runs.append({'run': str(path.parent.relative_to(ROOT)), 'manifest_sha256': sha(path),
                 'recipe': m['recipe'], 'cohort_role': m.get('cohort_role'),
                 'classifier_copies': len(attempts), 'editor_receipts': len(editor)})
    for attempt in attempts:
        a = json.loads(attempt.read_text()); rc = a['receipt']; response = rc['response']
        assert json.loads(rc['raw_response']) == response
        assert response['choices'][0]['message']['content'] == rc['text']
        assert rc['model'] == rc['request']['model'] == response['model']
        assert rc['endpoint'] == 'https://inference-api.nvidia.com/v1'
        assert hashlib.sha256(json.dumps(rc['request'], ensure_ascii=False).encode()).hexdigest() == rc['request_sha256']
        assert response['choices'][0]['finish_reason'] == 'stop'
        content = rc['text'].strip()
        content = re.sub(r'^```(?:json)?\s*|\s*```$', '', content)
        result = json.loads(content)
        assert set(result) == {'score'} and type(result['score']) is int and 1 <= result['score'] <= 5
        cache_path = attempt.with_name('believability.json')
        if cache_path.exists():
            cached = json.loads(cache_path.read_text())
            assert cached['result'] == result and cached['input_sha256'] == a['input_sha256']
        identity = (rc['endpoint'], response['id'], rc['request_sha256'])
        call = {'response_id': response['id'], 'request_sha256': rc['request_sha256'],
                'model': rc['model'], 'score': result['score'], 'person_id': attempt.parent.name,
                'started_utc': rc['started_utc'], 'usage': rc['usage'], 'copies': []}
        if identity not in calls:
            calls[identity] = call
        else:
            assert {k:v for k,v in calls[identity].items() if k != 'copies'} == {k:v for k,v in call.items() if k != 'copies'}
        calls[identity]['copies'].append({'path': str(attempt.relative_to(ROOT)), 'sha256': sha(attempt),
                                         'matching_parsed_cache_present': cache_path.exists()})

values = list(calls.values())
result = {'version': 'saved-edit-policy-audit-0.1', 'scope': 'Top-level stored 0.29/0.30 runs only; includes archived exports/replays, deduplicated by provider response identity and request.',
          'runs': runs, 'calls': values, 'unique_calls': len(values),
          'stored_copies': sum(r['classifier_copies'] for r in runs),
          'unique_person_ids': len({c['person_id'] for c in values}),
          'scores': dict(Counter(c['score'] for c in values)),
          'editor_receipt_copies': sum(r['editor_receipts'] for r in runs),
          'new_inference_calls': 0, 'production_acceptance': False,
          'limits': ['Development and targeted cases; not a probability sample for an edit-rate estimate.',
                     'No edits provide keep-path coverage only; they cannot validate edit behavior or prove population calibration.',
                     'Classifier input precedes life/prose: later invented history or lost family detail is outside its scope.'],
          'script_sha256': sha(Path(__file__))}
(OUT / 'audit.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({k:result[k] for k in ['unique_calls','stored_copies','unique_person_ids','scores','editor_receipt_copies','new_inference_calls']}))
