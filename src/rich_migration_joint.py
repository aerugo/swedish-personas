"""Opt-in regional migration association; calibrated probabilities, not microdata.

2024 regional associations are transported to existing 2025 country and fine
history margins. Suppressed seeds are sensitivity choices, not recovered counts.
No country-specific association or first-arrival history is inferred.
"""
import copy
import hashlib
import itertools
import json
import math
from pathlib import Path

from rich_households import JsonStatTable

VERSION = 'regional-migration-joint-0.2'
DIRECTORY = 'research/rich_personas/identity/migration_joint_2026-11-30'
REGIONS = ('020', '030', '040', '050', '100')
FINE_GROUNDS = ('130', '140', '150', '160', '170', '180', '190')
FINE_DURATIONS = ('630', '640', '650', '660')
GROUND = {'130': 'work_study', '140': 'work_study', '150': 'family_nonrefugee',
          '160': 'protection_family', '170': 'protection_family',
          '180': 'other_unknown', '190': 'other_unknown'}
SOURCE_GROUNDS = {'work_study': ('115',), 'family_nonrefugee': ('100',),
                  'protection_family': ('125',), 'other_unknown': ('155', '160')}
DURATION = {'630': 'under10', '640': 'under10', '650': '10plus', '660': '10plus'}
SOURCE_DURATIONS = {'under10': ('0-3', '4-9'), '10plus': ('10-',)}
COARSE = tuple(itertools.product(SOURCE_DURATIONS, SOURCE_GROUNDS))
SCENARIOS = {'reference': (2.5, 1.0), 'suppressed_low': (0.5, 1.0),
             'suppressed_high': (5.0, 1.0), 'weaker': (2.5, 0.5),
             'independent': (2.5, 0.0)}
ASSUMPTIONS = [
    '2024 broad-region association transported to 2025 age/registered-sex margins; not an observed 2025 country joint.',
    'Countries within a region share the added association; country-specific dependence remains unmeasured.',
    'Common duration bins are <10 and 10+ cumulative registered years. Finer duration and ground mix within each common bin remains the 2025 national mix conditional on age/sex.',
    'Other/missing/not-applicable grounds are combined for fitting because the source partitions differ.',
    'Suppressed 2024 counts are varied as seed scenarios within [0,5], not treated as impossible cells or recovered confidential counts. Seed scenarios need not jointly reproduce all published 2024 subtotals.',
    'Existing 2025 CKM cell weights are preserved as marginal probabilities; their disclosure-control uncertainty remains unresolved.',
    'Unknown birthplace retains the baseline age/sex distribution. Known-region log association is shrunk by published_sum/(published_sum + 5*suppressed_cells); this is a declared regularization assumption, not an estimated reliability coefficient.',
    'Latest residence ground is not initial migration motive, a complete migration history, ethnicity, religion or evidence of trauma.',
]


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
        separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def normalise(weights):
    if any(not math.isfinite(x) or x < 0 for x in weights) or sum(weights) <= 0:
        raise ValueError('Expected finite nonnegative weights with positive total')
    return [x / sum(weights) for x in weights]


def ipf(seed, rows, columns, tolerance=1e-12, max_iterations=20000):
    """Fit positive support to two probability margins; never force convergence."""
    if (not rows or not columns or len(seed) != len(rows)
            or any(len(row) != len(columns) for row in seed)):
        raise ValueError('Invalid joint matrix dimensions')
    rows, columns = normalise(rows), normalise(columns)
    if any(not math.isfinite(v) or v <= 0 for row in seed for v in row):
        raise ValueError('The regional seed must have positive finite support')
    x = [[v if rows[i] and columns[j] else 0.0 for j, v in enumerate(row)]
         for i, row in enumerate(seed)]
    for iteration in range(1, max_iterations + 1):
        for i, target in enumerate(rows):
            if target:
                factor = target / sum(x[i]); x[i] = [v * factor for v in x[i]]
        for j, target in enumerate(columns):
            if target:
                factor = target / sum(row[j] for row in x)
                for row in x: row[j] *= factor
        error = max([abs(sum(row) - rows[i]) for i, row in enumerate(x)] +
                    [abs(sum(row[j] for row in x) - columns[j]) for j in range(len(columns))])
        if error <= tolerance:
            return x, {'iterations': iteration, 'maximum_marginal_error': error,
                       'tolerance': tolerance}
    raise ValueError('Regional IPF did not converge; residual=' + str(error))


