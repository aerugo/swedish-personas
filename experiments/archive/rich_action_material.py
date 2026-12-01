"""Experimental action-sequence material, compiled into the existing life notes.

This changes the life call's output representation, not its statistical inputs.
The compiler preserves every supplied sentence/step and its order. It does not
judge whether a described action occurred, matches an aspect, or is good prose.
"""
import copy

from experiments.archive.rich_life_account import _COMMON_SYSTEM, assemble_life, validate_result
from rich_material_references import INSTRUCTION, digest, normalize_references

VERSION = 'action-sequence-life-material-0.1'
METHOD = '''Bygg ett förråd av berättelsestoff. Utgå från den faktiska familjen,
historien och de tilldelade förutsättningarna, men låt materialet innehålla sådant
som bara den här fiktiva personen gör. Du får använda din vardagskunskap och
hitta på förenliga människor, samtal, preferenser, tillvägagångssätt och små
reaktioner. Betydande nya tilldelningar redovisas separat enligt reglerna nedan.

Arbeta i två valfria former. sequence är ett sammanhängande förlopp: vem gör vad,
och vad gör samma eller någon annan person sedan? Skriv ett eget led för varje
handling eller yttrande. actor är subjektet och action fortsätter direkt med ett
svenskt verb i presens eller preteritum. Tillsammans ska de bli en vanlig mening.
Använd kända namn när de finns; nya vänner och kollegor kan få fiktiva namn.
Alla aktörer behöver inte tala och förloppet behöver inte innehålla en konflikt,
vändpunkt eller upplösning. En ensam aktivitet fungerar också. Ingen förklaring
av vad förloppet symboliserar eller bevisar om personen behövs.

note är en fristående uppgift, preferens, erfarenhet eller historisk omständighet
som inte behöver ett förlopp. Välj formen efter innehållet. En viktig historisk
uppgift får stå kort; en vanlig handling kan få mer plats. Några förlopp kan
utveckla samma relation, andra kan vara fristående. Fördela inte materialet efter
enkätens ordning eller jämnt mellan elva ämnen. Valda ovanliga tilldelningar och
betydelsefull historia ska finnas kvar utan att allt annat förklaras av dem.

Ge den senare skribenten mer användbart stoff än en sluttext rymmer. Omkring
600–1000 ord totalt är en riktning när det finns stoff, inte en kvot. Antalet
förlopp och fristående uppgifter får variera fritt. Upprepade ämnen, dekor och
allmänna omdömen ersätter inte innehåll. Ingen särskild vardagsaktivitet, känsla,
svårighet, framgång eller aspekt måste visas. Skriv inga färdiga elva textfält.

Varje materialpost har id, kind, anchor_ids, origin och significance
(central, supporting eller incidental), samt valfritt entrypoint_candidate.
sequence har steps:[{actor,action}] och origin fictional_elaboration. note har
text och origin fictional_elaboration eller derived; derived får bara användas
när hela uppgiften följer av de angivna underlagen. En länk till en person eller
komponent gör inte ett påhitt till en uppmätt observation. anchor_ids får länka
andra material-id men inte posten själv. entrypoint_candidate:true får markera
en naturlig ingång till Bakgrund och sammanhang, inte ett krav på vad som ska ske.

Svara med exakt två toppnycklar:
{"material":[{"id":"d01","kind":"sequence","steps":[{"actor":"subjekt","action":"verb och resten av meningen"}],"anchor_ids":[],"origin":"fictional_elaboration","significance":"supporting","entrypoint_candidate":false},{"id":"d02","kind":"note","text":"fristående uppgift","anchor_ids":[],"origin":"fictional_elaboration","significance":"supporting"}],"major_attribute_additions":[]}
major_attribute_additions följer samma regler för nya betydande antaganden:
{attribute,value,origin:"model_prior_assignment",component_ids:[],reason}.
Ändra inte fixed_core. Skriv inget utanför JSON-objektet.'''


def system():
    return _COMMON_SYSTEM + '\n\n' + METHOD + '\n\n' + INSTRUCTION


def compile_notes(raw):
    if not isinstance(raw, dict) or set(raw) != {'material', 'major_attribute_additions'}:
        raise ValueError('Action output requires exactly material and major_attribute_additions')
    if not isinstance(raw['material'], list) or not raw['material']:
        raise ValueError('material must be a nonempty list')
    notes, lineage = [], []
    common = {'id', 'kind', 'anchor_ids', 'origin', 'significance'}
    for i, unit in enumerate(raw['material']):
        if not isinstance(unit, dict) or not common <= set(unit):
            raise ValueError('Material post requires id, kind, anchors, origin and significance')
        kind = unit['kind']
        allowed = common | {'entrypoint_candidate'} | ({'steps'} if kind == 'sequence' else {'text'})
        if kind not in {'sequence', 'note'} or not set(unit) <= allowed:
            raise ValueError('Invalid material kind or mixed/unknown fields')
        note = {k: copy.deepcopy(v) for k, v in unit.items() if k not in {'kind', 'steps'}}
        if kind == 'sequence':
            if unit['origin'] != 'fictional_elaboration':
                raise ValueError('Invented action sequences must be fictional_elaboration')
            steps = unit.get('steps')
            if not isinstance(steps, list) or not steps:
                raise ValueError('sequence needs one or more steps')
            sentences = []
            for j, step in enumerate(steps):
                if (not isinstance(step, dict) or set(step) != {'actor', 'action'} or
                        not all(isinstance(v, str) and v.strip() == v and v for v in step.values())):
                    raise ValueError('Each step needs nonempty unpadded actor and action strings')
                sentence = step['actor'] + ' ' + step['action']
                sentences.append(sentence if sentence.endswith(('.', '!', '?')) else sentence + '.')
            note['text'] = ' '.join(sentences)
        notes.append(note)
        lineage.append({'material_path': '/material/' + str(i), 'detail_path': '/details/' + str(i),
                        'kind': kind, 'source_sha256': digest(unit), 'detail_sha256': digest(note)})
    return {'details': notes, 'major_attribute_additions': copy.deepcopy(raw['major_attribute_additions'])}, lineage


def adapt(raw, catalog, *, action=False):
    compiled, lineage = compile_notes(raw) if action else (copy.deepcopy(raw), [])
    normalized, changes = normalize_references(compiled, catalog)
    return normalized, {'version': VERSION if action else 'fixed-core-notes-with-reference-catalog',
                        'raw_sha256': digest(raw), 'compiled_sha256': digest(compiled),
                        'normalized_sha256': digest(normalized), 'compilation': lineage,
                        'reference_changes': changes, 'catalog_sha256': catalog['catalog_sha256']}


def validate(raw, row, assignments, core, work, catalog, *, action=False):
    try:
        notes, _ = adapt(raw, catalog, action=action)
        return validate_result(notes, row, assignments, core, 'notes', work, references=True)
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        return [str(exc)]
