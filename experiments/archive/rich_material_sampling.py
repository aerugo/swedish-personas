"""Experimental compact fiction sampling; no statistical assignment or production hook."""
import copy
import hashlib
import json
import math
import random

from rich_context import project_components
from rich_pipeline import base_context

VERSION = 'compact-fiction-sampling-0.1'
ARMS = ('direct', 'plain_set', 'weighted_set')
LIMITS = {'direct': 600, 'plain_set': 1400, 'weighted_set': 1400}
SYSTEM = '''Du tar fram berättarstoff för ett rikt porträtt av en fiktiv person i Sverige.
Skriv en sammanhängande bit nytt livsmaterial i tredje person, omkring 80–120 ord.
Det ska gå att berätta något om just denna person med hjälp av materialet.
Välj själv vad i det befintliga livet du utvecklar. Du behöver inte sammanfatta
hela personen eller redovisa underlagets egenskaper. Skriv på naturlig svenska.

Grunduppgifter, statistiska mått, familj, tidslinje och fast arbete gäller.
Källornas frekvenser är inte mängder, intressen är inte automatiskt färdigheter
och personlighetspoäng bestämmer inte en enskild handling. Livsramens namn och
relationer är etablerad fiktion; gör inte om dem till statistisk evidens.
Du får fylla i vanliga förenliga detaljer som gör livet konkret: hur något går
till, vad någon väljer, minns, säger eller reagerar på. Du behöver inte använda
alla dessa möjligheter. Lägg inte till diagnoser, lagföringar, inkomster,
familjemedlemmar, identiteter eller andra nya statistiska tilldelningar.
Du behöver inte uppfinna en konflikt, lösning, livsläxa eller en särskild känsla.

Uppgiften anger om ett eller flera alternativ behövs. Varje alternativ är en
separat möjlighet till samma persons liv, inte delar som ska kombineras.
Vanliga möjligheter får finnas kvar; alternativen behöver inte vara motsatser
eller ovanliga. Om vikter efterfrågas är de dina relativa bedömningar av dessa
fiktiva möjligheter, inte befolkningsstatistik. Ange då ett positivt tal högst 1
per alternativ. Förklara inte vikterna och lägg inte till någon bedömning.
Svara endast med JSON enligt den angivna formen.'''


def payload(profile, arm):
    if arm not in ARMS: raise ValueError('Unknown material condition')
    base = profile['base']
    count = 1 if arm == 'direct' else 3
    item = {'text': 'sammanhängande fiktivt livsmaterial'}
    if arm == 'weighted_set': item['vikt'] = 0.5
    return {
        'person': base_context(base, precise=True),
        'statistiska_ramar': project_components(profile['selected_components'],
            base['grounded_dossier']['population_reference_year'], precise=True, scope_clarifications=True),
        'etablerad_livsram': {k: copy.deepcopy(v) for k,v in profile['life_record'].items() if k != 'details'},
        'etablerat_arbete': copy.deepcopy(profile['established_work']),
        'uppgift': {'antal_alternativ': count,
            'vikter': 'relativa modellbedömningar av fiktiva möjligheter' if arm == 'weighted_set' else 'inga vikter',
            'svarsform': {'alternativ': [item]},
            'formatnot': 'Listan ska ha exakt angivet antal alternativ. Exempelvärdena visar bara formatet.'},
    }


def validate(raw, arm):
    if arm not in ARMS: raise ValueError('Unknown material condition')
    if not isinstance(raw,dict) or set(raw) != {'alternativ'} or not isinstance(raw['alternativ'],list):
        return ['Expected exactly an alternativ array']
    expected = 1 if arm == 'direct' else 3
    if len(raw['alternativ']) != expected: return ['Wrong number of alternatives']
    texts=[]
    for item in raw['alternativ']:
        keys = {'text','vikt'} if arm == 'weighted_set' else {'text'}
        if not isinstance(item,dict) or set(item) != keys: return ['Wrong alternative schema']
        text=item['text']
        if not isinstance(text,str) or not 50 <= len(text.split()) <= 180:
            return ['Alternative outside generous 50–180 word range']
        texts.append(text.strip())
        if arm == 'weighted_set':
            w=item['vikt']
            if isinstance(w,bool) or not isinstance(w,(int,float)) or not math.isfinite(w) or not 0 < w <= 1:
                return ['Each weight must be finite, positive and at most one']
    if len(set(texts)) != len(texts): return ['Exact duplicate alternatives']
    return []


def select(raw, arm, person_id, seed):
    errors=validate(raw,arm)
    if errors: raise ValueError('; '.join(errors))
    candidates=raw['alternativ']
    weights=[c['vikt'] if arm=='weighted_set' else 1.0 for c in candidates]
    total=math.fsum(weights); probabilities=[w/total for w in weights]
    # Common uniform draw across the set conditions; only the weights change its mapping.
    scope=json.dumps([VERSION,person_id,seed,'selection'],ensure_ascii=False,separators=(',',':'))
    draw=random.Random(int(hashlib.sha256(scope.encode()).hexdigest(),16)).random()
    cumulative=0.; index=len(candidates)-1
    for i,p in enumerate(probabilities):
        cumulative+=p
        if draw < cumulative:
            index=i; break
    return {'version':VERSION,'id':person_id,'arm':arm,'seed':seed,'draw':draw,
        'raw_weights':weights,'selection_probabilities':probabilities,'selected_index':index,
        'selected_text':candidates[index]['text'],
        'origin':'fictional_elaboration','weight_origin':'model_prior_relative_fiction_weights' if arm=='weighted_set' else 'uniform_design_weights',
        'population_calibrated':False,'source_result_sha256':hashlib.sha256(json.dumps(raw,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()}
