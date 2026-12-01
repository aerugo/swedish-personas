"""Verify and render the requested K3 sample, keeping biographies unchanged."""
import collections
import hashlib
import json
from pathlib import Path
import re

import kimi_k3_sample_recover as run
from rich_report import CSS, SCRIPT, FIELDS, profile_html, raw_details, escape, paragraphs
from rich_writer_interface import normalize_prose


def verify():
    manifest, registry, rows = run.frozen()
    profiles = [run.read(run.RUN / 'profiles' / (r['id'] + '.json')) for r in rows]
    assert profiles == [json.loads(s) for s in (run.RUN / 'profiles.jsonl').read_text().splitlines()]
    calls = []
    for path in sorted((run.RUN / 'stages').glob('*/*.attempt*.json')):
        envelope = run.read(path); receipt = envelope['receipt']; request = receipt['request']
        stage, number = path.name.split('.')[0], int(path.stem.split('attempt')[1])
        run.BASE_RUNNER.validate_saved_attempt(path.parent, path.parent.name, stage, number, envelope, require=True)
        assert number == 1
        reused = envelope.get('reused_from')
        if stage != 'prose':
            assert reused
            source = Path(reused['path'])
            assert source.is_relative_to(run.INITIAL)
            assert run.sha(source) == reused['sha256']
            initial = run.read(source)
            run.BASE_RUNNER.validate_saved_attempt(source.parent, source.parent.name, stage, number, initial, require=True)
            assert initial['receipt'] == receipt
        else:
            assert not reused
        assert request['model'] == run.MODEL and request['reasoning_effort'] == 'low'
        assert receipt['http_attempts'] == 1 and receipt['transport_config'] == manifest['transport_config']
        assert json.loads(receipt['raw_response']) == receipt['response']
        choice = receipt['response']['choices'][0]
        assert choice['message']['content'] == receipt['text'] and choice['finish_reason'] == 'stop'
        runtime = run.read(path.with_name(stage + '.kimi_runtime.json'))
        assert request['max_tokens'] == runtime['actual_max_tokens']
        calls.append({'id': path.parent.name, 'stage': stage, 'path': str(path.relative_to(run.RUN)),
                      'sha256': run.sha(path), 'usage': receipt['usage'], 'replayed_in_completion_phase': bool(reused),
                      'max_tokens': request['max_tokens'], 'temperature': request['temperature'],
                      'provider_model': receipt['response'].get('model'),
                      'reasoning_returned': bool(choice['message'].get('reasoning_content'))})
    pending = [str(p.relative_to(run.RUN)) for p in (run.RUN / 'stages').glob('*/*.dispatch*.json')
               if not p.with_name(p.name.replace('.dispatch', '.attempt')).exists()]
    assert not pending and not run.read(run.RUN / 'failures.json')
    people = []
    for row, p in zip(rows, profiles):
        folder = run.RUN / 'stages' / row['id']
        assert p['id'] == row['id'] and p['base'] == row['base']
        assert p['initial_components'] == row['components']['assignments']
        assert p['life_record'] == run.read(folder / 'life.json')['result']
        for key, value in normalize_prose(run.read(folder / 'prose.json')['result']).items(): assert p[key] == value
        assert set(p['texts']) == set(FIELDS) and all(len(t.split()) >= 8 for t in p['texts'].values())
        assert all(p[k] for k in ('skills_and_expertise_list', 'hobbies_and_interests_list'))
        if not p['editor_invoked']: assert p['selected_components'] == p['initial_components']
        values = {a['id']: a['value'] for a in p['selected_components']}
        aspect_count = len(values.get('personality_bfas_aspects', {}))
        assert aspect_count == (0 if row['base']['age'] < 16 else 10)
        people.append({'id': p['id'], 'name': p['base']['name'], 'age': p['base']['age'],
                       'words': sum(len(t.split()) for t in p['texts'].values()),
                       'fields': len(p['texts']), 'aspects': aspect_count,
                       'work_status': p.get('work_record', {}).get('status'),
                       'classifier_score': p['believability']['score'],
                       'editor_invoked': p['editor_invoked']})
    usage = {k: sum(c['usage'].get(k, 0) or 0 for c in calls)
             for k in ('prompt_tokens', 'completion_tokens', 'total_tokens')}
    reasoning = [c['usage'].get('completion_tokens_details', {}).get('reasoning_tokens') for c in calls]
    result = {'status': 'passed', 'people': people, 'requests': calls, 'usage': usage,
              'request_count': len(calls), 'stages': dict(collections.Counter(c['stage'] for c in calls)),
              'reasoning_tokens_reported': sum(v for v in reasoning if type(v) is int),
              'requests_with_reasoning_token_count': sum(type(v) is int for v in reasoning),
              'unknown_provider_outcomes': pending, 'all_sampled_people_preserved': True,
              'profiles_jsonl_sha256': run.sha(run.RUN / 'profiles.jsonl'),
              'initial_schema_failures': run.read(run.INITIAL / 'failures.json'),
              'metadata_recovery': run.read(run.RUN / 'metadata_recovery_preflight.json'),
              'new_prose_requests': sum(not c['replayed_in_completion_phase'] for c in calls),
              'scope': 'Technical integrity, not prose or population certification'}
    run.pipeline.write_json(run.RUN / 'execution_evidence.json', result)
    return manifest, registry, rows, profiles, result


