"""Research-only four-plus-seven final writer; production routing is unchanged."""
import copy
import json

from rich_styleguide import SYSTEM
from rich_writer_interface import FIELD_MAP, LIST_MAP, validate_writer_output

VERSION = 'staged-final-writer-0.1'
FIRST = ('Bakgrund och sammanhang', 'Kunskaper och färdigheter', 'Intressen', 'Planer och ambitioner')
SECOND = ('Arbetsliv och vardag', 'Rörelse och idrott', 'Konst och kultur',
          'Resor och utflykter', 'Mat och måltider', 'Hälsa och omsorg', 'Porträtt')
PREVIOUS = 'redan_skrivna_falt'
PRINCIPLES = SYSTEM.split('\nUTDATA\n')[0]


def system_for(stage):
    if stage not in ('attributes', 'portraits'):
        raise ValueError('Unknown final-writing stage')
    labels = FIRST if stage == 'attributes' else SECOND
    schema = {'texter': {label: 'text' for label in labels}}
    if stage == 'attributes':
        schema.update(kunskaper=['konkret färdighet'], intressen=['konkret intresse'])
        instruction = '''Porträttet skrivs i två delar, tillsammans elva textfält. Denna första
del ska leverera de fyra fälten i schemat och de två listorna som färdig text.
De sju övriga fälten skrivs i nästa del. Omfånget 600–850 ord gäller båda delarna
tillsammans, inte denna del ensam. Alla prioriterade uppgifter behöver inte
behandlas här; de ska få plats någonstans i det samlade porträttet.
Listorna ska vara icke-tomma och innehålla konkreta kunskaper och intressen
som framgår av dessa texter.'''
    else:
        instruction = '''Porträttets fyra första fält och två listor finns i redan_skrivna_falt.
De är färdig text som ingår i samma porträtt. Skriv nu de sju återstående fälten
i schemat. Utveckla personens liv med nya detaljer som passar ihop med det
redan skrivna. Samma uppgift behöver inte presenteras på nytt. De statistiska
ramarna och fasta förhållandena gäller också om en tidigare formulering är oklar.
Omfånget 600–850 ord gäller hela porträttet, inklusive de fyra tidigare fälten.
Skriv inte om tidigare fält eller listor.'''
    return PRINCIPLES + '\nUTDATA FÖR DENNA DEL\n' + instruction + '''
Svara endast med giltig JSON enligt schemat. Varje textfält ska ha minst åtta
ord; det är en formatgräns, inte ett längdmål. Skriv ingen extra plan, analys,
bedömning eller sammanfattning.
''' + json.dumps(schema, ensure_ascii=False)


def validate_part(raw, stage):
    if stage not in ('attributes', 'portraits'):
        raise ValueError('Unknown final-writing stage')
    labels = FIRST if stage == 'attributes' else SECOND
    keys = {'texter', *LIST_MAP} if stage == 'attributes' else {'texter'}
    if not isinstance(raw, dict):
        return ['Expected a staged writer object']
    errors = []
    if set(raw) != keys:
        errors.append('Unexpected top-level keys for ' + stage)
    texts = raw.get('texter')
    if not isinstance(texts, dict) or set(texts) != set(labels):
        errors.append('Incorrect field set for ' + stage)
    if isinstance(texts, dict):
        for label in labels:
            value = texts.get(label)
            if not isinstance(value, str) or len(value.split()) < 8:
                errors.append('Empty or skeletal field: ' + label)
    if stage == 'attributes':
        for key in LIST_MAP:
            items = raw.get(key)
            if not isinstance(items, list) or not items or not all(isinstance(x, str) and x.strip() for x in items):
                errors.append('Missing concrete list: ' + key)
    return errors


def next_payload(original, first):
    errors = validate_part(first, 'attributes')
    if errors:
        raise ValueError('; '.join(errors))
    if PREVIOUS in original:
        raise ValueError('Existing staged prose cannot be overwritten')
    return {**copy.deepcopy(original), PREVIOUS: copy.deepcopy(first)}


def combine(first, second):
    errors = validate_part(first, 'attributes') + validate_part(second, 'portraits')
    if errors:
        raise ValueError('; '.join(errors))
    merged = {**copy.deepcopy(first), 'texter': {**first['texter'], **second['texter']}}
    if set(FIRST) & set(SECOND) or set(FIRST + SECOND) != set(FIELD_MAP):
        raise ValueError('Staged fields do not partition the public contract')
    errors = validate_writer_output(merged)
    if errors:
        raise ValueError('; '.join(errors))
    return merged
