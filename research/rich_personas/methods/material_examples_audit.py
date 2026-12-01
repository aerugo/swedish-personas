"""Inspect worked-example overlap and render unchanged life material.

Lexical overlap is a reading aid, not a plagiarism or factual-error classifier.
"""
import hashlib
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / 'artifacts/rich/gemma_material_examples_pair3'
ARMS = ('direct', 'examples')
NAMES = ('Anneli', 'Wennerdahl', 'Mimmi', 'Mikael', 'Olof', 'Johansson', 'Linnea')
read = lambda p: json.loads(p.read_text())
esc = lambda s: html.escape(str(s), quote=True)


def words(text):
    return re.findall(r'\w+', text.casefold())


def grams(text, n=5):
    w = words(text)
    return {tuple(w[i:i+n]) for i in range(len(w)-n+1)}


def audit():
    cases = read(RUN / 'cases.json')
    profiles = {a: {p['id']: p for p in map(json.loads, (RUN / 'arms' / a / 'profiles.jsonl').read_text().splitlines())} for a in ARMS}
    records, expected, expected_examples = [], [], []
    page = '''<!doctype html><html lang="sv"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Exempel och livsanteckningar</title><style>*{box-sizing:border-box}body{max-width:1380px;margin:auto;padding:24px;background:#f3f2ed;color:#25332e;font:17px/1.6 system-ui}article{background:#fffefa;border:1px solid #d9ded5;border-radius:12px;padding:24px;margin:24px 0}.pair{display:grid;grid-template-columns:1fr 1fr;gap:36px}.example{background:#f1f4ee;padding:18px;margin:16px 0}p,li,small{overflow-wrap:anywhere}small{color:#657066}a{color:#17624e}.note{font-family:Georgia,serif}@media(max-width:800px){.pair{grid-template-columns:1fr}body{padding:12px}article{padding:16px}}</style></head><body><h1>Visade exempel och alla nya livsanteckningar</h1><p><a href="report.html">Till de sex fullständiga porträtten</a>. Exemplen är tidigare författad fiktion med redovisat underlag. Endast kandidaten såg exemplen; slutskribenten fick dem inte. Alla genererade anteckningar återges oförändrade.</p>'''
    for c in cases:
        ident = c['id']; selection = c['example_selection']
        examples = selection['block']['exempel']
        example_text = '\n'.join(e['anteckning'] for e in examples)
        example_content = json.dumps(examples, ensure_ascii=False)
        original_input = json.dumps(c['comparison_payloads']['direct'], ensure_ascii=False)
        page += '<article><h2>' + esc(c['source_profile']['base']['name']) + '</h2><h3>Kandidatens exempel</h3>'
        for example_id, e in zip(selection['selected_ids'], examples):
            expected_examples.append(e)
            page += '<section class="example"><small>' + esc(example_id) + '</small>'
            page += '<p><strong>Statistiskt underlag:</strong> ' + esc(' '.join(e['statistik']) or 'Inga nya statistiska uppgifter i detta exempel.') + '</p>'
            page += '<p><strong>Etablerad fiktion:</strong> ' + esc(e['etablerad_fiktion'] or 'Ingen ytterligare.') + '</p>'
            page += '<p class="example-note">' + esc(e['anteckning']) + '</p><p><strong>Nya fiktiva val:</strong> ' + esc(e['nya_fiktiva_val']) + '</p></section>'
        page += '<div class="pair">'
        for arm in ARMS:
            p = profiles[arm][ident]
            life = p['life_record']['details']
            page += '<div><h3>' + ('Kontroll' if arm == 'direct' else 'Kandidat med exempel') + '</h3>'
            fields = [('life/' + d['id'], d['text']) for d in life]
            fields += [('texts/' + k, v) for k, v in p['texts'].items()]
            overlaps, names = [], []
            for field, text in fields:
                overlap = sorted(grams(text) & grams(example_text))
                if overlap:
                    overlaps.append({'field': field, 'five_word_spans': [' '.join(x) for x in overlap], 'text': text})
                for name in NAMES:
                    if name.casefold() in words(example_content) and name.casefold() in words(text):
                        names.append({'field': field, 'name': name, 'also_in_original_input': name.casefold() in words(original_input), 'text': text})
            records.append({'id': ident, 'arm': arm, 'example_ids': selection['selected_ids'], 'five_word_overlap': overlaps, 'name_flags': names, 'note_words': [len(d['text'].split()) for d in life]})
            for d in life:
                page += '<section><small>' + esc(d['id']) + '</small><p class="note">' + esc(d['text']) + '</p></section>'
                expected.append(d['text'])
            page += '</div>'
        page += '</div></article>'
    page += '</body></html>'
    (RUN / 'life_material.html').write_text(page)
    (RUN / 'copying_checks.json').write_text(json.dumps({'scope': 'Lexical flags against examples shown to the candidate; both arms inspected. Absence of flags does not prove absence of semantic influence.', 'records': records}, ensure_ascii=False, indent=2) + '\n')
    result = {'sha256': hashlib.sha256(page.encode()).hexdigest(), 'expected_notes': expected, 'expected_examples': expected_examples}
    (RUN / 'life_material_verification.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'notes': len(expected), 'displayed_examples': len(expected_examples), 'name_flags': sum(len(r['name_flags']) for r in records), 'overlap_fields': sum(len(r['five_word_overlap']) for r in records)}))


if __name__ == '__main__':
    audit()
