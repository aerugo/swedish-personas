"""Check provenance, numeric extraction, and probability-shape invariants."""
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
components = json.loads((ROOT / 'components.json').read_text())['components']
sources = json.loads((ROOT / 'sources.json').read_text())['sources']
by_id = {c['id']: c for c in components}
by_source = {s['id']: s for s in sources}
assert len(by_id) == len(components)
assert len(by_source) == len(sources)
hash_checks = []
extraction_checks = 0

def valid_percent(value):
    if isinstance(value, dict):
        for v in value.values():
            valid_percent(v)
    elif value is not None:
        assert isinstance(value, (int, float)) and 0 <= value <= 100, value

for s in sources:
    cache = s.get('cached_pdf') or s.get('cache_path')
    if cache:
        actual = hashlib.sha256((ROOT / cache).read_bytes()).hexdigest()
        assert actual == s['sha256'], s['id']
        hash_checks.append(s['id'])
    if 'definitions' in s:
        d = s['definitions']
        assert hashlib.sha256((ROOT / d['cached_pdf']).read_bytes()).hexdigest() == d['sha256']

for c in components:
    assert c['source_id'] in by_source, c['id']
    if c['reference_year'] is None:
        assert c['status'] == 'approximate_model_prior' and c['publication_year'] == 2024
        assert c['id'] == 'scouts_membership_youth_prior'
    else:
        assert c['reference_year'] <= 2026
    valid_percent(c['statistic'].get('percent'))
    if c['statistic']['kind'] == 'nested_frequency_distribution':
        bins = c['statistic']['exclusive_percent_derived']
        assert sum(bins.values()) == 100 and min(bins.values()) >= 0, c['id']
    if c['statistic']['kind'] == 'distribution':
        total = sum(c['statistic']['percent'].values())
        # The publisher explicitly rounds boat-object shares to a total of 101.
        assert abs(total - 100) <= 0.1, c['id']
    for field in ('conditional_annual_estimates', 'conditional_estimates', 'joint_cells'):
        for cell in c.get(field, []):
            valid_percent(cell['percent'])
            if 'margin_percent_points' in cell and cell['margin_percent_points'] is not None:
                assert cell['margin_percent_points'] >= 0
    for other in c.get('mutually_exclusive_with', []):
        assert c['id'] in by_id[other].get('mutually_exclusive_with', []), c['id']
    if c['id'].startswith('ulf_'):
        raw = json.loads((ROOT / c['all_conditional_rows_path']).read_text())['data']
        lookup = {tuple(r['key']): r['values'] for r in raw}
        for cell in c['joint_cells']:
            expected = lookup[tuple(cell['source_keys'])]
            actual = None if expected[0] == '..' else float(expected[0])
            margin = None if expected[1] == '..' else float(expected[1])
            assert cell['percent'] == actual and cell['margin_percent_points'] == margin
            extraction_checks += 1
        total_key = (c['source_locator']['indicator'], '16+', '00', c['source_locator']['year_interval'])
        assert c['statistic']['percent'] == float(lookup[total_key][0])
        extraction_checks += 1

for left, right in [('ulf_E210','ulf_E211'), ('ulf_E241','ulf_F670')]:
    l, r = by_id[left], by_id[right]
    assert l['statistic']['percent'] + r['statistic']['percent'] <= 100
    keys = lambda c: {(v['age_min'], v['age_max'], v['registered_sex']): v for v in c['joint_cells']}
    for key, cell in keys(l).items():
        assert cell['percent'] + keys(r)[key]['percent'] <= 100

debt = by_id['enforcement_debt']
assert sum(c['count'] for c in debt['joint_cells']) == 342135
assert sum(c['count'] for c in debt['joint_cells'] if c['registered_sex'] == 'female') == 127029
for cell in debt['joint_cells']:
    assert cell['percent'] == 100 * cell['count'] / cell['denominator_count']

alternatives = json.loads((ROOT / 'dependency_evidence.json').read_text())['cells']
raw_economy = json.loads((ROOT / 'raw/scb_economy_expanded.json').read_text())['data']
lookup = {tuple(r['key']): r['values'] for r in raw_economy}
for cell in alternatives:
    raw = lookup[tuple(cell['source_keys'])]
    assert cell['percent'] == (None if raw[0] == '..' else float(raw[0]))
    assert cell['margin_percent_points'] == (None if raw[1] == '..' else float(raw[1]))

result = {
    'validated_date': '2026-11-29',
    'scope': 'Research data integrity; does not establish joint population representativeness or production activation.',
    'sources': len(sources), 'research_entries': len(components),
    'status_counts': dict(Counter(c['status'] for c in components)),
    'unit_counts': dict(Counter(c['unit'] for c in components)),
    'domain_counts': dict(Counter(c['domain'] for c in components)),
    'reference_year_counts': dict(Counter(c['reference_year'] for c in components)),
    'cached_source_hashes_checked': hash_checks,
    'scb_numeric_cells_checked_against_raw': extraction_checks,
    'alternative_conditional_cells_checked_against_raw': len(alternatives),
    'joint_age_sex_cells': sum(len(c.get('joint_cells', [])) for c in components),
    'missing_joint_cells_preserved_as_null': sum(cell['percent'] is None for c in components for cell in c.get('joint_cells', [])),
    'separate_conditional_cells': sum(len(c.get('conditional_estimates', [])) + len(c.get('conditional_annual_estimates', [])) for c in components),
    'debt_count': 342135,
    'approximate_resident_denominator': sum(c['denominator_count'] for c in debt['joint_cells']),
    'checks_passed': ['unique IDs', 'source references', 'cache integrity', 'probability bounds',
                      'frequency partitions', 'conditional SCB extraction', 'exclusive question pairs',
                      'debt age-sex totals and derivations'],
}
(ROOT / 'validation.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps(result, ensure_ascii=False, indent=2))
