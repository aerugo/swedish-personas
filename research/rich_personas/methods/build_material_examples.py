"""Bind worked examples to earlier sources and explicitly authored fiction."""

import sys
from pathlib import Path

# Explicit research entry point; archived modules are outside the current src tree.
sys.path[:0] = [str(Path(__file__).resolve().parents[3]),
                str(Path(__file__).resolve().parents[3] / "src")]
import json

ROOT = Path(__file__).resolve().parents[3]
from experiments.archive.rich_material_examples import VERSION, digest, validate_library

SOURCE = ROOT / 'artifacts/rich/gemma_enriched_material_pair3/cases.json'
EDITS = Path(__file__).with_name('material_enrichment_edits.json')
OUTPUT = Path(__file__).with_name('source_material_examples_v1.json')
A = '9f0b631d7ac580aa1345b6fd0b5a0ee0'
E = '6def08c10a9353711fd04ba74a761e5e'
O = '9155bca38a801fbe2650717a65b0be49'

# Each context excerpt is checked literally against its original fictional note.
# No old evaluative description is needed in the demonstration.
SPECS = (
 (A, 'd04', 'administration och medlemsfrågor', 'Kallelser, frågor, ett gammalt protokoll och ett senare telefonsamtal.'),
 (A, 'd05', 'Mikael, hennes make, bor inte längre i huset, men de håller regelbundet kontakt via telefon och ses ibland på helgerna.', 'Att smaka av såsen och fortsätta prata i köket.'),
 (A, 'd08', 'Varje vecka träffar hon sina närmaste vänner', 'En nyhet som samtalsämne och att dröja kvar vid ämnet när någon annan byter.'),
 (A, 'd12', 'i sällskap med Mimmi i soffan', 'Katten sträcker ut sig och Anneli flyttar fjärrkontrollen.'),
 (E, 'd04', 'Han går i femte klass och tycker bäst om naturvetenskap', 'Färgförändringen, fönsterljuset och att vilja prova igen.'),
 (E, 'd09', 'Pappa Faruk hjälper honom med läxorna i matematik vid köksbordet på tisdagskvällarna.', 'Faruks fråga, strecken vid talet och Elias egen upptäckt.'),
 (E, 'd10', 'Mamma Saba lagar ofta traditionella rätter från Bangladesh på fredagar', 'Maträtterna, hur Elias vill ha auberginen och att ta en bit före dukningen.'),
 (E, 'd11', 'glaskulor som han förvarar i en gammal glasburk på sitt skrivbord', 'Klasskamraten Viggo, bytet och den kula Elias behåller.'),
 (E, 'd13', 'Under skolans höstlov besökte familjen en släkting i Göteborg', 'Fönsterplatsen, stationsnamnen och moderns uppmaning att vänta med väskan.'),
 (O, 'd05', 'enklare hantverk hemma under kvällarna', 'Kartonglådorna, mellanväggarna och att prova var ritmaterialet får plats.'),
 (O, 'd09', 'Olof arbetar ideellt i en social organisation där han hjälper till med praktiska uppgifter.', 'Bord, stolar, kaffe och koppar som ska samlas in.'),
 (O, 'd11', 'Olof och Linnea spelar brädspel tillsammans ungefär en gång i månaden.', 'Carcassonne, deras olika sätt att välja placering och glasen som flyttas.'),
 (O, 'd20', 'Olof diskuterar politik med vänner ungefär en gång i månaden.', 'Busstider som samtalsämne och jämförelsen med resan till arbetspasset.'),
)


