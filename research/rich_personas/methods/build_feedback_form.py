"""Build an offline feedback form without modifying the source biographies."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
from rich_report import LABELS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    args = parser.parse_args()
    run = args.run.resolve()
    source = run / 'profiles.jsonl'
    raw = source.read_bytes()
    rows = [json.loads(line) for line in raw.decode('utf-8').splitlines() if line.strip()]
    assert len({row['id'] for row in rows}) == len(rows)
    sampled_raw = (run / 'sampled.json').read_bytes()
    sampled = json.loads(sampled_raw)
    sampled_by_id = {row['id']: row for row in sampled}
    assert len(sampled_by_id) == len(sampled)
    assert set(sampled_by_id) == {row['id'] for row in rows}
    registry_raw = (run / 'registry.json').read_bytes()
    registry = json.loads(registry_raw)
    people = []
    for i, row in enumerate(rows):
        assert set(row['texts']) == set(LABELS)
        assert all(isinstance(row['texts'][key], str) for key in LABELS)
        people.append({
            'index': i, 'id': row['id'], 'name': row['base']['name'],
            'age': row['base']['age'], 'place': row['base']['kommun'],
            'texts': row['texts'],
            'skills_and_expertise_list': row.get('skills_and_expertise_list', []),
            'hobbies_and_interests_list': row.get('hobbies_and_interests_list', []),
            # Keep exact saved records, including negative, unknown and unused
            # assignments. Display selection must never become data selection.
            'record': row,
            'sampled': sampled_by_id[row['id']],
        })
    payload = {
        'dataset': {'id': run.name, 'profiles_sha256': hashlib.sha256(raw).hexdigest()},
        'labels': LABELS, 'people': people,
        'sources': registry['sources'],
        'record_files': {
            'sampled_sha256': hashlib.sha256(sampled_raw).hexdigest(),
            'registry_sha256': hashlib.sha256(registry_raw).hexdigest(),
        },
    }
    data = json.dumps(payload, ensure_ascii=False).replace('&', '\\u0026').replace('<', '\\u003c').replace('>', '\\u003e')
    template = Path(__file__).with_name('feedback_form.template.html').read_text()
    assert template.count('__PERSONAS_DATA__') == 1
    output = run / 'feedback.html'
    output.write_text(template.replace('__PERSONAS_DATA__', data), encoding='utf-8')
    print(json.dumps({'output': str(output), 'people': len(people), 'text_fields': len(people) * len(LABELS), 'bytes': output.stat().st_size}, ensure_ascii=False))


if __name__ == '__main__':
    main()
