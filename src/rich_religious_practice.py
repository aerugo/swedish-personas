"""Optional three-state Swedish attendance model, with one derived threshold.

The complete 2025 partition replaces the earlier monthly-only source in recipe
0.30. It is not a denominator-free refinement of the old 8% estimate. No faith,
ethnicity, personality, denomination, motive or lifelong practice is inferred.
"""
import copy
import hashlib
import json
import math
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = 'swedish-religious-attendance-0.1'
EVIDENCE = 'research/rich_personas/identity/religious_attendance_2025.json'
FREQUENCY = 'religious_service_attendance_frequency'
THRESHOLD = 'monthly_religious_attendance'
STATES = ('at_least_monthly', 'some_but_less_than_monthly', 'none_in_year')
LABELS = dict(zip(STATES, (
    'besökt gudstjänst eller religiöst möte minst varje månad under referensperioden',
    'besökt gudstjänst eller religiöst möte någon gång, men mer sällan än varje månad, under referensperioden',
    'inte besökt gudstjänst eller religiöst möte under referensperioden')))
THRESHOLD_LABELS = {'yes': LABELS[STATES[0]],
                    'not_reported_yes': 'inte besökt gudstjänst eller religiöst möte minst varje månad under referensperioden; se den separat samplade frekvensen'}


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def scope(seed, ident): return 'rich-religious-practice:' + str(seed) + ':' + ident


def threshold(value):
    if value not in STATES: raise ValueError('Unsupported attendance frequency')
    return 'yes' if value == STATES[0] else 'not_reported_yes'


class AttendanceModel:
    def __init__(self, root=ROOT):
        self.root = Path(root)
        self.evidence = json.loads((self.root/EVIDENCE).read_text())
        if self.evidence['version'] != VERSION: raise ValueError('Unsupported attendance evidence')
        source = self.evidence['source']
        self.sources = {source['id']: copy.deepcopy(source)}
        self.input_hashes = {EVIDENCE: sha(self.root/EVIDENCE)}
        for item in self.evidence['files']:
            if sha(self.root/item['path']) != item['sha256']: raise ValueError('Attendance source hash mismatch')
            self.input_hashes[item['path']] = item['sha256']
        weights = self.evidence['attendance']['percent']
        if set(weights) != set(STATES) or any(type(v) not in (int,float) or not math.isfinite(v) or v < 0 for v in weights.values()):
            raise ValueError('Invalid attendance probabilities')
        if sum(weights.values()) != 100: raise ValueError('Do not silently normalize the source partition')
        self.probabilities = {k:weights[k]/100 for k in STATES}

    def metadata(self):
        return {'version':VERSION, 'source_ids':list(self.sources), 'components':[FREQUENCY,THRESHOLD],
            'rng_scope':'rich-religious-practice:{seed}:{persona_uuid}',
            'source_change':copy.deepcopy(self.evidence['source_change']),
            'method':'One three-state draw; monthly indicator is a deterministic projection, never a second draw.',
            'limits':copy.deepcopy(self.evidence['limitations'])}

    def sample(self, base, rng):
        age = base.get('age')
        if type(age) is not int or age < 0: raise ValueError('Known nonnegative integer age required')
        if age < 16: return []
        u = rng.random()
        if type(u) not in (int,float) or not math.isfinite(u) or not 0 <= u < 1: raise ValueError('Invalid RNG draw')
        cumulative = 0
        for value, p in self.probabilities.items():
            cumulative += p
            if u < cumulative: break
        source_id = self.evidence['source']['id']
        frequency = {'id':FREQUENCY, 'label_sv':'Besök av gudstjänst eller religiöst möte',
            'value':value, 'value_sv':LABELS[value], 'value_labels':dict(LABELS),
            'origin':'empirical_assignment', 'source_ids':[source_id], 'unit':'person',
            'domain':'religion', 'reference_period':'past 12 months', 'reference_year':2025,
            'eligible_population':{'minimum_age':16,'maximum_age':None},
            'distribution':{'kind':'categorical', 'probabilities':dict(self.probabilities),
                'raw_percent':copy.deepcopy(self.evidence['attendance']['percent']),
                'conditioning':{},'source_locator':{'pdf_page_1based':3,'printed_page':357,'figure':1}},
            'draw':u, 'editable':True, 'notes':copy.deepcopy(self.evidence['limitations']),
            'narrative_policy':'Ingen obligatorisk religionspassage. Enstaka deltagande får utvecklas som förenlig vardagsfiktion; inget eget samfund, gudstro, motiv eller veckoschema följer. Ett års uteblivna besök ska vanligen vara tyst underlag, inte en negativ biomening.'}
        parent = {'id':THRESHOLD, 'label_sv':'Besökt gudstjänst eller religiöst möte minst varje månad',
            'value':threshold(value),'value_sv':THRESHOLD_LABELS[threshold(value)],
            'value_labels':dict(THRESHOLD_LABELS), 'origin':'derived','source_ids':[source_id],
            'unit':'person','domain':'religion','reference_period':'past 12 months','reference_year':2025,
            'distribution':{'kind':'derived_threshold', 'probabilities':{'yes':self.probabilities[STATES[0]],
                'not_reported_yes':1-self.probabilities[STATES[0]]}}, 'editable':False,
            'derivation':{'version':VERSION,'component_id':FREQUENCY,'input_value':value},
            'notes':['Derived from the same frequency draw. No independent monthly assignment.',
                     'not_reported_yes is a legacy key; here it means below monthly among respondents, with the exact frequency recorded separately.'],
            'narrative_policy':'Samma uppgift som frekvenskomponenten, inte ytterligare en egenskap eller passage.'}
        return [frequency,parent]

    def enrich(self, bundle, base, seed, ident, *, copy_components=True):
        result = copy.deepcopy(bundle) if copy_components else bundle
        if any(x['id']==FREQUENCY for x in result['assignments']): raise ValueError('Attendance already enriched')
        previous = [x for x in result['assignments'] if x['id']==THRESHOLD]
        if len(previous)>1: raise ValueError('Duplicate monthly component')
        added = self.sample(base, random.Random(scope(seed,ident)))
        if added:
            result['assignments']=[x for x in result['assignments'] if x['id']!=THRESHOLD]+added
        elif previous:
            raise ValueError('Under-16 record unexpectedly carries an adult attendance measure')
        result['religious_practice_receipt']={'version':VERSION,'rng_scope':scope(seed,ident),
            'status':'sampled' if added else 'outside_source_age_scope',
            'superseded_assignment':previous[0] if previous else None,
            'source_change':copy.deepcopy(self.evidence['source_change'])}
        return result


