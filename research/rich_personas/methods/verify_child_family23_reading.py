"""Check exact editorial evidence; this does not assign literary scores."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / 'artifacts/rich/gemma_family23_check'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pointer(data, path):
    if not path:
        return data
    assert path.startswith('/'), path
    for token in path[1:].split('/'):
        token = token.replace('~1', '/').replace('~0', '~')
        data = data[int(token)] if isinstance(data, list) else data[token]
    return data


def verify():
    documents = sorted((RUN / 'editorial_reviews').glob('*.json')) + [RUN / 'cross_portrait_reading.json']
    checks, refs, findings, hashes = [], [], 0, {}
    profiles = [json.loads(line) for line in (RUN / 'profiles.jsonl').read_text().splitlines()]
    expected = {p['id'] for p in profiles}
    ids, failed_ids = set(), set()
    failures = {p['id'] for p in json.loads((RUN / 'failures.json').read_text())}
    for file in documents:
        d = json.loads(file.read_text())
        hashes[str(file.relative_to(RUN))] = sha(file)
        for path, digest in d.get('source_sha256', {}).items():
            assert sha(RUN / path) == digest, path
            checks.append('source hash:' + path)
        if file.parent.name == 'editorial_reviews':
            if d['id'] in expected:
                assert d['id'] not in ids
                ids.add(d['id'])
                assert d['complete_fields_read'] == 11 and d['lists_read'] == 2
                checks.append('wholeportrait reading declared:' + d['id'])
            else:
                assert d['id'] in failures and d['id'] not in failed_ids
                assert d['complete_fields_read'] == 0 and d['lists_read'] == 0
                failed_ids.add(d['id'])
                checks.append('failed input reviewed, no prose reading claimed:' + d['id'])
        def walk(node):
            nonlocal findings
            if isinstance(node, dict):
                if isinstance(node.get('evidence'), list):
                    findings += 1
                    for ref in node['evidence']:
                        path = Path(ref['file'])
                        assert not path.is_absolute() and '..' not in path.parts
                        actual = pointer(json.loads((RUN / path).read_text()), ref['path'])
                        if 'quote' in ref:
                            assert isinstance(actual, str) and ref['quote'] in actual, ref
                        elif 'value' in ref:
                            assert json.dumps(actual, sort_keys=True, ensure_ascii=False) == json.dumps(ref['value'], sort_keys=True, ensure_ascii=False), ref
                        else:
                            raise AssertionError(ref)
                        refs.append({'review': str(file.relative_to(RUN)), **ref})
                for k, v in node.items():
                    if k != 'evidence': walk(v)
            elif isinstance(node, list):
                for v in node: walk(v)
        walk(d)
    assert ids == expected
    assert failed_ids == failures
    hashes['profiles.jsonl'] = sha(RUN / 'profiles.jsonl')
    result = {'passed': True, 'people_read': len(ids), 'fields_read': len(ids)*11, 'lists_read': len(ids)*2,
              'failed_cases_reviewed': len(failed_ids), 'findings': findings, 'exact_references': len(refs), 'checks': checks, 'references': refs,
              'source_sha256': hashes, 'script_sha256': sha(Path(__file__)),
              'scope': 'Exact source-reference and declared reading coverage verification; the editorial judgments are Codex readings, not independent human scores.'}
    (RUN / 'editorial_review_audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:result[k] for k in ('passed','people_read','fields_read','lists_read','findings','exact_references')}))


if __name__ == '__main__':
    verify()