class RegionalMigrationSampler:
    def __init__(self, households, scenario='reference'):
        if scenario not in SCENARIOS:
            raise ValueError('Unknown migration scenario: ' + str(scenario))
        self.scenario, self.households = scenario, households
        self.root = households.root
        path = self.root / DIRECTORY
        self.input_hashes = {str(p.relative_to(self.root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (path/name for name in ['data.json', 'query.json', 'metadata.json',
                'data_receipt.json', 'country_crosswalk.json', 'un_m49_countries.json',
                'un_m49.html', 'un_m49_receipt.json'])}
        receipt = json.loads((path/'data_receipt.json').read_text())
        if (receipt['response_sha256'] != self.input_hashes[DIRECTORY+'/data.json'] or
                receipt['query_sha256'] != self.input_hashes[DIRECTORY+'/query.json']):
            raise ValueError('Frozen SCB migration inputs changed')
        self.table = JsonStatTable(json.loads((path/'data.json').read_text()))
        crosswalk = json.loads((path/'country_crosswalk.json').read_text())
        un_receipt = json.loads((path/'un_m49_receipt.json').read_text())
        if (crosswalk['un_source_sha256'] != self.input_hashes[DIRECTORY+'/un_m49_countries.json'] or
                crosswalk['source_table_sha256'] != receipt['response_sha256'] or
                un_receipt['sha256'] != self.input_hashes[DIRECTORY+'/un_m49.html']):
            raise ValueError('Frozen region crosswalk inputs changed')
        self.crosswalk = crosswalk['countries']
        if set(households.birthplace_labels) - set(self.crosswalk):
            raise ValueError('Country crosswalk is incomplete')
        self.sources = {'scb_regional_migration_2024': {
            'id': 'scb_regional_migration_2024', 'publisher': 'SCB',
            'title': 'Befolkning efter födelseregion, senaste grund för bosättning, vistelsetid, kön och ålder',
            'reference_year': 2024, 'unit': 'person', 'url': receipt['url'],
            'cache': DIRECTORY+'/data.json', 'sha256': receipt['response_sha256'],
            'notes': ASSUMPTIONS}, 'un_m49_country_regions': {
            'id': 'un_m49_country_regions', 'publisher': 'United Nations Statistics Division',
            'title': 'M49 country-region classification, with explicit SCB crosswalk exceptions',
            'url': un_receipt['url'], 'cache': DIRECTORY+'/un_m49.html',
            'sha256': un_receipt['sha256'], 'unit': 'country_classification',
            'note': 'Classification aid, not Swedish prevalence or migration evidence.'}}
        self._fits = {}

    def fit(self, band, sex):
        if sex not in ('1', '2') or (band, sex) not in self.households.birthplaces:
            raise ValueError('Unsupported migration age/sex stratum')
        key = (band, sex)
        if key in self._fits: return copy.deepcopy(self._fits[key])
        countries = self.households.birthplaces[key]
        row_counts = [sum(n for c, n in countries if self.crosswalk[c]['region'] == r) for r in REGIONS]
        rows = normalise(row_counts)
        old = self.households.tables['scb_integration']
        states = [{'years_in_sweden': d, 'latest_residence_ground': g}
                  for d, g in itertools.product(FINE_DURATIONS, FINE_GROUNDS)]
        fine_counts = [old.get(Kon='720' if sex == '1' else '710', Alder=band,
            VistelseSverige2=s['years_in_sweden'], BakgrVar=s['latest_residence_ground'],
            ContentsCode='000007TA', Tid='2025') for s in states]
        # This reproduces the baseline handling; report rather than hide its gaps.
        missing_2025 = [states[i] for i, v in enumerate(fine_counts) if v is None]
        fine = normalise([v or 0 for v in fine_counts])
        bins = [COARSE.index((DURATION[s['years_in_sweden']], GROUND[s['latest_residence_ground']])) for s in states]
        columns = [sum(p for j, p in enumerate(fine) if bins[j] == k) for k in range(len(COARSE))]
        source_age = {'-4': '00-04', '100+5': '100+'}.get(band, band)
        suppressed_value, strength = SCENARIOS[self.scenario]
        seed, suppressed, observed, reliability = [], 0, 0, []
        for region in REGIONS:
            row, published_sum, missing = [], 0, 0
            for d, g in COARSE:
                weights = []
                for duration, ground in itertools.product(SOURCE_DURATIONS[d], SOURCE_GROUNDS[g]):
                    count = self.table.get(Fodelseregion=region, Bosattning=ground,
                        Vistelsetid=duration, Kon='200' if sex == '1' else '100',
                        Alder=source_age, ContentsCode='000003FE', Tid='2024')
                    suppressed += count is None; observed += count is not None
                    missing += count is None
                    published_sum += count or 0
                    weights.append(suppressed_value if count is None else count)
                row.append(sum(weights))
            weight = published_sum / (published_sum + 5*missing) if published_sum else 0.
            reliability.append({'region':region,'published_sum':published_sum,
                'suppressed_leaf_cells':missing,'association_weight':weight,
                'used_for_dependence':region!='100'})
            source_probabilities=normalise(row)
            seed.append([p*(q/p)**(strength*weight) if p else 1.0
                         for p,q in zip(columns,source_probabilities)])
        # Treat unknown region as missing conditioning information, retaining an
        # exact baseline row. Known rows fit the remaining mass to the same columns.
        known_mass=sum(rows[:-1])
        if known_mass:
            known,convergence=ipf(seed[:-1],rows[:-1],columns)
            matrix=[[v*known_mass for v in row] for row in known]
        else:
            matrix=[[0.]*len(columns) for _ in rows[:-1]]
            convergence={'iterations':0,'maximum_marginal_error':0.,'tolerance':1e-12}
        matrix.append([rows[-1]*p for p in columns])
        result = {'version': VERSION, 'scenario': self.scenario, 'age_band': band,
            'registered_sex': sex, 'regions': list(REGIONS), 'coarse_states': [list(s) for s in COARSE],
            'row_probabilities': rows, 'column_probabilities': columns, 'joint': matrix,
            'fine_states': states, 'fine_probabilities': fine, 'fine_to_coarse': bins,
            'country_counts': countries, 'source_suppressed_leaf_cells': suppressed,
            'source_published_leaf_cells': observed, 'missing_baseline_2025_cells': missing_2025,
            'source_seed_suppressed_value': suppressed_value, 'source_association_power': strength,
            'regional_evidence_weights':reliability,
            'unknown_birthplace_rule':'fixed_to_baseline_age_sex_history_distribution',
            'convergence': convergence, 'assumptions': ASSUMPTIONS,
            'source_hashes': {**self.households.input_hashes, **self.input_hashes}}
        result['fit_sha256'] = digest(result)
        self._fits[key] = copy.deepcopy(result)
        return result

    def distribution(self, band, sex, country):
        fit = self.fit(band, sex)
        if country not in dict(fit['country_counts']) or dict(fit['country_counts'])[country] <= 0:
            raise ValueError('Country has no positive baseline mass in this stratum')
        r = REGIONS.index(self.crosswalk[country]['region'])
        weights = []
        for j, p in enumerate(fit['fine_probabilities']):
            k = fit['fine_to_coarse'][j]
            weights.append(0.0 if p == 0 else fit['joint'][r][k] / fit['row_probabilities'][r] *
                           p / fit['column_probabilities'][k])
        # Numerical row residuals are at most the declared IPF tolerance.
        probabilities = normalise(weights)
        return {'states': fit['fine_states'], 'probabilities': probabilities,
                'meaning': 'Calibrated conditional model probabilities, not observed cell headcounts',
                'model': {'version': VERSION, 'scenario': self.scenario, 'fit_sha256': fit['fit_sha256'],
                          'country': country, 'region': REGIONS[r], 'age_band': band,
                          'registered_sex': sex, 'source_year': 2024, 'target_year': 2025}}

    def draw(self, band, sex, country, rng):
        distribution = self.distribution(band, sex, country)
        uniform, cumulative = rng.random(), 0.0
        for state, probability in zip(distribution['states'], distribution['probabilities']):
            cumulative += probability
            if uniform < cumulative:
                distribution['selected_probability'] = probability
                return state, distribution, uniform
        raise ValueError('Migration draw outside probability support')
