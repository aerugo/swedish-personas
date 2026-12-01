"""Experimental name-conditioned family birthplaces, with fixed population margins.

No ethnicity prediction. Name associations are uncalibrated modeling assumptions.
Foreign-born parents remain unresolved. All probabilities describe synthetic draws.
Requires numpy (the repository's .venv-names environment).
"""
import csv
import hashlib
import json
import math
import random
from collections import defaultdict, OrderedDict
from pathlib import Path

import numpy as np

from rich_households import JsonStatTable
from rich_name_clusters import Matcher
from rich_name_dependencies import normalized_name, digest, INPUTS as NAME_INPUTS
from rich_name_evidence import stable_id
from grounded_population import BACKGROUND

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = 'research/rich_personas/naming/birth_country_plan_2026-12-01'
CLUSTERS = 'research/rich_personas/naming/cluster_matching'
VERSION = 'name-family-birthplaces-0.1'
KEY = 'name_family_birthplaces'
UNKNOWN = 'ÖOF'
ASSUMPTIONS = [
    'Experimental synthetic assignments; no independent name-to-birthplace probability calibration.',
    '2025 CKM leaves are normalized within their published categories; original counts and adjustments are retained.',
    'All-age parental country mixtures and same/different-country fractions are transported to each age/sex/county category.',
    'Different-country parent pairs fit measured maternal and paternal margins; their remaining association is a sensitivity assumption.',
    'Foreign-born parental countries are unresolved, never copied from the focal birthplace.',
    'Own foreign birthplace uses national age/sex counts; country-specific county association is not reconstructed.',
    'Legacy naming labels, cluster-to-label projection and country associations are model features, not ethnic labels or measured likelihoods.',
    'Nguyen/Nguyễn has dictionary-supported Vietnamese naming association, not a measured birthplace probability.',
    'A family naming profile averages parental naming associations without assigning surname inheritance to either parent.',
    'Same naming profile has the same name score across generational structures; generation differences arise from demographic priors.',
    'Published parental-background categories may include SCB imputation; exact synthetic countries are not measured individual facts.',
    'A positive base-population county/age/sex cell with zero background-table mass uses national background proportions for the same age and registered sex; this explicit model transport is not measured county evidence.',
]


def normalise(values):
    a = np.asarray(values, dtype=float)
    if not np.all(np.isfinite(a)) or np.any(a < 0) or a.sum() <= 0:
        raise ValueError('Expected finite nonnegative weights with positive mass')
    return a / a.sum()


def fit_matrix(seed, rows, columns, tolerance=1e-11, max_iterations=10000):
    """IPF with explicit structural zero support and convergence reporting."""
    rows, columns = normalise(rows), normalise(columns)
    x = np.asarray(seed, dtype=float).copy()
    if x.shape != (len(rows), len(columns)) or not np.all(np.isfinite(x)) or np.any(x < 0):
        raise ValueError('Invalid coupling seed')
    x[rows == 0, :] = 0; x[:, columns == 0] = 0
    for iteration in range(max_iterations):
        r = x.sum(axis=1)
        if np.any((r == 0) & (rows > 0)):
            raise ValueError('Infeasible row support')
        x *= np.divide(rows, r, out=np.zeros_like(rows), where=r > 0)[:, None]
        c = x.sum(axis=0)
        if np.any((c == 0) & (columns > 0)):
            raise ValueError('Infeasible column support')
        x *= np.divide(columns, c, out=np.zeros_like(columns), where=c > 0)[None, :]
        error = max(float(np.max(abs(x.sum(1)-rows))), float(np.max(abs(x.sum(0)-columns))))
        if error < tolerance:
            return x, {'iterations': iteration+1, 'maximum_marginal_error': error}
    raise ValueError('Birthplace coupling did not converge: '+str(error))


