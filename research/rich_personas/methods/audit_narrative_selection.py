"""Offline editorial selection replay, never a population calibration or prose score."""
import argparse
import collections
import hashlib
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
from rich_salience import VERSION, POLICY, ABSENCE_STATES, MISSING_STATES, anchor_selection, passage_selection


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def distribution(values):
    values = sorted(values)
    return {'n': len(values), 'min': min(values), 'median': statistics.median(values),
            'mean': statistics.mean(values), 'p95': values[int((len(values)-1)*.95)], 'max': max(values)}


def group(candidate):
    value = candidate.get('value')
    if value is None or isinstance(value, str) and value in MISSING_STATES:
        return 'missing'
    if isinstance(value, str) and value in ABSENCE_STATES:
        return 'absence_or_negative'
    prevalence = candidate['prevalence']
    p = prevalence.get('probability')
    if p is None:
        return 'unknown_prevalence_positive_or_context'
    source = 'model' if prevalence['basis'].startswith('model_') else 'source'
    return source + ('_p_le_0.10' if p <= .10 else '_p_0.10_to_0.20' if p < .20 else '_p_ge_0.20')


def audit(source, seeds):
    rows = json.loads((source / 'sampled.json').read_text())
    prior = {p['id']: p for p in (json.loads(line) for line in (source / 'profiles.jsonl').read_text().splitlines() if line)}
    before = digest(rows)
    totals = collections.defaultdict(lambda: {'candidates': 0, 'selected': 0, 'sum_expected': 0.0})
    per_person, counts, passage_counts, source_bases = [], [], [], collections.Counter()
    replay_warnings = []
    for row in rows:
        assignments = row['components']['assignments']
        first = anchor_selection(row, assignments, variant_seed=0)
        assert first == anchor_selection(row, list(reversed(assignments)), variant_seed=0)
        variants, person_counts = set(), []
        for seed in range(seeds):
            plan = first if seed == 0 else anchor_selection(row, assignments, variant_seed=seed)
            selected = tuple(c['id'] for c in plan['selected'])
            variants.add(selected)
            counts.append(len(selected)); person_counts.append(len(selected))
            for c in plan['candidates']:
                bucket = totals[group(c)]
                bucket['candidates'] += 1
                bucket['selected'] += c['selected']
                bucket['sum_expected'] += c['inclusion_probability']
        source_bases.update(c['prevalence']['basis'] for c in first['candidates'])
        item = {'id': row['id'], 'name': row['base']['name'], 'age': row['base']['age'],
                'candidate_count': len(first['candidates']), 'selected_counts': distribution(person_counts),
                'different_selections': len(variants),
                'seed_zero': [{k: c.get(k) for k in ('id', 'value', 'content', 'prevalence', 'inclusion_probability')}
                              for c in first['selected']]}
        if row['id'] in prior:
            # This is a fixed old life record, not regenerated material conditioned on this selection.
            try:
                life = prior[row['id']]['life_record']
                passage = passage_selection(row['id'], life, first)
                passage_counts.append(sum(c['id'].startswith('detail:') for c in passage['selected']))
                item['old_life_replay'] = {'selected_whole_details': passage_counts[-1],
                    'detail_count': len(life.get('details', [])),
                    'unbridged_selected_anchor_ids': passage['unbridged_selected_anchor_ids'],
                    'unresolved_anchor_ids': passage['unresolved_anchor_ids']}
            except ValueError as error:
                replay_warnings.append({'id': row['id'], 'error': str(error)})
        per_person.append(item)
    assert before == digest(rows), 'Selection mutated frozen facts'
    for bucket in totals.values():
        n = bucket['candidates']
        bucket['realized_selection_rate'] = bucket['selected'] / n
        bucket['mean_inclusion_probability'] = bucket.pop('sum_expected') / n
    return {'version': VERSION, 'policy': POLICY, 'variant_seeds': [0, seeds-1], 'person_count': len(rows),
            'role': 'Development-panel editorial simulation; not prevalence validation or achieved prose retention',
            'sampled_json_sha256': hashlib.sha256((source / 'sampled.json').read_bytes()).hexdigest(),
            'profiles_jsonl_sha256': hashlib.sha256((source / 'profiles.jsonl').read_bytes()).hexdigest(),
            'selector_sha256': hashlib.sha256((ROOT / 'src/rich_salience.py').read_bytes()).hexdigest(),
            'audit_code_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'facts_unchanged': True, 'reversed_assignment_order_stable': True,
            'selected_anchor_counts': distribution(counts),
            'overload_warnings': sum(n > POLICY['overload_warning_count'] for n in counts),
            'groups': dict(totals), 'prevalence_bases_in_one_panel': dict(source_bases),
            'old_life_selected_detail_counts': distribution(passage_counts) if passage_counts else {},
            'old_life_replay_warnings': replay_warnings, 'people': per_person,
            'limits': ['Repeated seeds for the same 16 people are not independent population samples.',
                       'Unknown and conditional prevalence are not national Swedish marginal estimates.',
                       'Whole-passage replay uses old life records and cannot establish new writer retention.',
                       'No seed was chosen to force a named person to mention a desired characteristic.']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-run', type=Path, required=True)
    parser.add_argument('--seeds', type=int, default=300)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.seeds < 2:
        parser.error('Use at least two seeds')
    result = audit(args.source_run, args.seeds)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k not in ('people',)}, ensure_ascii=False, indent=2))