def synchronize_threshold(assignments):
    """Propagate an authorized editor change through this exact dependency only."""
    by_id={x['id']:x for x in assignments}
    if FREQUENCY not in by_id: return assignments
    child,parent=by_id[FREQUENCY],by_id.get(THRESHOLD)
    if not parent or parent.get('derivation',{}).get('version')!=VERSION:
        raise ValueError('Frequency requires its derived monthly indicator')
    expected=threshold(child['value'])
    if parent['derivation']['input_value']!=child['value']:
        if child.get('origin')!='model_plausibility_edit': raise ValueError('Unlogged attendance change')
        parent['source_assigned_value']=parent.get('source_assigned_value',parent['value'])
        parent.update(value=expected,value_sv=THRESHOLD_LABELS[expected],origin='derived',
            derivation={'version':VERSION,'component_id':FREQUENCY,'input_value':child['value'],
                        'model_edit':copy.deepcopy(child['edit'])})
    return assignments


def constraints(assignments):
    by_id={x['id']:x for x in assignments}
    if FREQUENCY not in by_id: return []
    child,parent=by_id[FREQUENCY],by_id.get(THRESHOLD)
    if child.get('value') not in STATES: return ['Unknown religious attendance frequency']
    if not parent or parent.get('value')!=threshold(child['value']):
        return ['Religious attendance frequency and monthly threshold disagree']
    if parent.get('derivation',{}).get('input_value')!=child['value']:
        return ['Attendance threshold has stale derivation inputs']
    return []


def validate_row(row, profile, model):
    expected=model.sample(row['base'],random.Random(scope(row['seed'],row['id'])))
    actual=[x for x in row['components']['assignments'] if x['id'] in (FREQUENCY,THRESHOLD)]
    if actual!=expected: raise ValueError('Attendance draw differs from frozen source/seed')
    if profile.get('religious_practice_receipt')!=row['components'].get('religious_practice_receipt'):
        raise ValueError('Attendance profile receipt differs from sampled row')
    if constraints(profile['selected_components']): raise ValueError('Edited attendance block is inconsistent')