def build():
    cases = json.loads(SOURCE.read_text()); edits = json.loads(EDITS.read_text())
    by_id = {c['id']: c for c in cases}; examples = []
    for ident, detail_id, context, new_fiction in SPECS:
        c = by_id[ident]; profile = c['source_profile']
        index, note = next((i, d) for i, d in enumerate(profile['life_record']['details']) if d['id'] == detail_id)
        assert context in note['text'] and note['origin'] == 'fictional_elaboration'
        rows = {r['id']: r for key in ('innehall', 'endast_kontroll')
                for r in c['payloads']['control']['statistiska_ramar'][key]}
        linked = [rows[a] for a in note['anchor_ids'] if a in rows]
        extra_context, additional_evidence, base_values = '', [], {}
        if (ident, detail_id) == (A, 'd05'):
            assert profile['base']['marital_status'] == 'gift'
            base_values['marital_status'] = 'gift'
        if (ident, detail_id) == (A, 'd12'):
            extra = profile['life_record']['details'][1]
            assert 'sin katt, Mimmi' in extra['text']
            extra_context = '. Mimmi är hennes katt.'
            additional_evidence.append({'path': '/source_profile/life_record/details/1', 'value': extra})
        if (ident, detail_id) == (E, 'd13'):
            mother = profile['life_record']['household']['members'][2]
            assert mother['name'] == 'Saba' and mother['relation'] == 'mor'
            assert 'åka tåg dit' in note['text']
            extra_context = '. Familjen åkte tåg. Modern heter Saba.'
            additional_evidence.append({'path': '/source_profile/life_record/household/members/2', 'value': mother})
        prompt = {'statistik': [r['sv'] for r in linked],
                  'etablerad_fiktion': profile['base']['name'] + ': ' + context + extra_context,
                  'anteckning': edits['people'][ident][detail_id]['text'],
                  'nya_fiktiva_val': new_fiction}
        if base_values: prompt['statistik'].append('Civilstånd: gift.')
        evidence = {'cases_file': str(SOURCE.relative_to(ROOT)), 'case_index': cases.index(c),
                    'original_note_path': '/source_profile/life_record/details/' + str(index),
                    'original_note': note, 'linked_source_rows': linked,
                    'base_values': base_values, 'additional_context': additional_evidence,
                    'authored_edit': edits['people'][ident][detail_id],
                    'prompt_sha256': digest(prompt)}
        examples.append({'id': ident + '/' + detail_id, 'subject_id': ident,
                         'scenario_id': ident + '/' + detail_id,
                         'age_scope': 'child' if profile['base']['age'] < 18 else 'adult',
                         'form': 'developed', 'prompt': prompt, 'evidence': evidence})
    # Short source statements are alternatives to developed material, not a quota.
    for ident, detail_id, text in (
        (A, 'd12', 'Anneli ser på tv-serier minst varje vecka.'),
        (O, 'd11', 'Olof spelar brädspel minst varje månad men mer sällan än varje vecka.'),
    ):
        original = next(e for e in examples if e['id'] == ident + '/' + detail_id)
        p = {'statistik': original['prompt']['statistik'], 'etablerad_fiktion': '',
             'anteckning': text, 'nya_fiktiva_val': 'Inga; här räcker en kort uppgift om den tilldelade vanan.'}
        examples.append({'id': ident + '/' + detail_id + '/short', 'subject_id': ident,
                         'scenario_id': original['scenario_id'], 'age_scope': 'adult',
                         'form': 'short', 'prompt': p,
                         'evidence': {**original['evidence'], 'authored_edit': None,
                                      'author': 'Codex; short reviewed source paraphrase', 'prompt_sha256': digest(p)}})
    library = {'version': VERSION, 'author': 'Codex',
               'scope': 'Worked examples of compatible fictional elaboration; not a prevalence library or empirical behavior-personality mapping.',
               'source_cases_sha256': digest(cases), 'source_edits_sha256': digest(edits), 'examples': examples}
    validate_library(library)
    return library


if __name__ == '__main__':
    result = build()
    OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'examples': len(result['examples']), 'library_sha256': digest(result),
                      'developed': sum(e['form'] == 'developed' for e in result['examples']),
                      'short': sum(e['form'] == 'short' for e in result['examples'])}))