class FamilyBirthplaceSampler:
    def __init__(self, root=ROOT, strength=1.0, pair_association=0.0, cluster_mix=0.2,
                 *, compact_receipts=False, name_cache_size=202, context_cache_size=256):
        self.root = Path(root)
        if type(compact_receipts) is not bool:
            raise TypeError('compact_receipts must be a boolean')
        if any(type(n) is not int or n < 1 for n in (name_cache_size, context_cache_size)):
            raise ValueError('Cache sizes must be positive integers')
        self.compact_receipts = compact_receipts
        self.name_cache_size = name_cache_size
        self.context_cache_size = context_cache_size
        if any(not math.isfinite(v) or not 0 <= v <= 1 for v in (strength, pair_association, cluster_mix)):
            raise ValueError('Scenario parameters must be finite values in [0,1]')
        self.parameters = dict(strength=strength, pair_association=pair_association, cluster_mix=cluster_mix)
        self.names = Matcher(root=self.root)
        files = list(NAME_INPUTS) + [CLUSTERS+'/'+f for f in (
            'refined-clusters-24.npz', 'refined-pair-link-model.json', 'pair-panel.json')]
        files += ['research/rich_personas/naming/evidence_v2/embedding-ids.json']
        files += [DIRECTORY+'/'+f for f in ('parent_origin_data.json', 'parent_origin_metadata.json',
            'parent_origin_query.json', 'parent_origin_receipt.json', 'background_data.json',
            'background_query.json', 'background_metadata.json', 'background_receipt.json', 'association_policy.json')]
        files += ['data/scb/background_by_county_age_sex_2025.csv', 'data/scb/birth_country_by_age_2025.csv',
                  'data/scb/source.json', 'data/grounded_sources/manifest.json',
                  'data/scb_county_age_sex_marital_2025.csv']
        self.input_hashes = {p: hashlib.sha256((self.root/p).read_bytes()).hexdigest() for p in files}
        for prefix in ('parent_origin', 'background'):
            receipt = json.loads((self.root/DIRECTORY/(prefix+'_receipt.json')).read_text())
            for suffix in ('data', 'query'):
                key = 'response_sha256' if suffix == 'data' else 'query_sha256'
                if receipt[key] != self.input_hashes[DIRECTORY+'/'+prefix+'_'+suffix+'.json']:
                    raise ValueError('Frozen SCB input changed: '+prefix)
        self.policy = json.loads((self.root/DIRECTORY/'association_policy.json').read_text())
        if self.policy['version'] != VERSION:
            raise ValueError('Unsupported name association policy')
        self.code_hashes = {p: hashlib.sha256((self.root/p).read_bytes()).hexdigest() for p in
            ('src/rich_name_birthplaces.py', 'src/rich_name_clusters.py', 'src/rich_name_dependencies.py',
             'src/rich_name_evidence.py', 'src/rich_households.py', 'src/grounded_population.py')}
        self.model_sha256 = digest({'inputs': self.input_hashes, 'code': self.code_hashes,
                                    'parameters': self.parameters, 'version': VERSION})
        self.sources = {'name_family_birthplaces_model': {
            'id': 'name_family_birthplaces_model', 'title': 'Experimental name and family birthplace model',
            'origin': 'model_prior_assignment', 'reference_year': 2025,
            'cache': DIRECTORY+'/association_policy.json', 'sha256': self.input_hashes[DIRECTORY+'/association_policy.json'],
            'notes': ASSUMPTIONS}, 'scb_parent_origin_2025': {
            'id': 'scb_parent_origin_2025', 'publisher': 'SCB', 'reference_year': 2025,
            'url': 'https://www.statistikdatabasen.scb.se/pxweb/sv/ssd/START__BE__BE0101__BE0101Q/FolkmForUrspCKMv2/',
            'cache': DIRECTORY+'/parent_origin_data.json', 'sha256': self.input_hashes[DIRECTORY+'/parent_origin_data.json']}}
        self.sources.update(self.names.base.sources)
        source = json.loads((self.root/'data/scb/source.json').read_text())
        own = source['tables']['birth_country_by_age_2025']
        self.sources['scb_birth_country_age_2025'] = {'id':'scb_birth_country_age_2025',
            'publisher':'SCB','title':own['title'],'reference_year':2025,'url':source['api']+own['path'],
            'cache':'data/scb/birth_country_by_age_2025.csv',
            'sha256':self.input_hashes['data/scb/birth_country_by_age_2025.csv']}
        manifest = json.loads((self.root/'data/grounded_sources/manifest.json').read_text())
        self.sources['scb_background_2025'] = manifest['sources']['scb_background_2025']
        families = {f for values in self.names.base.config['country_families'].values() for f in values}
        self.labels = ['UNRESOLVED'] + sorted(families - {'UNKNOWN', 'INT'}) + ['VIETNAMESE']
        self.li = {v: i for i,v in enumerate(self.labels)}
        self._features = {}; self._name_fits = OrderedDict(); self._fits = OrderedDict()
        self.base_population_contexts = {(r['county_code'], r['age'], r['sex_code'])
            for r in csv.DictReader((self.root/'data/scb_county_age_sex_marital_2025.csv').read_text().splitlines())
            if float(r['population']) > 0}
        self._load_population()
        self._build_features()
        self._build_states()

    def metadata(self):
        return {'version': VERSION, 'model_sha256': self.model_sha256, 'parameters': self.parameters,
                'reference_year': 2025, 'independently_calibrated': False, 'production_default': False,
                'foreign_born_parent_policy': 'unresolved', 'assumptions': ASSUMPTIONS,
                'reconciliation': self.reconciliation, 'parent_pair_fit': self.parent_pair_fit,
                'source_ids': sorted(self.sources), 'input_hashes': self.input_hashes,
                'code_hashes': self.code_hashes, 'association_policy': self.policy}

    def _load_population(self):
        table = JsonStatTable(json.loads((self.root/DIRECTORY/'parent_origin_data.json').read_text()))
        self.countries = list(table.indices['Fodelseland'])
        self.country_labels = {**table.labels['Fodelseland'], 'SE': 'Sverige'}
        self.origin = {o: np.array([table.get(Ursprung=o, Kon='TotSa', Fodelseland=c,
                       ContentsCode='000008GM', Tid='2025') for c in self.countries], dtype=float)
                       for o in table.indices['Ursprung']}
        if any(not np.all(np.isfinite(v)) for v in self.origin.values()):
            raise ValueError('Missing parental country cells cannot be treated as zero counts')
        self.background = defaultdict(lambda: np.zeros(4)); self.foreign = defaultdict(dict)
        for row in csv.DictReader((self.root/'data/scb/background_by_county_age_sex_2025.csv').read_text().splitlines()):
            g = row['UtlBakgrund']
            if g in ('08', '4', '5', '6'):
                self.background[(row['Region'], row['Alder'], row['Kon'])][('08','4','5','6').index(g)] += float(row['count'])
        national = JsonStatTable(json.loads((self.root/DIRECTORY/'background_data.json').read_text()))
        self.national_background = {a: np.array([national.get(Region='00', UtlBakgrund=g, Alder=a,
            Kon='TotSa', ContentsCode='0000086U', Tid='2025') for g in ('08','4','5','6')], dtype=float)
            for a in national.indices['Alder']}
        for row in csv.DictReader((self.root/'data/scb/birth_country_by_age_2025.csv').read_text().splitlines()):
            c = row['Fodelseland']
            if c in self.countries:
                self.foreign[(row['Alder'], row['Kon'])][c] = float(row['count'])
        sums = {o: float(v.sum()) for o,v in self.origin.items()}
        different = (sums['Inr2uOF'] + sums['Inr2uOM']) / 2
        self.same_fraction = sums['Inr2uS']/(sums['Inr2uS']+different)
        self.mother_fraction = sums['Inr1uM']/(sums['Inr1uM']+sums['Inr1uF'])
        self.reconciliation = {'raw_parent_category_sums': sums,
            'different_parent_total_consensus': different,
            'normalized_same_country_fraction': self.same_fraction,
            'normalized_foreign_mother_fraction_in_one_foreign_parent': self.mother_fraction,
            'raw_national_background': self.national_background['tot'].tolist(),
            'published_population_total': national.get(Region='00', UtlBakgrund='TotUI', Alder='tot',
                Kon='TotSa', ContentsCode='0000086U', Tid='2025'),
            'method': 'Normalize category leaves; use mean of maternal/paternal different-country totals; preserve each within-category country proportion.'}

    def _build_features(self):
        # Cluster projections are based only on already provisional labels.
        # No locale identifier is treated as a birth-country label.
        counts = {r: np.zeros((24, len(self.labels))) for r in ('given','family')}
        vocabulary = {'given': set().union(*(set(x) for x in self.names.base.stock.values())),
                      'family': set(self.names.base.surnames)}
        for role, names in vocabulary.items():
            for name in sorted(names):
                label, source = self.names.base.label('G' if role == 'given' else 'S', name)
                index = self.names.ids.get(stable_id(role, name))
                if index is not None and label in self.li and 'heuristic' not in source:
                    for cluster, weight in zip(self.names.clusters[index], self.names.strengths[index]):
                        counts[role][cluster, self.li[label]] += weight
        self.cluster_projection = {}
        for role, count in counts.items():
            count[:,0] += self.policy['cluster_unresolved_pseudocount']
            self.cluster_projection[role] = count/count.sum(1)[:,None]
        self.dictionary_given = {normalized_name(r['given']) for r in json.loads(
            (self.root/CLUSTERS/'pair-panel.json').read_text())['records']
            if r['family'] == 'Nguyen' and r['split'] == 'train'}
        self.feature_representatives = {}
        for role, names in vocabulary.items():
            for name in sorted(names):
                self.feature_representatives.setdefault((role,normalized_name(name)),name)
                self.feature(role, name)

    def feature(self, role, name):
        if role not in ('given','family') or not isinstance(name,str) or not name.strip():
            raise ValueError('A nonempty name and explicit component role are required')
        key = role, normalized_name(name)
        if key in self._features: return self._features[key]
        if key == ('family','nguyễn'):
            self._features[key] = self.feature('family','Nguyen').copy()
            return self._features[key]
        f = np.zeros(len(self.labels)); f[0] = 1
        label, provenance = self.names.base.label('G' if role == 'given' else 'S', name)
        i = self.names.ids.get(stable_id(role, name))
        # Normalized lookup does not erase spelling or admit names for generation.
        if i is not None and label in self.li and 'heuristic' not in provenance:
            unresolved = self.policy['legacy_unresolved_share']
            f[:] = 0; f[0] = unresolved; f[self.li[label]] = 1-unresolved
            mix = self.parameters['cluster_mix']
            projection = sum(w*self.cluster_projection[role][k] for k,w in zip(self.names.clusters[i],self.names.strengths[i]))
            f = (1-mix)*f + mix*normalise(projection)
        if (role == 'family' and key[1] in ('nguyen','nguyễn')) or (role == 'given' and key[1] in self.dictionary_given and label != 'INT'):
            association = self.policy['dictionary_feature_share']
            f = (1-association)*f; f[self.li['VIETNAMESE']] += association
        f = normalise(f); self._features[key] = f
        return f

    def describe(self, role, name):
        d = self.names.descriptor(role, name)
        d['feature_memberships'] = {k: float(v) for k,v in zip(self.labels,self.feature(role,name)) if v > 0}
        d['memberships_are_probabilities_of_birthplace'] = False
        d['normalized_lookup'] = normalized_name(name)
        d['feature_lookup_entry'] = ('Nguyen' if role=='family' and normalized_name(name)=='nguyễn'
                                    else self.feature_representatives.get((role,normalized_name(name))))
        d['variant_link'] = 'Nguyễn → Nguyen (dictionary-documented form)' if role=='family' and normalized_name(name)=='nguyễn' else None
        d['dictionary_association'] = (self.policy['vietnamese_source'] if 'VIETNAMESE' in d['feature_memberships'] else None)
        return d

    def _country_profile(self, country):
        v = np.zeros(len(self.labels))
        for family in self.names.base.config['country_families'].get(self.country_labels[country],[]):
            if family in self.li: v[self.li[family]] = 1.
        if country == 'VN': v[self.li['VIETNAMESE']] = 1.
        return v

    def _build_states(self):
        self.profiles = {c: self._country_profile(c) for c in self.countries+['SE']}
        seed = np.ones((len(self.countries),len(self.countries)))
        if self.parameters['pair_association']:
            p = np.array([self.profiles[c] for c in self.countries])
            seed += self.parameters['pair_association'] * (p@p.T)
        for i,c in enumerate(self.countries):
            if c != UNKNOWN: seed[i,i] = 0
        pair, self.parent_pair_fit = fit_matrix(seed,self.origin['Inr2uOM'],self.origin['Inr2uOF'])
        self.parent_pair = pair
        states, weights, kinds = [], [], []
        def add(kind, b, m, f, weight):
            if weight <= 0: return
            states.append((b,m,f)); weights.append(weight); kinds.append(kind)
        add('6','SE','SE','SE',1)
        for i,c in enumerate(self.countries):
            add('08',c,None,None,1)  # Age/sex distribution is applied below.
            add('4','SE',c,c,self.same_fraction*normalise(self.origin['Inr2uS'])[i])
            add('5','SE',c,'SE',self.mother_fraction*normalise(self.origin['Inr1uM'])[i])
            add('5','SE','SE',c,(1-self.mother_fraction)*normalise(self.origin['Inr1uF'])[i])
        for i,m in enumerate(self.countries):
            for j,f in enumerate(self.countries):
                add('4','SE',m,f,(1-self.same_fraction)*pair[i,j])
        # Two unknown codes can occur in either parental source structure.
        # Merge observationally identical triples so receipt probabilities are joint probabilities.
        combined = {}
        for state, weight, kind in zip(states, weights, kinds):
            combined[(kind, state)] = combined.get((kind, state), 0.) + weight
        states = [state for kind,state in combined]
        kinds = [kind for kind,state in combined]
        weights = list(combined.values())
        self.states = states; self.kinds = np.array(kinds); self.state_weights = np.array(weights)
        signatures, group_ids, profiles = {}, [], []
        for b,m,f in states:
            v = self.profiles[b] if b != 'SE' else (self.profiles[m]+self.profiles[f])/2
            key = tuple(v)
            if key not in signatures:
                signatures[key] = len(profiles); profiles.append(v)
            group_ids.append(signatures[key])
        self.group_ids = np.array(group_ids); self.group_profiles = np.array(profiles)
        self._foreign_indices = [(i,self.countries.index(b)) for i,(b,m,f) in enumerate(states) if b != 'SE']
        self.state_index = {v:i for i,v in enumerate(states)}

    @staticmethod
    def context(age, sex, county):
        if isinstance(age,bool) or not isinstance(age,int) or not 0 <= age <= 100:
            raise ValueError('age must be an integer in [0,100]; 100 represents 100+')
        if sex not in ('1','2'): raise ValueError('registered sex must be 1 or 2')
        if county is not None and (not isinstance(county,str) or len(county)!=2):
            raise ValueError('county must be a two-character SCB code or None')
        return age,sex,county

    def prior(self, age, sex, county=None):
        self.context(age,sex,county)
        a = '100+1' if age == 100 else str(age)
        if county is None:
            # Marginalize county using the count-table population, keeping sex.
            counts = sum((v for (c,y,s),v in self.background.items() if y==a and s==sex),np.zeros(4))
        else:
            key = (county,a,sex)
            if key not in self.background and key not in self.base_population_contexts:
                raise ValueError('Unsupported county/age/sex context')
            counts = self.background.get(key, np.zeros(4))
        raw_counts = counts.copy()
        effective_county, transport = county, None
        if counts.sum() == 0:
            counts = sum((v for (c,y,s),v in self.background.items() if y==a and s==sex),np.zeros(4))
            if counts.sum() <= 0:
                raise ValueError('No positive national background source for zero county context')
            effective_county = None
            transport = {'origin': 'model_prior_assignment',
                         'reason': 'zero_count_county_background_cell',
                         'policy': 'national_same_age_and_registered_sex_proportions',
                         'requested_county': county, 'effective_county': None,
                         'effective_background_counts': counts.tolist()}
        bg = normalise(counts)
        band = '-4' if age < 5 else '100+5' if age == 100 else f'{age//5*5}-{age//5*5+4}'
        foreign = normalise([self.foreign[(band,sex)].get(c,0) for c in self.countries])
        q = self.state_weights.copy()
        for code,mass in zip(('08','4','5','6'),bg): q[self.kinds == code] *= mass
        for i,j in self._foreign_indices: q[i] = bg[0]*foreign[j]
        return normalise(q), {'age':age,'registered_sex':sex,'county':county,'reference_year':2025,
            'raw_background_counts':raw_counts.tolist(),'background_probabilities':dict(zip(('08','4','5','6'),bg.tolist())),
            **({'background_context_transport': transport, 'effective_county': effective_county} if transport else {}),
            'foreign_birth_country_age_band':band,'county_missing_rule':'population_count_marginalization' if county is None else None}

    def name_fit(self, sex, year):
        key = sex,year
        if key in self._name_fits: return self._name_fits[key]
        f = self.names.fitted(sex,year)
        def projection(role, groups):
            return np.array([sum(w*self.feature(role,n) for n,w in names.items())/sum(names.values()) for names in groups])
        a = projection('given',f['given_names']); b = projection('family',f['family_names'])
        mass = a.T@f['joint']@b
        if len(self._name_fits)>=self.name_cache_size:self._name_fits.popitem(last=False)
        self._name_fits[key] = {'mass':mass,'names':f}
        return self._name_fits[key]

    def fit(self, age, sex, county=None):
        key = self.context(age,sex,county)
        if key in self._fits:return self._fits[key]
        prior, context = self.prior(*key)
        target = np.bincount(self.group_ids,weights=prior,minlength=len(self.group_profiles))
        mass = self.name_fit(sex,2025-age)['mass'].ravel(); active = np.flatnonzero(mass>0)
        l = len(self.labels); evidence = 1+self.policy['score_gain']*self.group_profiles.T
        evidence[0,:] = 1
        seed = np.array([np.sqrt(evidence[i//l]*evidence[i%l]) for i in active]) ** self.parameters['strength']
        # Reserve the exact prior row for a fully unresolved name.
        known = active[active!=0]; known_mass = float(mass[known].sum())
        rows = np.zeros((l*l,len(target)))
        if known_mass:
            fitted, receipt = fit_matrix(seed[active!=0],mass[known],target)
            rows[known] = fitted / normalise(mass[known])[:,None]
        else: receipt = {'iterations':0,'maximum_marginal_error':0.}
        rows[0] = target
        total = mass@rows
        error = float(np.max(abs(total-target)))
        if error > 1e-8: raise ValueError('Joint name/population margin mismatch')
        result = {'prior':prior,'context':context,'target':target,'latent_name_mass':mass,
                  'conditional_groups':rows,'fit':receipt,'maximum_population_margin_error':error,
                  'active_latent_rows':active, 'compatibility_scores':seed}
        result['fit_sha256'] = hashlib.sha256(rows.tobytes()+prior.tobytes()+self.model_sha256.encode()).hexdigest()
        if len(self._fits)>=self.context_cache_size:self._fits.popitem(last=False)
        self._fits[key] = result
        return result

    def distribution(self, given, family, age, sex, county=None, fixed_birth_country=None):
        if age is None or sex is None:
            return self.marginal_distribution(given,family,age,sex,county,fixed_birth_country)
        fit = self.fit(age,sex,county)
        a,b = self.feature('given',given),self.feature('family',family)
        name_mass = np.outer(a,b).ravel()
        # Features outside the fitted generation population retain the prior.
        unsupported = (fit['latent_name_mass']==0)
        group = name_mass@fit['conditional_groups'] + name_mass[unsupported].sum()*fit['target']
        ratios = np.divide(group,fit['target'],out=np.ones_like(group),where=fit['target']>0)
        probabilities = normalise(fit['prior']*ratios[self.group_ids])
        if a[0]==1 and b[0]==1: probabilities = fit['prior'].copy()
        if fixed_birth_country is not None:
            mask = np.array([s[0]==fixed_birth_country for s in self.states])
            if not np.any(mask) or probabilities[mask].sum()==0:raise ValueError('Fixed birthplace outside supported source population')
            probabilities = normalise(probabilities*mask)
        return probabilities, fit

    def marginal_distribution(self, given, family, age, sex, county, fixed_birth_country):
        """Average missing context with population weights, never guess it from names."""
        if age is not None:self.context(age, sex or '1', county)
        if sex is not None and sex not in ('1','2'):raise ValueError('registered sex must be 1 or 2')
        counts = defaultdict(float)
        for (c,a,s), values in self.background.items():
            y = 100 if a.startswith('100') else int(a)
            if (age is None or y == age) and (sex is None or s == sex) and (county is None or c == county):
                counts[y,s] += float(values.sum())
        normalise(list(counts.values()))  # Reject empty/invalid context before fitting.
        p = np.zeros(len(self.states)); prior = p.copy(); contexts = []; error = 0.
        for (a,s), w in zip(sorted(counts), normalise([counts[k] for k in sorted(counts)])):
            conditional, fit = self.distribution(given,family,a,s,county)
            p += w*conditional; prior += w*fit['prior']
            error = max(error,fit['maximum_population_margin_error'])
            contexts.append({'age':a,'registered_sex':s,'weight':float(w),'fit_sha256':fit['fit_sha256']})
        if fixed_birth_country is not None:
            p = normalise(p*np.array([s[0]==fixed_birth_country for s in self.states]))
        context = {'age':age,'registered_sex':sex,'county':county,'reference_year':2025,
                   'missing_context_rule':'population_count_marginalization_without_name_inference',
                   'marginalized_contexts':contexts}
        fit = {'prior':normalise(prior),'context':context,'fit':{'maximum_marginal_error':error,
            'method':'population-weighted mixture of conditional fits'},
            'maximum_population_margin_error':error,'fit_sha256':digest(context)}
        return normalise(p),fit

    def state(self, index):
        b,m,f = self.states[index]
        def country(c):
            return {'code':c,'label':self.country_labels.get(c),'status':
                'unresolved_no_parent_joint' if c is None else 'source_unknown_country' if c==UNKNOWN else 'synthetic_model_assignment'}
        return {'person':country(b),'mother':country(m),'father':country(f),'background_code':str(self.kinds[index])}

    def summarize(self, probabilities):
        out = {role:defaultdict(float) for role in ('person','mother','father')}
        for state,p in zip(self.states,probabilities):
            for role,c in zip(out,state):out[role][c if c is not None else 'UNRESOLVED'] += float(p)
        return {r:dict(sorted(v.items(),key=lambda x:-x[1])) for r,v in out.items()}

    def query(self, given, family, age, sex, county=None, seed=0, fixed_birth_country=None):
        p,f = self.distribution(given,family,age,sex,county,fixed_birth_country)
        scope = digest({'given':given,'family':family,'context':f['context'],'seed':seed,'model':self.model_sha256,
                        'fixed_birth_country':fixed_birth_country})
        draw = random.Random(scope).random(); i = min(int(np.searchsorted(np.cumsum(p),draw)),len(p)-1)
        selected = self.state(i)
        return {'version':VERSION,'model_sha256':self.model_sha256,'context':f['context'],
            'name':{'given':self.describe('given',given),'family':self.describe('family',family)},
            'selected':selected,'selected_probability':float(p[i]),'prior_selected_probability':float(f['prior'][i]),
            'country_probabilities':self.summarize(p),'prior_country_probabilities':self.summarize(f['prior']),
            'top_states':[{'state':self.state(int(j)),'probability':float(p[j])} for j in np.argsort(p)[-12:][::-1]],
            'draw':draw,'seed':seed,'rng_scope':scope,'fit_sha256':f['fit_sha256'],
            'probabilities_sha256':hashlib.sha256(p.tobytes()).hexdigest(),
            'fixed_birth_country':fixed_birth_country,'numerical_fit':f['fit'],
            'maximum_population_margin_error':f['maximum_population_margin_error'],
            'source_ids':sorted(self.sources),
            'independently_calibrated':False,'assumptions':ASSUMPTIONS}

    def validate_receipt(self, receipt):
        """Replay every field; a copied or edited receipt cannot silently pass."""
        c,n = receipt['context'],receipt['name']
        expected = self.query(n['given']['original'],n['family']['original'],c['age'],
            c['registered_sex'],c['county'],receipt['seed'],receipt['fixed_birth_country'])
        if receipt != expected:raise ValueError('Family birthplace receipt failed deterministic reconstruction')

    def query_compact(self, given, family, age, sex, county=None, seed=0):
        """The identical draw with only downstream-required receipt fields.

        Population materialization stores values plus frozen shared evidence.
        Full posterior explanations are reconstructed with ``query`` on lookup;
        omitting them never changes the random stream or selected family state.
        """
        p, f = self.distribution(given, family, age, sex, county)
        scope = digest({'given': given, 'family': family, 'context': f['context'],
                        'seed': seed, 'model': self.model_sha256,
                        'fixed_birth_country': None})
        draw = random.Random(scope).random()
        i = min(int(np.searchsorted(np.cumsum(p), draw)), len(p)-1)
        own = {self.states[j][0]: float(p[j]) for j, _ in self._foreign_indices if p[j] > 0}
        own['SE'] = float(p[self.kinds != '08'].sum())
        return {'version': VERSION, 'receipt_mode': 'compact-population-v1',
                'model_sha256': self.model_sha256, 'context': f['context'],
                'selected': self.state(i), 'selected_probability': float(p[i]),
                'prior_selected_probability': float(f['prior'][i]),
                'country_probabilities': {'person': own}, 'draw': draw,
                'seed': seed, 'rng_scope': scope, 'fit_sha256': f['fit_sha256'],
                'fixed_birth_country': None, 'independently_calibrated': False}

    def sample_identity(self, age, sex, county, seed, index):
        fit = self.name_fit(sex,2025-age)['names']
        rng = random.Random(f'{VERSION}:names:{seed}:{index}')
        i = rng.choices(range(len(fit['p'])),weights=fit['p'])[0]
        given = rng.choices(list(fit['given_names'][i]),weights=list(fit['given_names'][i].values()))[0]
        j = rng.choices(range(len(fit['q'])),weights=fit['joint'][i]/fit['p'][i])[0]
        family = rng.choices(list(fit['family_names'][j]),weights=list(fit['family_names'][j].values()))[0]
        query = self.query_compact if self.compact_receipts else self.query
        receipt = query(given,family,age,sex,county,seed=f'{seed}:{index}')
        return given,family,receipt

    def sample_batch(self, size, age, sex, county=None, seed=0):
        """Equivalent factorized draw of actual names and countries, for population audits."""
        if isinstance(size,bool) or not isinstance(size,int) or size<0:raise ValueError('Invalid sample size')
        f = self.fit(age,sex,county); names = self.name_fit(sex,2025-age)['names']
        rng = np.random.default_rng(seed)
        pair = rng.choice(names['joint'].size,size=size,p=normalise(names['joint'].ravel()))
        gi,si = np.divmod(pair,len(names['q']))
        def draw_names(indices, groups):
            result = np.empty(size,dtype=object)
            for k in np.unique(indices):
                positions = np.flatnonzero(indices==k); table = groups[k]
                result[positions] = rng.choice(list(table),size=len(positions),p=normalise(list(table.values())))
            return result
        given = draw_names(gi,names['given_names']); family = draw_names(si,names['family_names'])
        latent = []
        for role,values in (('given',given),('family',family)):
            features = np.array([self.feature(role,n) for n in values]).reshape(size,len(self.labels))
            latent.append(np.minimum((rng.random(size)[:,None]>features.cumsum(1)).sum(1),len(self.labels)-1))
        ids = latent[0]*len(self.labels)+latent[1]; groups = np.empty(size,dtype=int)
        for k in np.unique(ids):
            positions = np.flatnonzero(ids==k)
            probabilities = f['conditional_groups'][k] if f['latent_name_mass'][k]>0 else f['target']
            groups[positions] = rng.choice(len(f['target']),size=len(positions),p=normalise(probabilities))
        states = np.empty(size,dtype=int)
        for k in np.unique(groups):
            positions = np.flatnonzero(groups==k); candidates = np.flatnonzero(self.group_ids==k)
            states[positions] = rng.choice(candidates,size=len(positions),p=normalise(f['prior'][candidates]))
        return {'given':given.tolist(),'family':family.tolist(),'state_indices':states,
                'given_group_indices':gi,'family_group_indices':si,'context':f['context']}


def main():
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--given');p.add_argument('--family')
    p.add_argument('--age',type=int);p.add_argument('--sex',choices=('1','2'))
    p.add_argument('--sample-size',type=int,help='Generate an experimental cohort at the early demographic boundary')
    p.add_argument('--county');p.add_argument('--seed',type=int,default=0)
    p.add_argument('--strength',type=float,default=1.);p.add_argument('--pair-association',type=float,default=0.)
    p.add_argument('--fixed-birth-country');p.add_argument('--output',type=Path);p.add_argument('--full-distribution',type=Path)
    a = p.parse_args();m = FamilyBirthplaceSampler(strength=a.strength,pair_association=a.pair_association)
    if a.sample_size is not None:
        if a.sample_size<0 or a.given or a.family or a.fixed_birth_country or a.full_distribution or a.age is not None or a.sex or a.county:
            p.error('--sample-size accepts only --seed, scenario parameters and --output')
        from grounded_population import PopulationSampler
        sampler = PopulationSampler()
        q = {'model':m.metadata(),'records':[sampler.sample_one(a.seed,i,identity_sampler=m) for i in range(a.sample_size)]}
    else:
        if not a.given or not a.family:p.error('Supply --given and --family, or --sample-size')
        q = m.query(a.given,a.family,a.age,a.sex,a.county,a.seed,a.fixed_birth_country)
    s = json.dumps(q,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
    if a.output:a.output.parent.mkdir(exist_ok=True,parents=True);a.output.write_text(s)
    else:print(s)
    if a.full_distribution:
        probabilities,fit = m.distribution(a.given,a.family,a.age,a.sex,a.county,a.fixed_birth_country)
        a.full_distribution.parent.mkdir(exist_ok=True,parents=True)
        a.full_distribution.write_text(json.dumps({'model':m.metadata(),'context':fit['context'],
            'states':[m.state(i) for i in range(len(m.states))],
            'prior':fit['prior'].tolist(),'probabilities':probabilities.tolist(),
            'name_features':{'given':m.feature('given',a.given).tolist(),'family':m.feature('family',a.family).tolist()},
            'labels':m.labels,'state_profile_groups':m.group_ids.tolist(),'group_profiles':m.group_profiles.tolist(),
            'latent_name_mass':fit['latent_name_mass'].tolist() if 'latent_name_mass' in fit else None,
            'active_latent_rows':fit['active_latent_rows'].tolist() if 'active_latent_rows' in fit else None,
            'compatibility_scores':fit['compatibility_scores'].tolist() if 'compatibility_scores' in fit else None,
            'conditional_groups':fit['conditional_groups'].tolist() if 'conditional_groups' in fit else None},
            ensure_ascii=False,allow_nan=False)+'\n')


if __name__ == '__main__':main()
