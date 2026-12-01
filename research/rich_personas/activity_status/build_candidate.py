"""Reproduce an INACTIVE BAS candidate from cached primary JSON-stat data.

No sampling, source modification, source access or production-library updates.
"""
from collections import defaultdict, Counter
import hashlib
import itertools
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATUS = {'000006HI': 'employed', '000004YH': 'registered_unemployed',
          '000006IE': 'student', '000006IF': 'pensioner',
          '000006IG': 'sickness_benefit_status', '000006IH': 'other'}


def load(name):
    return json.loads((HERE / 'raw' / name).read_text())


def groups(name, measure):
    data = load(name)
    codes = [sorted(data['dimension'][dim]['category']['index'],
                    key=data['dimension'][dim]['category']['index'].get) for dim in data['id']]
    assert [len(c) for c in codes] == data['size']
    size = math.prod(data['size'])
    values = data['value']
    if isinstance(values, list):
        assert len(values) == size
    result = defaultdict(dict)
    for i, coordinate in enumerate(itertools.product(*codes)):
        row = dict(zip(data['id'], coordinate))
        value = values[i] if isinstance(values, list) else values.get(str(i))
        assert value is None or (type(value) in (int, float) and math.isfinite(value) and value >= 0)
        key = tuple((k, row[k]) for k in data['id'] if k != measure)
        result[key][row[measure]] = {'value': value, 'flat_index': i,
                                   'status': data.get('status', {}).get(str(i))}
    return data, result


def build():
    data, raw = groups('TAB6260_2025M12_data.json', 'ContentsCode')
    cells, deltas = [], []
    for key, observations in raw.items():
        dimensions = dict(key)
        counts = {STATUS[k]: observations[k]['value'] for k in STATUS}
        total = observations['000006I8']['value']
        complete = all(v is not None for v in counts.values())
        denominator = sum(counts.values()) if complete else None
        delta = denominator - total if complete else None
        if complete:
            deltas.append(delta)
        cells.append({'dimensions': dimensions, 'published_counts': counts,
            'published_total': total, 'six_state_sum': denominator, 'sum_minus_published_total': delta,
            'complete_observed_six_state_vector': complete,
            'candidate_probabilities': {k: v / denominator for k, v in counts.items()} if complete and denominator else None,
            'source_coordinates': observations,
            'normalization': 'Normalize six disjoint published state counts; keep independently perturbed total and delta. Never replace a missing state with zero.'})
    worker_data, raw_worker = groups('TAB2606_2025M12_data.json', 'Yrkesstallning')
    workers = []
    for key, observations in raw_worker.items():
        counts = {k: observations[k]['value'] for k in ('ANST', 'EGAB', 'EGFÖR')}
        workers.append({'dimensions': dict(key), 'published_counts': counts,
                        'published_total': observations['TOT']['value'],
                        'sum_minus_published_total': sum(counts.values()) - observations['TOT']['value'],
                        'source_coordinates': observations})
    sources = {str(p.relative_to(HERE)): hashlib.sha256(p.read_bytes()).hexdigest()
               for p in sorted((HERE / 'raw').glob('*')) if p.is_file()}
    result = {
        'schema_version': 'bas-activity-status-inactive-candidate-0.1', 'activation_status': 'INACTIVE_REQUIRES_YREG_RECONCILIATION',
        'not_a_nonemployee_conditional_distribution': True,
        'source': {'publisher': 'SCB', 'table': 'TAB6260', 'reference_month': '2025M12',
                   'release_updated': data['updated'], 'preliminary_revised_series': True,
                   'api': 'https://statistikdatabasen.scb.se/api/v2/tables/TAB6260',
                   'query_file': 'raw/TAB6260_2025M12_query.json'},
        'measurement': {'unit': 'registered resident person in the BAS monthly frame',
            'frame_date': '2025-11-30 for the December2025 preliminary monthly register',
            'states': STATUS, 'hierarchical_first_step': list(STATUS.values()),
            'second_step': 'Some residual other cases become employed using earlier Nordic income information.',
            'denominator': 'all resident people in the stated source region/sex/age-band/birth-region cell; not the labour force',
            'observed_geography': 'national plus21counties, residence based',
            'missing_code': '.. is unavailable/too uncertain/confidential; retained as null',
            'income_or_health_inference': 'No income amount, diagnosis, all-time activity, full-time status or duration is assigned.'},
        'eligibility_of_fully_observed_vectors': '16–19 and five-year bands20–64 only in this extraction; 15–19,65–69,70–74,15–74 have a missing published unemployment cell.',
        'modeling_requirements': [
            'The six-state vectors apply to the whole source population, not to employee_register_member=false.',
            'YREG employees include own-AB entrepreneurs and exclude Nordic income recipients; do not subtract BAS ANST alone or add EGAB as a wholly new complement.',
            'BAS worker type is available in broad15–24/25–54/55–74 bands, not the fine status bands. No fine-age/education joint is supplied.',
            'A future sampler must declare within-age-band, reference-month/population-frame and remaining joint assumptions; it must preserve existing employees or explicitly version replacement.',
            'Published year averages describe average monthly stocks, not unique annual people; this candidate deliberately uses one month.',
            'No age below15 or75+ is covered. Missing vectors need explicit source/age-boundary treatment, not silent normalization of five states.'
        ],
        'status_cells': cells, 'worker_type_companion': {'table': 'TAB2606', 'updated': worker_data['updated'],
            'residence_content_code': '00000106', 'query_file': 'raw/TAB2606_2025M12_query.json',
            'purpose': 'Compatibility evidence only; not an executable YREG-complement adapter.', 'cells': workers},
        'numerical_validation': {'status_raw_cells': math.prod(data['size']), 'status_vectors': len(cells),
            'fully_observed_vectors': sum(c['complete_observed_six_state_vector'] for c in cells),
            'incomplete_vectors': sum(not c['complete_observed_six_state_vector'] for c in cells),
            'missing_values_by_age': dict(Counter(c['dimensions']['Alder'] for c in cells if not c['complete_observed_six_state_vector'])),
            'fully_observed_ckm_sum_delta_range': [min(deltas), max(deltas)],
            'worker_raw_cells': math.prod(worker_data['size']), 'worker_vectors': len(workers),
            'worker_ckm_sum_delta_range': [min(c['sum_minus_published_total'] for c in workers), max(c['sum_minus_published_total'] for c in workers)],
            'jsonstat_coordinates': 'Source dimension order and category indices, last dimension fastest; original flat indices retained.'},
        'source_sha256': sources,
    }
    (HERE / 'bas_2025_candidate.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(result['numerical_validation'], ensure_ascii=False))


if __name__ == '__main__':
    build()
