"""Full paired portraits, immutable source records and editorial evidence."""
import hashlib
import html
import json
from pathlib import Path
import item_persona_run as run
from rich_writer_interface import FIELD_MAP

esc = html.escape


def pretty(value): return '<pre>' + esc(json.dumps(value, ensure_ascii=False, indent=2)) + '</pre>'
def prose(text): return ''.join('<p>' + esc(p) + '</p>' for p in text.split('\n\n'))


def at_pointer(value, pointer):
    for token in pointer.strip('/').split('/'):
        token = token.replace('~1', '/').replace('~0', '~')
        value = value[int(token)] if isinstance(value, list) else value[token]
    return value


def main():
    manifest, cases = run.frozen()
    verification = run.read(run.RUN / 'verification.json')
    review = run.read(run.RUN / 'editorial_assessment.json')
    cards, nav, count, quotes, source_checks = [], [], 0, 0, 0
    all_profiles = {}
    for c in cases:
        profiles = {}
        for arm in run.ARMS:
            path = run.RUN / arm / 'profiles' / (c['id'] + '.json')
            if path.exists(): profiles[arm] = run.read(path)
        all_profiles[c['id']] = profiles
        base = c['source_profile']['base']; name = base['name']
        nav.append('<a href="#%s">%s</a>' % (c['id'], esc(name)))
        note = next(n for n in review['cases'] if n['id'] == c['id'])
        findings = []
        for f in note['findings']:
            evidence = []
            for q in f.get('evidence', []):
                assert q['quote'] in profiles[q['arm']]['texts'][q['field']], q
                quotes += 1
                evidence.append('<blockquote>%s <small>(%s · %s)</small></blockquote>' % (
                    esc(q['quote']), esc(q['arm']), esc(q['field'])))
            for q in f.get('source_evidence', []):
                assert at_pointer(c['source_profile'], q['pointer']) == q['value'], q
                source_checks += 1
                evidence.append('<details><summary>Källspår i ursprungsposten: %s</summary>%s</details>' % (
                    esc(q['pointer']), pretty(q['value'])))
            findings.append('<li><p>%s</p>%s</li>' % (esc(f['text']), ''.join(evidence)))
        pair = []
        for arm in run.ARMS:
            title = 'A · Oförändrat underlag' if arm == 'control' else 'B · Samplade tendenser tillagda'
            if arm not in profiles:
                body = '<p>Inget färdigt porträtt. Det misslyckade anropet finns kvar i körningsloggen.</p>'
            else:
                p = profiles[arm]
                body = ''.join('<div data-field="%s"><h4>%s</h4>%s</div>' % (field, esc(label), prose(p['texts'][field]))
                               for label, field in FIELD_MAP.items())
                for key, label in [('skills_and_expertise_list', 'Kunskaper'), ('hobbies_and_interests_list', 'Intressen')]:
                    body += '<div data-list="%s"><h4>%s</h4><ul>%s</ul></div>' % (
                        key, label, ''.join('<li>' + esc(t) + '</li>' for t in p[key]))
                count += 13
            pair.append('<article data-arm="%s"><h3>%s</h3>%s</article>' % (arm, title, body))
        tendency = c['tendency_receipt']
        items = ''.join('<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
            esc(i['aspect']), esc(i['english']), esc(i['raw_agreement_sv']),
            'Ja' if i['column'] in tendency['selected_columns'] else '') for i in tendency['items'])
        cards.append('''<section id="%s" class="person"><h2>%s, %s</h2>
<div class="notice"><strong>%s</strong><p>%s</p></div><ul>%s</ul>
<details><summary>Samtliga tjugo dragna svar och vilka som nådde skribenten</summary>
<p>Block %s. Svarens betydelse gäller det engelska påståendet som det står, även vid negativ formulering. Det är modellerade tendenser, inte observerade handlingar.</p>
<div class="scroll"><table><thead><tr><th>Aspekt</th><th>Påstående</th><th>Samplat svar</th><th>I skrivarunderlaget</th></tr></thead><tbody>%s</tbody></table></div></details>
<div class="pair">%s</div>
<details data-receipt><summary>Exakta poäng, samplingsbeslut, sannolikheter och antaganden</summary>%s</details>
<details data-source><summary>Fullständig ursprungspost — alla egenskaper, livsanteckningar och tidigare texter</summary>%s</details>
<details data-input="control"><summary>Exakt underlag A</summary>%s</details>
<details data-input="tendencies"><summary>Exakt underlag B</summary>%s</details></section>''' % (
            c['id'], esc(name), base['age'], esc(note['verdict']), esc(note['summary']), ''.join(findings),
            tendency['block'], items, ''.join(pair), pretty(tendency), pretty(c['source_profile']),
            pretty(c['payloads']['control']), pretty(c['payloads']['tendencies'])))
    usage = {k: sum(v['usage'][k] for v in verification['arms'].values())
             for k in ('responses', 'dispatches', 'prompt_tokens', 'completion_tokens', 'total_tokens')}
    page = '''<!doctype html><html lang="sv"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Personlighetstendenser i hela porträtt</title><style>
body{font:17px/1.65 system-ui,sans-serif;background:#f1f5f4;color:#203238;margin:0;padding:28px}main{max-width:1380px;margin:auto}h1{font-size:clamp(30px,5vw,47px);line-height:1.15}h2{font-size:29px}h3{font-size:23px}h4{font-size:18px;margin:22px 0 8px}section{background:white;border:1px solid #d5dfdf;border-radius:12px;padding:24px;margin:20px 0}.notice{border-left:5px solid #977749;background:#fbf6ed;padding:18px}a{color:#006374}.pair{display:grid;grid-template-columns:1fr 1fr;gap:24px}.pair article{background:#f8faf9;padding:20px;border-top:4px solid #adc1c2;border-radius:6px;min-width:0}table{border-collapse:collapse;width:100%%}td,th{text-align:left;padding:9px;border-bottom:1px solid #dae2e3;vertical-align:top}th{background:#edf3f3}.scroll{overflow:auto}details{border:1px solid #d5dfdf;border-radius:8px;margin:12px 0;padding:14px}summary{cursor:pointer;overflow-wrap:anywhere}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:13px}p,li{overflow-wrap:anywhere}blockquote{border-left:3px solid #b1c6c7;margin:10px 0;padding:8px 18px;background:#f7faf9}small{color:#53686f}.nav{display:flex;flex-wrap:wrap;gap:12px}.nav a{background:#deebeb;padding:7px 12px;border-radius:22px}.meta{color:#53686f;font-size:15px}@media(max-width:850px){.pair{grid-template-columns:1fr}}@media(max-width:600px){body{padding:12px}section{padding:16px}.pair article{padding:14px}td,th{padding:7px}}</style>
<main><p class="meta">Swedish Personas · 30 november 2026 · parvis utvecklingsförsök</p><h1>Blir personen tydligare med samplade tendenser?</h1>
<div class="notice"><strong>%s</strong><p>%s</p></div><nav class="nav">%s</nav>
<section><h2>Jämförelsen</h2><p>Fyra kända vuxna personer får två nya fullständiga porträtt med samma Gemma4 31B och den uppskattade svenska stilguiden. A använder exakt det tidigare produktionsunderlaget. B lägger till 3–6 slumpmässigt valda tendenser från ett samplat block med 20 enkätsvar. Alla tio aspekter, statistiska uppgifter, familj, historia, arbetsprofil och tidigare utkast är oförändrade.</p>
<p>Tendenserna kommer från en villkorad modell tränad på schweiziska vuxna. Kopplingen från personans aspektpoäng till modellens prediktorer är ett uttalat antagande. Svaren får ge förenliga egna handlingar men är inga observerade händelser eller diagnoser. Det finns inget krav att nämna alla eller skapa brister, konflikter eller scener.</p>
<p>Ett nytt svar per villkor; högst ett HTTP- och stegförsök; temperatur 0,7; högst 8 192 utdatatoken; thinking av. Ingen domarmodell, omskrivning eller ersättningsperson. Läsningen är Codex bedömning med synliga villkor, inte en oberoende panel eller automatiskt kvalitetsbetyg.</p>
<p>%s</p><p><a href="../../../research/rich_personas/personality/ITEM_PERSONA_PLAN_2026-11-30.md">Förhandsplan</a> · <a href="../bfas_item_tendency_v1/report.html">Den numeriska modellen</a> · <a href="../gemma_styleguide_v1_8k/report.html">Tidigare uppskattade Gemma-porträtt</a> · <a href="../gemma_enriched_material_pair3/report.html">Positivt försök med författat livsmaterial</a></p></section>
<section><h2>Resultat och nästa steg</h2>%s<p>%s</p></section>%s
<section><h2>Körning och källspår</h2><p>%s</p><p><a href="verification.json">Svar och tokenanvändning</a> · <a href="manifest.json">Frysta indata och kod</a> · <a href="editorial_assessment.json">Strukturerad läsning</a></p></section></main></html>''' % (
        esc(review['title']), esc(review['decision']), ''.join(nav), esc(review['scope_note']),
        ''.join(prose(p) for p in review['summary']), esc(review['next_step']), ''.join(cards),
        '%s svar på %s förfrågningar; %s indata- och %s utdatatoken, totalt %s. Okänd providerstatus: %s.' % (
            usage['responses'], usage['dispatches'], usage['prompt_tokens'], usage['completion_tokens'], usage['total_tokens'],
            len(verification['unknown_provider_outcomes'])))
    (run.RUN / 'report.html').write_text(page)
    info = {'displayed_field_and_list_values': count, 'exact_quotes_verified': quotes,
            'exact_source_values_verified': source_checks,
            'original_full_records': len(cases), 'exact_inputs': len(cases) * 2,
            'report_sha256': hashlib.sha256(page.encode()).hexdigest(),
            'builder_sha256': sha(Path(__file__)), 'assessment_sha256': sha(run.RUN / 'editorial_assessment.json')}
    run.pipeline.write_json(run.RUN / 'report_verification.json', info)
    print(json.dumps(info))


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


if __name__ == '__main__': main()
