"""All unedited paired biographies, verified reading and staging/cost evidence."""
import hashlib
import html
import json
from staged_final_writer_run import ROOT, ARMS, frozen, read, sha
from rich_writer_interface import FIELD_MAP, LIST_MAP

RUN = ROOT / 'artifacts/rich/gemma_staged_final_pair3'


def esc(value):
    return html.escape(str(value), quote=True)


def main():
    _, cases = frozen(RUN)
    summary, reading = read(RUN / 'summary.json'), read(RUN / 'editorial_reading.json')
    profiles = {a: {p['id']: p for p in map(json.loads, (RUN / 'arms' / a / 'profiles.jsonl').read_text().splitlines())} for a in ARMS}
    hashes = {a: sha(RUN / 'arms' / a / 'profiles.jsonl') for a in ARMS}
    assert hashes == reading['profile_hashes']
    quotes = 0
    for finding in reading['findings']:
        for ref in finding.get('references', []):
            assert ref['quote'] in profiles[ref['arm']][ref['id']]['texts'][ref['field']]
            quotes += 1
    blocks, expected = [], {}
    for i, c in enumerate(cases, 1):
        ident, base = c['id'], c['source_profile']['base']
        expected[ident] = {}
        columns = []
        for arm, title in [('control', 'Kontroll: ett skrivsteg'), ('staged', 'Kandidat: fyra fält, sedan sju')]:
            p = profiles[arm].get(ident)
            items = [] if p is None else [(label, p['texts'][key]) for label, key in FIELD_MAP.items()]
            if p:
                items += [(label, ' · '.join(p[key])) for label, key in LIST_MAP.items()]
            expected[ident][arm] = [value for _, value in items]
            body = ''.join('<section><h4>' + esc(label) + '</h4><p>' + esc(value) + '</p></section>' for label, value in items)
            if not p:
                body = '<p>Inget färdigt porträtt. Alla delresultat och fel är bevarade.</p>'
            stages = [('prose', 'Råsvar')] if arm == 'control' else [('attributes', 'Första skrivningen'), ('portraits', 'Andra skrivningen')]
            links = ' · '.join('<a href="arms/' + arm + '/stages/' + ident + '/' + stage + '.attempt1.json">' + label + '</a>' for stage, label in stages)
            columns.append('<div class="arm"><h3>' + title + '</h3>' + body + '<p>' + links + '</p></div>')
        blocks.append('<article id="p' + str(i) + '"><h2>' + esc(base['name']) + ' <small>' + str(base['age']) + ' år</small></h2><div class="pair">' + ''.join(columns) + '</div></article>')
    findings = ''.join('<li><strong>' + esc(f['title']) + '</strong> ' + esc(f['description']) + '</li>' for f in reading['findings'])
    page = '''<!doctype html><html lang="sv"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Swedish Personas · Ett eller två slutliga skrivsteg</title><style>
*{box-sizing:border-box}body{margin:0;background:#f3f2ed;color:#25332e;font:16px/1.65 system-ui,sans-serif}main{max-width:1480px;margin:auto;padding:2rem}h1,h2{font-family:Georgia,serif;font-weight:400;line-height:1.2}h1{font-size:2.7rem}h2{font-size:2rem}a{color:#17624e}nav{display:flex;gap:1rem;flex-wrap:wrap}article,.intro{background:#fffefa;padding:2rem;border:1px solid #d9ded5;border-radius:12px;margin:1.5rem 0}.pair{display:grid;grid-template-columns:1fr 1fr;gap:2.5rem}.arm{min-width:0}.arm section{border-top:1px solid #ddd;padding:.3rem 0}.arm section p{font-family:Georgia,serif;font-size:1.05rem;white-space:pre-wrap}small,.meta{color:#657066}p,li{overflow-wrap:anywhere}li{margin:.6rem 0}summary{cursor:pointer;font-weight:650}details{border-top:1px solid #d9ded5;padding:1rem 0}table{border-collapse:collapse;width:100%}td,th{padding:.6rem;text-align:left;border-bottom:1px solid #ddd}.scroll{overflow-x:auto}@media(max-width:800px){main{padding:1rem}.pair{grid-template-columns:1fr}article,.intro{padding:1.1rem}.arm+.arm{border-top:3px solid #769282}h1{font-size:2rem}}</style></head><body><main>
<h1>Två skrivsteg ger längre texter – men ingen tydlig förbättring</h1>
<p>Tre fiktiva personer · sex kompletta porträtt · samma fakta, livsanteckningar och tio personlighetsaspekter</p>'''
    page += '<nav>' + ''.join('<a href="#p' + str(i) + '">' + esc(c['source_profile']['base']['name']) + '</a>' for i, c in enumerate(cases, 1)) + '</nav>'
    page += '<div class="intro"><h2>Beslut</h2><p><strong>' + esc(reading['summary']) + '</strong></p>'
    page += '<p>Kandidaten skriver först bakgrund, kunskaper, intressen och planer samt listorna. Ett andra anrop får samma underlag och de redan färdiga texterna och skriver de sju övriga fälten. Skrivguidens principer är oförändrade; bara leveransinstruktionerna och schemat anpassas. Inga fakta eller anteckningar tas bort, och sammansättningen ändrar inga ord.</p>'
    page += '<div class="scroll"><table><thead><tr><th>Villkor</th><th>Anrop</th><th>Alla token</th><th>Ord i tre porträtt</th></tr></thead><tbody>'
    for arm, title in [('control', 'Ett skrivsteg'), ('staged', 'Två skrivsteg')]:
        u = summary['arms'][arm]['usage']
        page += '<tr><td>' + title + '</td><td>' + str(u['responses']) + '</td><td>' + str(u['total_tokens']) + '</td><td>' + str(reading['cost']['total_words_by_arm'][arm]) + '</td></tr>'
    page += '</tbody></table></div><p>Två steg använder 1,98 gånger så många token och ger cirka 20 procent fler ord. Ingen av de tre jämförelserna når en tydlig helhetsförbättring. Skrivningarna tappar fortfarande relationer eller historia, upprepar trygghet och balans och gör ibland måttens betydelse för bred.</p>'
    page += '<details id="reading"><summary>Fullständig läsning, förluster och källproblem</summary><ul>' + findings + '</ul><p>' + esc(reading['scope']) + '</p></details>'
    page += '<details id="pipeline"><summary>Vad detta innebär för produktionspipeline</summary><p>Forskningskoden har separata kontrakt för fyra respektive sju fält och kontrollerar att de kan sammanfogas till exakt de elva ursprungliga fälten och två listorna. Den använder samma kontrollerade anropskedja och sparar varje budget, fråga och svar. Dessa kontroller visar att metoden går att köra; de motiverar inte att införa den.</p><p>Produktionsstandarderna ändras inte. Behåll den föredragna svenska guiden, den statistiska grundmodellen och varierat urval. Lägg inte till det andra skrivsteget eller ännu en granskning/omskrivning som räddning. Att en sällsynt uppgift ska finnas med betyder inte att den ska förklara personens hela liv. Samband mellan personlighet, yrke och historia utvecklas separat och får inte förstärkas för att tvinga fram litterära skillnader.</p><p>Nästa skrivarbete behöver undersöka vilket faktiskt stoff som når modellen och vilka delar som återkommer som abstrakta tolkningar. Fler ord, fler etapper eller ännu ett formatbyte är inte i sig en lösning. Källperioder, tidslinjer, rika relationer och alla elva fält förblir krav.</p></details>'
    page += '<p>Modell: nvidia/google/gemma-4-31b-it. Temperatur 0,7. Kontroll: 8 192 utdatatoken; kandidat: 4 096 per steg. Ett försök per anrop. Alla nio svar slutfördes utan trunkering; andra stegets minsta beräknade kontextmarginal var ' + str(min(summary['second_stage_headroom'].values())) + ' token. Inga tidigare svar återspelades och inga kvalitetsförsök eller modelldomare tillkom.</p>'
    page += '<p><a href="manifest.json">Fryst protokoll</a> · <a href="cases.json">Alla ursprungliga indata</a> · <a href="summary.json">Samtliga utfall och kostnader</a> · <a href="editorial_reading.json">Textbunden läsning och källvägar</a> · <a href="../../../research/rich_personas/methods/STAGED_FINAL_WRITER_PLAN_2026-11-29.md">Förhandsplan</a> · <a href="../../../docs/RICH_PERSONAS_POR.md">Plan of Record</a></p></div>'
    page += ''.join(blocks) + '</main></body></html>'
    (RUN / 'report.html').write_text(page)
    verification = {'report_sha256': sha(RUN / 'report.html'), 'profile_hashes': hashes,
        'expected': expected, 'exact_values': sum(len(v) for arms in expected.values() for v in arms.values()), 'quote_checks': quotes}
    (RUN / 'report_verification.json').write_text(json.dumps(verification, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: v for k, v in verification.items() if k != 'expected'}))


if __name__ == '__main__':
    main()
