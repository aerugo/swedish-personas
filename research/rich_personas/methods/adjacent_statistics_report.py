"""Full, read-only paired report for the adjacent statistical-frame experiment."""
import argparse
import json
from pathlib import Path

from broad_styleguide_report import (CSS, EXTRA_CSS, FIELDS, LISTS, SCRIPT,
                                    esc, load, local_link, read, sha, versions)
from canonical_brief_report import require, usage

ROOT = Path(__file__).resolve().parents[3]


def render(run):
    data = load(run)
    run, manifest, cases, profiles = (data[k] for k in ('run', 'manifest', 'cases', 'profiles'))
    require(manifest.get('writer_brief') == 'adjacent' and manifest.get('stage_scope') == 'writer_only',
            'Expected adjacent writer-only experiment')
    output = run / 'report.html'
    bindings = {}
    for path in run.glob('*.json*'):
        if path.name not in ('report.manifest.json', 'report.static_qa.json'):
            bindings[str(path)] = sha(path)
    for path in (run / 'stages').glob('*/*.json'):
        bindings[str(path)] = sha(path)
    for relative, expected in manifest['source_input_hashes'].items():
        path = run / 'source_snapshot' / relative
        require(sha(path) == expected, 'Historical source changed: ' + relative)
        bindings[str(path)] = expected
    readings = []
    for path in sorted(run.glob('reading*.json')):
        reading = read(path)
        if reading.get('profiles_jsonl_sha256'):
            require(reading['profiles_jsonl_sha256'] == sha(run / 'profiles.jsonl'),
                    'Reading belongs to different profiles')
        for b in reading.get('source_bindings', {}).values():
            p = Path(b['path'])
            if not p.is_absolute():
                p = ROOT / p
            require(sha(p) == b['sha256'], 'Reading source changed: ' + str(p))
            bindings[str(p)] = b['sha256']
        readings.append((path, reading))
    outcome = data['reading'] or {}
    for case in cases:
        current = profiles.get(case['id'])
        if current:
            for key in ('base', 'selected_components', 'life_record', 'narrative_selection',
                        'work_record', 'established_work', 'entrypoint_plan'):
                require(current.get(key) == case['source_profile'].get(key), 'Fixed input changed: ' + key)
    totals = usage(sorted((run / 'stages').glob('*/prose.attempt*.json')))
    extra = 'pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px}.source-id{overflow-wrap:anywhere}'
    parts = ['<!doctype html><html lang="sv"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
             '<title>Statistik och betydelse tillsammans · Swedish Personas</title><style>', CSS, EXTRA_CSS, extra,
             '</style><body data-view="compare"><main><header><p class="eyebrow">Swedish Personas · avgränsat skrivförsök</p>',
             '<h1>Statistik och betydelse tillsammans</h1>',
             '<p>Åtta oförändrade liv skrivs med samma svenska stilguide v1. Till vänster visas den tidigare skrivningen; till höger ett nytt svar där statistikens befintliga tolkningsregler står intill de observationer de gäller. Alla elva textfält och båda listorna återges ordagrant.</p>',
             '<p class="status">', str(len(profiles)), ' av ', str(len(cases)), ' nya porträtt färdiga</p>',
             '<p class="source-id">nvidia/google/gemma-4-31b-it · temperatur 0,7 · 8 192 token svarstak</p></header>',
             '<section id="outcome"><h2>Resultat och beslut</h2><p>', esc(outcome.get('summary', 'Slutlig läsbedömning är ännu inte färdig. Inget påstående om bättre prosa görs.')), '</p>',
             '<p class="notice">Läsbedömningarna görs av Codex under utvecklingen. De är inte mänsklig redaktionell granskning eller ett extra automatiskt bedömningssteg i personas-pipelinen.</p></section>',
             '<section><h2>Den enda ändringen i skrivarunderlaget</h2>',
             '<p>Befintliga svenska betydelser, gränser, tidsfönster och regeltexter behålls. Intilliggande observationer med exakt samma mätuppgifter och regler delar en rubrik. Innehåll och tysta kontrolluppgifter hålls isär och behåller sin ordning. Okända observationsformat återges i sin helhet. Hela statistikunderlaget kan återskapas exakt.</p>',
             '<p>Alla livsanteckningar, relationer, grunduppgifter, arbetsuppgifter, valda detaljer och bakgrundsingångar är oförändrade. Ingen ny tolkning av källor, faktakorrigering, omskrivningsdomare eller uppströmsmodell har tillkommit. Underlagets tidigare motsägelser är kvar.</p>',
             '<p>Detta är en jämförelse med historiska svar på återanvända utvecklingspersoner, inte ett nytt slumpmässigt befolkningsprov eller en säker skattning av metodens effekt. Ett nytt skrivsvar per person tillåts. Avbrott och fel behålls. Produktionens standard ändras inte genom försöket.</p><div class="evidence-links">']
    links = [('manifest.json', 'Försöksmanifest'), ('input_audit.json', 'Kontroll av återställning och oförändrade liv'),
             ('context_budget.json', 'Serverns uppmätta förkontroll'), ('editorial_reading.json', 'Samlad läsbedömning')]
    for name, label in links:
        if (run / name).exists():
            parts += ['<a href="', local_link(run / name, output), '">', label, '</a>']
    plan = Path(__file__).with_name('ADJACENT_STATISTICS_EXPERIMENT_2026-11-29.md')
    parts += ['<a href="', local_link(plan, output), '">Förhandsplan</a></div></section>']
    if outcome.get('pipeline_changes'):
        parts += ['<section><h2>Konsekvenser för produktionspipelinen</h2>']
        for p in outcome['pipeline_changes']:
            parts += ['<p>', esc(p), '</p>']
        parts += ['</section>']
    parts += ['<div class="controls"><label>Vy<select id="view"><option value="compare">Jämför sida vid sida</option><option value="new">Regler intill observationer</option><option value="prior">Tidigare statistikformat</option></select></label>',
              '<label>Person<select id="person-filter"><option value="all">Alla personer</option>']
    for case in cases:
        parts += ['<option value="', esc(case['id']), '">', esc(case['base']['name']), '</option>']
    parts += ['</select></label><label>Textfält<select id="field-filter"><option value="all">Alla elva fält</option>']
    for key, label in FIELDS.items():
        parts += ['<option value="', key, '">', esc(label), '</option>']
    parts += ['</select></label><span id="visible-count" class="inline-count"></span></div>']
    for case in cases:
        ident, base = case['id'], case['base']
        old, current = case['source_profile'], profiles.get(ident)
        parts += ['<article class="person" id="', esc(ident), '" data-person-id="', esc(ident), '"><h2>', esc(base['name']),
                  ' <span class="inline-count">', str(base['age']), ' år · ', esc(base['kommun']), '</span></h2>']
        if current is None:
            parts += ['<p class="notice">Inget färdigt nytt porträtt. Personen finns kvar i jämförelsen.</p>']
        if ident in data['failures']:
            parts += ['<details><summary>Sparat fel</summary><pre>', esc(json.dumps(data['failures'][ident], ensure_ascii=False, indent=2)), '</pre></details>']
        parts += ['<div class="fields">']
        for field, label in FIELDS.items():
            parts += ['<section class="field" data-field="', field, '"><h3>', esc(label), '</h3>',
                      versions(old, current, field=field, baseline_label='Tidigare statistikformat · v1'), '</section>']
        parts += ['</div><details><summary>Kunskaper och intressen — båda listorna</summary>']
        for key, label in LISTS.items():
            parts += ['<h3>', esc(label), '</h3>', versions(old, current, list_key=key, baseline_label='Tidigare statistikformat · v1')]
        parts += ['</details><p class="source-id">', esc(ident), '</p></article>']
    for path, reading in readings:
        parts += ['<section><h2>Läsprotokoll</h2><p>', esc(reading.get('summary', '')), '</p><p><a href="',
                  local_link(path, output), '">Exakta utdrag och källhänvisningar</a></p></section>']
    parts += ['<section><h2>Nya skrivsvar och tokenåtgång</h2><p>', str(totals['responses']), ' mottagna svar · ',
              str(totals['prompt_tokens']), ' indatatoken · ', str(totals['completion_tokens']), ' utdatatoken · ',
              str(totals['total_tokens']), ' totalt.</p><p>Historiska skrivsvar och uppströmskörningar ingår inte. Förbrukning utan mottaget leverantörskvitto kan inte räknas.</p></section>']
    bindings[str(plan)] = sha(plan)
    receipt = {'source_hashes': bindings, 'renderer_sha256': sha(Path(__file__)),
               'visual_helpers_sha256': sha(Path(__file__).with_name('broad_styleguide_report.py')),
               'cohort_ids': [c['id'] for c in cases], 'completed': len(profiles),
               'new_writer_usage': totals, 'scope': 'Writer-only development comparison; no production or population acceptance.'}
    (run / 'report.manifest.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
    parts += ['<footer><a href="report.manifest.json">Visningskvitto</a> · Fiktiva personer och utvecklingsmaterial.</footer></main><script>', SCRIPT, '</script></body></html>']
    output.write_text(''.join(parts), encoding='utf-8')
    return output


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', type=Path, required=True)
    print(render(p.parse_args().run))
