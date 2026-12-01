"""Audit the declared twelve-person recovery and its actual complete export."""
import hashlib
import json
from collections import Counter
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
import rich_export as ex
from rich_pipeline import parse_json
import pyarrow.parquet as pq

RUN = ROOT / 'artifacts/rich/gemma_integrated30_fresh12_budget_recovered'
ORIGINAL = ROOT / 'artifacts/rich/gemma_integrated30_fresh12_scope2'
RECOVERY = ROOT / 'artifacts/rich/gemma_integrated30_fresh12_recovered'
MARIA = 'ed04dc692607e86d6b5009a1b7763ef6'


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    bundle = ex.load_run(RUN)
    profiles = bundle['profiles']
    by_id = {p['id']: p for p in profiles}
    old = [json.loads(s) for s in (ORIGINAL / 'profiles.jsonl').read_text().splitlines()]
    sample = read(RUN / 'sampled.json')
    assert len(profiles) == len(sample) == 12
    assert read(RUN / 'failures.json') == []
    assert (RUN / 'sampled.json').read_bytes() == (ORIGINAL / 'sampled.json').read_bytes()
    for p in old:
        current = by_id[p['id']]
        for key in ('base', 'selected_components', 'life_record', 'texts',
                    'skills_and_expertise_list', 'hobbies_and_interests_list',
                    'narrative_selection', 'established_work'):
            assert current.get(key) == p.get(key), (p['id'], key)
    for row in sample:
        p = by_id[row['id']]
        assert p['base'] == row['base']
        assert p['selected_components'] == row['components']['assignments']
    original_life = parse_json(read(ORIGINAL / 'stages' / MARIA / 'life.attempt1.json')['receipt']['text'])
    repaired = json.loads(json.dumps(by_id[MARIA]['life_record']))
    changes = []
    for n in (0, 1):
        before = original_life['major_attributes'][n]
        after = repaired['major_attributes'][n]
        assert before['component_ids'] == [] and after['component_ids'] == [before['reason']]
        changes.append({'path': f'major_attributes[{n}].component_ids', 'before': [], 'after': after['component_ids']})
        after['component_ids'] = []
    assert repaired == original_life
    attempts, reused, fresh = [], [], []
    for path in sorted((RUN / 'stages').glob('*/*.attempt*.json')):
        envelope = read(path)
        receipt = envelope['receipt']
        item = {'path': str(path.relative_to(RUN)), 'sha256': sha(path),
                'stage': path.name.split('.')[0], 'request_sha256': receipt['request_sha256'],
                'usage': receipt.get('usage'), 'elapsed_seconds': receipt.get('elapsed_seconds'),
                'finish_reason': receipt['response']['choices'][0]['finish_reason']}
        if 'reused_from' in envelope:
            source = Path(envelope['reused_from']['path'])
            assert sha(source) == envelope['reused_from']['sha256']
            assert read(source)['receipt'] == receipt
            item['reused_from'] = envelope['reused_from']
            reused.append(item)
        else:
            fresh.append(item)
        attempts.append(item)
    dispatches = list((RUN / 'stages').glob('*/*.dispatch*.json'))
    assert len(reused) == 55 and len(fresh) == len(dispatches) == 1
    assert fresh[0]['stage'] == 'prose' and MARIA in fresh[0]['path']
    assert all(x['finish_reason'] == 'stop' for x in attempts)
    for path in dispatches:
        assert path.with_name(path.name.replace('.dispatch', '.attempt')).exists()
    choices = {p.parent.name: read(p) for p in (RUN / 'stages').glob('*/writer_budget_selection.json')}
    assert len(choices) == 12
    assert choices[MARIA]['selected'] == 'canonical'
    assert all(c['selected'] == 'full' for ident, c in choices.items() if ident != MARIA)
    assert choices[MARIA]['canonical_budget']['estimated_prompt_tokens'] == fresh[0]['usage']['prompt_tokens']
    export_path = RUN / 'development_export/personas.parquet'
    result = ex.export_run(RUN, export_path, allow_development=True)
    hub = pq.read_table(export_path.with_name('personas_hub.parquet')).to_pylist()
    assert len(hub) == 12
    for row in hub:
        profile = by_id[row['uuid']]
        assert {key: row[key] for key in ex.FIELDS} == profile['texts']
        for key in ex.LISTS:
            assert row[key] == profile[key]
    words = [len(' '.join(p['texts'].values()).split()) for p in profiles]
    audit = {
        'scope': 'Recovery of the same twelve-person development cohort; eleven portraits replayed unchanged, one new writer response. Not independent literary or population acceptance.',
        'expected_n': 12, 'completed_n': len(profiles), 'failed_n': 0,
        'completed_fields': sum(len(p['texts']) for p in profiles), 'lists': len(profiles) * 2,
        'original_eleven_texts_lists_life_work_and_facts_exact': True,
        'all_sampled_facts_domains_and_aspects_unchanged': True,
        'maria_only_life_changes': changes, 'writer_choices': dict(Counter(c['selected'] for c in choices.values())),
        'words': {'minimum': min(words), 'median': statistics.median(words), 'maximum': max(words)},
        'dispatches': len(dispatches), 'new_receipts': len(fresh), 'reused_receipts': len(reused),
        'receipts_total': len(attempts), 'pending_dispatches': [],
        'new_usage': fresh[0]['usage'], 'reused_usage_not_new_billing': {
            k: sum(x['usage'].get(k, 0) for x in reused) for k in ('prompt_tokens', 'completion_tokens', 'total_tokens')},
        'new_response_elapsed_seconds': fresh[0]['elapsed_seconds'],
        'new_input_token_estimate_matches_provider': True,
        'export': {key: result[key] for key in ('rows', 'work_profile_count', 'export_status', 'dropped_records')},
        'exported_fields_and_lists_exact': True,
        'profiles_jsonl_sha256': sha(RUN / 'profiles.jsonl'),
        'original_profiles_sha256': sha(ORIGINAL / 'profiles.jsonl'),
        'original_report_sha256': sha(ORIGINAL / 'report.html'),
        'attempts': attempts, 'goal_complete': False, 'production_active': False,
    }
    assert audit['original_profiles_sha256'] == '5ceaf4b7af130d1aba7dc303446656d193e1d632c681cfefc269f0b012ad4a3b'
    assert audit['original_report_sha256'] == 'f6d174861c69af4bbe92e524e9f80859fbd4f5306c9a5e957a31e638ad519c8c'
    (RUN / 'execution_audit.json').write_text(json.dumps(audit, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k:v for k,v in audit.items() if k != 'attempts'}, ensure_ascii=False))


if __name__ == '__main__':
    main()
