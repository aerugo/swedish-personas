"""Research-only derived elapsed-time hints beside established timeline events.

Original facts, text, selections and scores are untouched. Whole ages establish
approximate differences, never dates or an exact elapsed duration. No parsing of
free text, kinship inference, source repair or extra model call is performed.
"""
import copy
import hashlib
import json

VERSION = 'timeline-elapsed-view-0.1'
KEY = 'tidsavstand_fran_nu'


def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,
        separators=(',', ':'),allow_nan=False).encode()).hexdigest()


def build(payload):
    result=copy.deepcopy(payload)
    given=result.get('givna_forhallanden', {})
    age=given.get('base', {}).get('age')
    timeline=given.get('liv', {}).get('timeline')
    if type(age) is not int or age < 0 or not isinstance(timeline, list):
        raise ValueError('Timeline view requires a nonnegative whole current age and explicit timeline')
    changes=[]
    for index,event in enumerate(timeline):
        if not isinstance(event,dict) or KEY in event:
            raise ValueError('Timeline event malformed or already annotated')
        at=event.get('age')
        if type(at) is not int or not 0 <= at <= age:
            raise ValueError('Timeline event age must be a whole past/current age')
        if not isinstance(event.get('event'),str) or not event['event'].strip():
            raise ValueError('Timeline event text missing')
        elapsed=age-at
        hint={'ungefar_ar_sedan':elapsed,
              'precision':'Ungefärlig skillnad mellan hela åldrar; födelsedagar och datum är okända. Inte ett exakt kalenderår eller datum.',
              'status':'Beräknad tidsrelation till den befintliga händelsen. Ingen ny livshändelse eller uppgift som måste nämnas.'}
        event[KEY]=hint
        changes.append({'timeline_index':index,'current_age':age,'event_age':at,
                        'event_sha256':digest(payload['givna_forhallanden']['liv']['timeline'][index]),
                        'added':copy.deepcopy(hint)})
    ledger={'version':VERSION,'original_sha256':digest(payload),'view_sha256':digest(result),'changes':changes,
            'scope':'Age arithmetic only; does not resolve inconsistent free-text residence, family or employment histories.'}
    return result,ledger


def restore(view, ledger):
    if ledger.get('version') != VERSION or digest(view) != ledger.get('view_sha256'):
        raise ValueError('Timeline view version or digest differs')
    original=copy.deepcopy(view)
    for event in original['givna_forhallanden']['liv']['timeline']:
        event.pop(KEY)
    reconstructed,expected=build(original)
    if reconstructed != view or expected != ledger:
        raise ValueError('Timeline arithmetic or original-payload binding changed')
    return original
