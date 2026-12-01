"""Lossless name records and source-bounded, overlapping evidence decisions.

No script, spelling, country or model score is converted to personal ethnicity.
This dependency-free runtime accepts unseen Unicode text without admitting it
into the source vocabulary. Training candidates remain outside active policy.
"""
import csv
import hashlib
import json
import math
import unicodedata
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = 'research/rich_personas/naming/evidence_v2'
FILES = (DIRECTORY+'/policy.json', DIRECTORY+'/reviewed_evidence.json')
GEOGRAPHY = ('data/scb/surname_landsdel_2021.csv', 'data/scb/newborn_names_kommun_2020_2022.csv')
ROLES = {'given', 'family', 'patronymic', 'matronymic', 'other', 'unknown'}


def key(text):
    if not isinstance(text, str):
        raise TypeError('A name must be Unicode text')
    return unicodedata.normalize('NFC', text).casefold()


def stable_id(role, text):
    return hashlib.sha256((role+'\0'+text).encode('utf-8', errors='surrogatepass')).hexdigest()[:24]


def name_record(text, components=None):
    """Keep raw text and explicit component sequence; never guess roles/order."""
    key(text)
    if components is None:
        components = [{'text':text, 'role':'unknown'}]
    result = []
    for component in components:
        original, role = component['text'], component.get('role', 'unknown')
        if role not in ROLES: raise ValueError('Unknown component role: '+str(role))
        result.append({'original':original, 'normalized':key(original), 'role':role,
                       'position':len(result), 'id':stable_id(role,original)})
    return {'original':text, 'normalized':key(text), 'components':result,
            'order':'as_supplied', 'normalization':'NFC + casefold; originals retained; no transliteration',
            'empty':not text.strip()}


def split_key(text):
    """Conservative split grouping only, NEVER matching or transliteration."""
    stripped = ''.join(c for c in unicodedata.normalize('NFKD', text).casefold()
                       if unicodedata.category(c)[0] in ('L','N'))
    return stripped or key(text)