def main():
    manifest, registry, rows, profiles, verified = verify()
    review = run.read(run.RUN / 'editorial_reading.json')
    cards, nav, excerpts = [], [], 0
    for i, (row, p) in enumerate(zip(rows, profiles)):
        card, _, subtitle = profile_html(p, i, registry, row)
        old = '<h2>' + escape(p['life_record'].get('preferred_name') or p['base']['name']) + '</h2>'
        assert old in card; card = card.replace(old, '<h2>' + escape(p['base']['name']) + '</h2>', 1)
        note = next(n for n in review['people'] if n['id'] == p['id'])
        body = '<details class="editorial-note"><summary>Codex läsning: styrkor och kvarstående problem</summary>' + paragraphs(note['summary'])
        for finding in note['findings']:
            body += paragraphs(finding['text'])
            for q in finding.get('evidence', []):
                assert q['quote'] in p['texts'][q['field']], q
                excerpts += 1
                body += '<blockquote>' + escape(q['quote']) + '</blockquote>'
        body += '</details>'
        body += '<div data-full-sampled>' + raw_details('Hela den samplade posten — alla egenskaper och ursprung', row) + '</div>'
        body += '<div data-full-profile>' + raw_details('Hela den färdiga personaposten', p) + '</div>'
        assert card.endswith('</div></article>')
        card = card[:-len('</div></article>')] + body + '</div></article>'
        cards.append(card)
        nav.append('<a class="nav-person" href="#person-%s"><strong>%s</strong><span>%s</span></a>' %
                   (i, escape(p['base']['name']), escape(subtitle)))
    review_html = ''.join(paragraphs(t) for t in review['summary'])
    usage = verified['usage']
    pipeline = '''<section class="overview" id="pipeline"><h2>Vad användes?</h2>
<p>Tre nya personer från det befintliga receptet 0.30, frö 2026113017. Kimi K3 används i samtliga inferenssteg: trovärdighetsklassning, eventuell temperamentstext, arbetsprofil, livsunderlag och färdiga texter. Inga tidigare Gemma-texter återanvänds.</p>
<p>Demografi, biografiska komponenter, källmärkning, tio aspekter för vuxna, yrkes- och historiksamband, berättelseurval och den svenska skrivguiden är samma befintliga uppsättning. Barnet får inga vuxna personlighetspoäng. Statistiska uppgifter, importerade samband och modellantaganden kan granskas under varje person. Det experimentella itemtillägget från föregående jämförelse används inte.</p>
<p>K3 har alltid resonemang aktiverat. Denna körning begär låg resonemangsnivå, minst 8 192 token i de kortare stegen och 16 384 för liv och prosa. Detta ersätter bland annat klassificerarens gamla tak på 32 token. Den önskade textlängden och instruktionerna är oförändrade. Taket omfattar modellens resonemang och svar; det är ingen längdkvot. Faktisk användning redovisas nedan.</p>
<p>Ett HTTP-försök och ett stegförsök per anrop; högst två personer samtidigt. Ingen automatisk stilomskrivning eller separat kvalitetsdomare. Klassificeringen sker före liv och prosa och bedömer alltså inte de färdiga texterna. Endast kategori 1 kan öppna den befintliga komponentredigeringen.</p>
<p><strong>Återhämtning efter metadatafel:</strong> Alla tre första livsunderlagen stoppades av tomma källreferenser. En separat, dokumenterad återhämtning återförde fyra uttryckligen angivna referenser efter jämförelse med grunduppgifterna. Gustavs kombinerade utbildningsuppgift märktes dessutom som modellantagande, eftersom den innehåller en påhittad programinriktning. Den befintliga normaliserarens tre referensrättningar behölls. Inga livstexter, sakvärden eller färdiga biografier handredigerades. De ursprungliga K3-svaren återanvändes exakt; endast de tre saknade prosastegen krävde nya anrop. Detta är alltså ett kompatibilitetsförsök med redovisad metadatahjälp, inte en felfri körning av standardgeneratorn. Produktionskoden är oförändrad.</p>
<p><a href="metadata_recovery_preflight.json">Exakta metadataändringar</a> · <a href="../kimi_k3_current30_fresh3/failures.json">Ursprungliga stopp</a></p>
<p>Detta är ett litet utvecklingsexperiment. Det saknar en samtidigt genererad Gemma-kontroll och belägger därför ingen genomsnittlig modellfördel eller representativ befolkningsfördelning. Alla tre dragna personer är kvar.</p>
<p><a href="../../../research/rich_personas/methods/KIMI_K3_SAMPLE_PLAN_2026-11-30.md">Förhandsplan</a> · <a href="https://github.com/MoonshotAI/Kimi-K3#6-model-usage">K3:s dokumentation om resonemang</a> · <a href="manifest.json">Körningsmanifest</a> · <a href="execution_evidence.json">Anrop och verifiering</a></p></section>'''
    page = '''<!doctype html><html lang="sv"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Tre svenska personas med Kimi K3</title><style>%s</style></head><body><div class="shell">
<header class="hero"><span class="eyebrow">Swedish Personas · modellförsök · 30 november 2026</span>
<h1>Tre porträtt med<br>Kimi K3.</h1><p class="intro">Alla elva fält, fullständiga samplade egenskaper och arbetsprofiler. Personerna är fiktiva. Texterna visas utan handredigering.</p>
<p class="small muted">Modell: nvidia/moonshotai/kimi-k3 · Recept 0.30 · Frö 2026113017</p>
<div class="notice">%s</div><nav class="top-links"><a href="#portraits">Porträtten</a><a href="#reading">Läsning</a><a href="#pipeline">Metod</a><a href="profiles.jsonl">Fullständiga poster (JSONL)</a></nav></header>
<div class="layout"><aside class="sidebar"><label for="search">Sök bland porträtten</label><input id="search" type="search" placeholder="Namn, ort eller ord…"><p id="visible-count" class="small muted" role="status">3 av 3 personer</p><nav class="person-nav">%s</nav><div class="toolbar"><button id="close-details" type="button">Stäng underlag</button><button id="print" type="button">Skriv ut</button></div></aside>
<main id="portraits"><p id="no-match" class="empty" hidden>Inga porträtt matchar sökningen.</p>%s
<section class="overview" id="reading"><h2>Läsning av hela urvalet</h2>%s<p class="small muted">Codex har läst 33 textfält, sex listor och underliggande livsanteckningar. Detta är en redaktionell bedömning, inte ett automatiskt kvalitetspoäng eller en oberoende mänsklig granskning.</p><p><a href="editorial_reading.json">Strukturerade kommentarer</a></p></section>
%s<section class="overview"><h2>Faktisk körning</h2><p>%s unika inferensanrop över båda körningsfaserna (återanvända kvitton räknas en gång). %s indata- och %s utdatatoken, totalt %s. Alla tre personer har elva fält och båda listorna. Arbetsprofilernas status finns under respektive person.</p><p>Leverantören rapporterar %s resonemangstoken för %s av %s anrop. Resonemangstexten återges inte i denna rapport.</p></section>
<footer class="footer">Fristående rapport utan externa skript eller typsnitt. Sökning sker lokalt. Källänkar öppnas bara när du väljer dem.</footer></main></div></div><script>%s</script></body></html>''' % (
        CSS, escape(review['headline']), ''.join(nav), ''.join(cards), review_html, pipeline,
        verified['request_count'], usage['prompt_tokens'], usage['completion_tokens'], usage['total_tokens'],
        verified['reasoning_tokens_reported'], verified['requests_with_reasoning_token_count'], verified['request_count'], SCRIPT)
    (run.RUN / 'report.html').write_text(page)
    verification = {'profiles': 3, 'fields': 33, 'lists': 6, 'full_sampled_records': 3,
                    'full_profiles': 3, 'exact_editorial_excerpts': excerpts,
                    'report_sha256': hashlib.sha256(page.encode()).hexdigest(),
                    'builder_sha256': run.sha(__file__), 'assessment_sha256': run.sha(run.RUN / 'editorial_reading.json')}
    run.pipeline.write_json(run.RUN / 'report_verification.json', verification)
    print(json.dumps(verification))


if __name__ == '__main__': main()