def grouped_splits(records, links=(), seed='name-evidence-split-1'):
    """Connected variants/related records cannot cross train/calibration/test."""
    parent = {}
    def find(x):
        parent.setdefault(x,x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    def union(a,b):
        a,b = find(a),find(b)
        if a != b: parent[max(a,b)] = min(a,b)
    ids = {r['id']:r for r in records}; collisions = {}
    for r in records:
        find(r['id']); k = split_key(r['original'])
        if k in collisions: union(r['id'],collisions[k])
        collisions[k] = r['id']
    for a,b in links:
        if a in ids and b in ids: union(a,b)
    groups = defaultdict(list)
    for ident in ids: groups[find(ident)].append(ident)
    answer = {}
    for members in groups.values():
        group = hashlib.sha256(('\n'.join(sorted(members))).encode()).hexdigest()
        u = int(hashlib.sha256((seed+group).encode()).hexdigest()[:12],16)/16**12
        split = 'train' if u < .7 else 'calibration' if u < .85 else 'test'
        for ident in members: answer[ident] = {'group':group,'split':split}
    return answer


def _rows(path):
    with path.open(encoding='utf-8',newline='') as f: return list(csv.DictReader(f))


class EvidenceInventory:
    def __init__(self, base_model, evidence=None, policy=None, geography=True):
        self.base = base_model; self.root = base_model.root
        self.policy = policy if policy is not None else json.loads((self.root/FILES[0]).read_text())
        self.evidence = evidence if evidence is not None else json.loads((self.root/FILES[1]).read_text())
        self._validate_evidence()
        self.observations = defaultdict(list); self.associations = defaultdict(list); self.variants = defaultdict(list)
        for sex,names in base_model.stock.items():
            for name,count in names.items():
                self._observe('given',name,'given_names_2020',{'count':count,'registered_sex_code':sex},'2020','Sweden')
        for name,count in base_model.surnames.items():
            self._observe('family',name,'surnames_2020',{'count':count},'2020','Sweden')
        for (sex,name),age in base_model.mean.items():
            self._observe('given',name,'given_names_mean_age_2020',{'mean_age':age,'registered_sex_code':sex},'2020','Sweden')
        for (sex,year),names in base_model.cohort.items():
            for name,count in names.items():
                self._observe('given',name,'given_names_top100_by_birth_year',{'count':count,'registered_sex_code':sex,'birth_year':year},str(year),'Sweden')
        if geography:
            for row in _rows(self.root/GEOGRAPHY[0]):
                self._observe('family',row['name'],'surname_landsdel_2021',row,'2021','Swedish regions')
            for row in _rows(self.root/GEOGRAPHY[1]):
                self._observe('given',row['name'],'newborn_names_kommun_2020_2022',row,row['year'],row['region'])
        for a in self.evidence['associations']: self.associations[a['role'],key(a['name'])].append(a)
        for v in self.evidence['variants']:
            for text in (v['a'],v['b']): self.variants[v['role'],key(text)].append(v)
        self.vocabulary = {}
        for role,names in [('given',set().union(*(set(d) for d in self.base.stock.values()))),('family',set(self.base.surnames))]:
            for text in sorted(names): self.vocabulary[role,text] = stable_id(role,text)

    def _validate_evidence(self):
        e=self.evidence
        if e.get('version') != 'name-evidence-1.0': raise ValueError('Unsupported evidence format')
        for source in e['sources'].values():
            for required in ('url','population','period','coverage','observation_type','review_status'):
                if not source.get(required): raise ValueError('Missing source metadata: '+required)
        for kind in ('associations','variants','pairs','independent_evaluation'):
            for item in e[kind]:
                if item.get('source_id') not in e['sources']: raise ValueError('Unregistered evidence source')
                if kind in ('associations','independent_evaluation'):
                    if item.get('role') not in ROLES: raise ValueError('Invalid evidence role')
                    memberships=item.get('memberships',{})
                    if not memberships or any(not math.isfinite(v) or v<0 for v in memberships.values()) or sum(memberships.values())<=0:
                        raise ValueError('Invalid overlapping memberships')
                    if any(g not in self.base.groups or g in ('INT','UNKNOWN') for g in memberships):
                        raise ValueError('Unknown or unresolved tradition is not a reviewed label')
                if kind=='variants' and item.get('relation') not in ('documented_spelling_variant','documented_transliteration','related_record'):
                    raise ValueError('Variant link requires an explicit documented relation')
                if kind=='pairs' and (type(item.get('count')) is not int or item['count']<1):
                    raise ValueError('Observed pair counts must be positive integers')
        for k in ('provisional_label_influence','suffix_heuristic_influence','reviewed_association_influence'):
            if not 0<=self.policy[k]<=1: raise ValueError('Invalid influence weight')
        if self.policy.get('encoder_predictions_enabled_for_pairing'):
            raise ValueError('Encoder promotion requires a separately validated calibration artifact; disabled here')

    def _observe(self,role,name,source,value,period,population):
        self.observations[role,key(name)].append({'source_id':source,'population':population,'period':period,
            'observation':value,'meaning':'name frequency/age/geography, not ethnicity',
            'coverage':'historical cached publication subset; source thresholds and regional coverage apply'})

    def decision(self,text,role='unknown'):
        if role not in ROLES: raise ValueError('Unknown role')
        k=(role,key(text)); known=(role,text) in self.vocabulary
        memberships={}; status='unresolved'; influence=0.; evidence_ids=[]; notes=[]
        active=[]
        for a in self.associations[k]:
            source=self.evidence['sources'][a['source_id']]
            if source['review_status']=='independently_reviewed' and source['observation_type']=='naming_tradition_association':
                active.append(a); evidence_ids.append(a['source_id'])
            else: notes.append('Association source is not independently reviewed naming-tradition evidence')
        if active:
            for a in active:
                z=sum(a['memberships'].values())
                for g,v in a['memberships'].items(): memberships[g]=memberships.get(g,0)+v/z/len(active)
            status='reviewed_overlapping_associations'; influence=self.policy['reviewed_association_influence']
        elif role in ('given','family'):
            family,basis=self.base.label('G' if role=='given' else 'S',text)
            if family not in ('UNKNOWN','INT'):
                memberships={family:1.};status='provisional_association'
                influence=self.policy['suffix_heuristic_influence'] if basis=='declared_suffix_heuristic' else self.policy['provisional_label_influence']
                evidence_ids=[basis]
            elif family=='INT': status='broad_or_shared'; notes.append('Shared provisional category; no specific tradition established')
        return {'record':name_record(text,[{'text':text,'role':role}]),'generation_eligible':known,
                'status':status,'memberships':memberships,'membership_meaning':'association weights, not calibrated probabilities',
                'confidence':None,'calibration_status':'independent_validation_unavailable',
                'pairing_influence':influence,'influence_meaning':'declared sensitivity weight, not accuracy',
                'evidence_ids':evidence_ids,'observations':self.observations.get(k,[]),
                'association_evidence':self.associations.get(k,[]),'documented_variants':self.variants.get(k,[]),
                'prediction':None,'fallback':'exact_contextual_baseline' if influence==0 else 'soft_association_then_baseline',
                'notes':notes,'personal_ethnicity':None}

    def inventory_records(self):
        for (role,text),ident in self.vocabulary.items():
            yield {'id':ident,'original':text,'role':role,**self.decision(text,role)}


class PairEvidenceModel:
    """Separate conditional-count estimator; absent pairs retain prior support."""
    def __init__(self,inventory):
        self.inventory=inventory;self.counts=defaultdict(lambda:defaultdict(float));self.sources=defaultdict(set)
        self.excluded=[]
        for item in inventory.evidence['pairs']:
            source=inventory.evidence['sources'][item['source_id']]
            if (source['review_status']!='independently_reviewed' or source['observation_type']!='observed_full_name_pair_counts'
                    or source['population']!=inventory.policy['pair_source_population']):
                self.excluded.append(item);continue
            self.counts[key(item['given'])][key(item['family'])]+=item['count']
            self.sources[key(item['given'])].add(item['source_id'])
        self.prior=float(inventory.policy['pair_prior_strength'])
        if not math.isfinite(self.prior) or self.prior<=0:raise ValueError('Positive pair prior required')

    def conditional(self,given,surname_baseline):
        if not surname_baseline or any(v<=0 or not math.isfinite(v) for v in surname_baseline.values()):
            raise ValueError('Pair smoothing needs positive finite baseline support')
        z=sum(surname_baseline.values());baseline={s:v/z for s,v in surname_baseline.items()}
        counts=self.counts.get(key(given),{});normalized_mass=defaultdict(float)
        for s,p in baseline.items(): normalized_mass[key(s)]+=p
        observed={s:counts.get(key(s),0.)*p/normalized_mass[key(s)] for s,p in baseline.items()}
        n=sum(observed.values())
        return {'probabilities':{s:(observed[s]+self.prior*p)/(n+self.prior) for s,p in baseline.items()},
                'observations_in_vocabulary':n,'influence':n/(n+self.prior),'source_ids':sorted(self.sources.get(key(given),[])),
                'trained':bool(n),'method':'Dirichlet posterior conditional counts; baseline prior',
                'absent_pair_is_incompatible':False}
