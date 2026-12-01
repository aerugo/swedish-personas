"""Paired, read-only viewer for the complete-portrait demonstration experiment."""
import argparse
import json
from pathlib import Path

from broad_styleguide_report import (CSS, EXTRA_CSS, FIELDS, LISTS, SCRIPT, esc,
                                    local_link, read, sha, versions)
from canonical_brief_report import require, usage

ROOT = Path(__file__).resolve().parents[3]


def verify_reading(path, run, bindings):
    reading = read(path)
    hashes = reading.get("profiles_jsonl_sha256", {})
    for arm, expected in hashes.items():
        require(sha(run / "arms" / arm / "profiles.jsonl") == expected,
                "Reading refers to different profiles: " + arm)
    for binding in reading.get("source_bindings", {}).values():
        source = Path(binding["path"])
        if not source.is_absolute():
            source = ROOT / source
        require(sha(source) == binding["sha256"], "Reading source changed: " + str(source))
        bindings[str(source)] = binding["sha256"]
    bindings[str(path)] = sha(path)
    return reading


def render(run):
    run = Path(run).resolve()
    output = run / "report.html"
    manifest = read(run / "manifest.json")
    cases = read(run / "cases.json")
    ids = [c["id"] for c in cases]
    require(len(ids) == len(set(ids)), "Duplicate cases")
    arms = {}
    bindings = {}
    totals = {}
    for arm in ("control", "demonstration"):
        root = run / "arms" / arm
        path = root / "profiles.jsonl"
        profiles = [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []
        arms[arm] = {p["id"]: p for p in profiles}
        require(len(profiles) == len(arms[arm]), "Duplicate arm profiles")
        require(set(arms[arm]) <= set(ids), "Foreign profile")
        for case in cases:
            p = arms[arm].get(case["id"])
            if p is None:
                continue
            require(set(p["texts"]) == set(FIELDS), "Incorrect field set")
            for key in ("base", "selected_components", "life_record", "narrative_selection",
                        "work_record", "established_work", "entrypoint_plan"):
                require(p.get(key) == case["source_profile"].get(key), "Changed source: " + key)
        receipts = sorted((root / "stages").glob("*/prose.attempt*.json"))
        totals[arm] = usage(receipts)
        for path in root.rglob("*.json*"):
            if path.is_file():
                bindings[str(path)] = sha(path)
    for path in run.glob("*.json*"):
        if path.name not in ("report.manifest.json", "report.static_qa.json"):
            bindings[str(path)] = sha(path)
    outcome_path = run / "editorial_reading.json"
    outcome = verify_reading(outcome_path, run, bindings) if outcome_path.exists() else {}
    extra = "pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px}.table-wrap{overflow-x:auto}th,td{text-align:left;padding:7px 12px 7px 0}details{margin:16px 0}.source-id{overflow-wrap:anywhere}"
    parts = ['<!doctype html><html lang="sv"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
             '<title>Hela porträtt som stilförebilder · Swedish Personas</title><style>', CSS, EXTRA_CSS, extra,
             '</style><body data-view="compare"><main><header><p class="eyebrow">Swedish Personas · skrivförsök</p>',
             '<h1>Hela porträtt som stilförebilder</h1>',
             '<p>Åtta personer, två nya skrivningar var. Båda använder samma fullständiga personunderlag och svensk stilguide v1. Till höger får Gemma dessutom två fullständiga, särskilt författade exempel som visar hur ett liv kan utvecklas över elva fält. Alla texter återges ordagrant.</p>',
             '<p>Exemplen är fiktion för att visa skrivsätt. Deras personer, egenskaper och händelser är inga statistiska underlag och ska inte föras över till de nya biografierna. Ingen livsgenerering, urvalsändring eller faktakorrigering görs i försöket.</p>',
             '<p class="status">Kontroll: ', str(len(arms['control'])), ' av ', str(len(ids)),
             ' · Med exempel: ', str(len(arms['demonstration'])), ' av ', str(len(ids)), '</p>',
             '<p class="source-id">nvidia/google/gemma-4-31b-it · temperatur 0,7 · båda svarstaken 4 096 token</p></header>']
    parts += ['<section id="outcome"><h2>Resultat</h2><p>', esc(outcome.get('summary', 'Läsbedömningen är ännu inte färdig. Inga kvalitetsanspråk görs här.')), '</p>',
              '<p class="notice">Bedömningarna görs av Codex i detta utvecklingsarbete. De är inte mänsklig redaktionell granskning eller ett extra bedömningssteg i personas-pipelinen. Tekniska kontroller fastställer inte litterär kvalitet.</p></section>',
              '<section><h2>Vad som prövas</h2><p>Detta isolerar tillägget av fullständiga exempel i systeminstruktionen. Samma åtta arkiverade användarmeddelanden återanvänds exakt i båda versionerna. Varje person får ett svar per version; fel och avbrutna svar behålls. Tidigare försök med korta exempel ändrade också urval och representation.</p>',
              '<p>Den observerade servergränsen är 32 768 token totalt. För att få plats med exemplen får båda nya versionerna ett svarstak på 4 096 i stället för produktionens 8 192. Därför är kontrollen också ny. Livsunderlag och äldre kvitton är historiska; bara de nya skrivsvaren ingår i tabellen nedan. Detta lilla stokastiska försök visar inte en säker effekt i befolkningen.</p>',
              '<div class="evidence-links">']
    for path, label in [(run / 'manifest.json', 'Försöksmanifest'), (run / 'cases.json', 'Frysta personer'),
                        (run / 'input_audit.json', 'Kontroll av indata'),
                        (run / 'input_and_contamination_audit.json', 'Fullständig kontroll och granskning av kopierade exempelfakta'),
                        (outcome_path, 'Samlad läsbedömning'),
                        (run / 'writer_styleguide_full_examples_v1.provenance.json', 'Exemplens fiktiva ursprung'),
                        (Path(__file__).with_name('FULL_DEMONSTRATION_EXPERIMENT_2026-11-29.md'), 'Förhandsplan och läskriterier')]:
        if path.exists():
            parts += ['<a href="', local_link(path, output), '">', label, '</a>']
    parts += ['</div></section>']
    prompt_path = run / 'writer_styleguide_full_examples_v1.txt'
    if prompt_path.exists():
        bindings[str(prompt_path)] = sha(prompt_path)
        parts += ['<details id="guide"><summary>Hela stilinstruktionen med båda exemplen</summary><pre>',
                  esc(prompt_path.read_text()), '</pre></details>']
    if outcome.get('pipeline_changes'):
        parts += ['<section><h2>Konsekvenser för produktionspipelinen</h2>']
        for paragraph in outcome['pipeline_changes']:
            parts += ['<p>', esc(paragraph), '</p>']
        parts += ['</section>']
    parts += ['<div class="controls"><label>Vy<select id="view"><option value="compare">Jämför sida vid sida</option><option value="new">Med fullständiga exempel</option><option value="prior">Ny kontroll · v1</option></select></label>',
              '<label>Person<select id="person-filter"><option value="all">Alla personer</option>']
    for case in cases:
        parts += ['<option value="', esc(case['id']), '">', esc(case['base']['name']), '</option>']
    parts += ['</select></label><label>Textfält<select id="field-filter"><option value="all">Alla elva fält</option>']
    for field, label in FIELDS.items():
        parts += ['<option value="', field, '">', esc(label), '</option>']
    parts += ['</select></label><span id="visible-count" class="inline-count"></span></div>']
    for case in cases:
        ident = case['id']; base = case['base']
        control, demo = (arms[a].get(ident) for a in ('control', 'demonstration'))
        parts += ['<article class="person" id="', esc(ident), '" data-person-id="', esc(ident), '"><h2>', esc(base['name']),
                  ' <span class="inline-count">', str(base['age']), ' år · ', esc(base['kommun']), '</span></h2>']
        if control is None or demo is None:
            parts += ['<p class="notice">Ett eller båda resultaten saknas. Personen behålls i jämförelsen.</p>']
        parts += ['<div class="fields">']
        for field, label in FIELDS.items():
            parts += ['<section class="field" data-field="', field, '"><h3>', esc(label), '</h3>',
                      versions(control, demo, field=field, baseline_label='Ny kontroll · stilguide v1'), '</section>']
        parts += ['</div><details><summary>Kunskaper och intressen — båda listorna</summary>']
        for key, label in LISTS.items():
            parts += ['<h3>', esc(label), '</h3>', versions(control, demo, list_key=key, baseline_label='Ny kontroll · stilguide v1')]
        parts += ['</details><details><summary>Gemensamt livsunderlag och arbetsprofil</summary><pre>',
                  esc(json.dumps({k: case['source_profile'].get(k) for k in ('life_record', 'established_work', 'entrypoint_plan')}, ensure_ascii=False, indent=2)),
                  '</pre></details><p class="source-id">', esc(ident), '</p></article>']
    parts += ['<section><h2>Nya skrivsvar och tokenåtgång</h2><div class="table-wrap"><table><thead><tr><th>Version</th><th>Svar</th><th>Indata</th><th>Utdata</th><th>Totalt</th></tr></thead><tbody>']
    for arm, label in [('control', 'Ny kontroll · v1'), ('demonstration', 'V1 med fullständiga exempel')]:
        parts += ['<tr><td>', label, '</td>']
        for key in ('responses', 'prompt_tokens', 'completion_tokens', 'total_tokens'):
            parts += ['<td>', str(totals[arm][key]), '</td>']
        parts += ['</tr>']
    parts += ['</tbody></table></div><p>Uppgifterna kommer från sparade leverantörssvar. Förbrukning utan ett mottaget kvitto kan inte beräknas. Historiska uppströmskörningar ingår inte.</p></section>']
    for path in sorted(run.glob('reading*.json')):
        reading = verify_reading(path, run, bindings)
        if reading.get('summary'):
            parts += ['<p>', esc(reading['summary']), '</p>']
        parts += ['<p><a href="', local_link(path, output), '">', esc(path.stem), ' — exakta exempel och avgränsningar</a></p>']
    receipt = {'source_hashes': bindings, 'renderer_sha256': sha(Path(__file__)), 'new_writer_usage': totals,
               'visual_helpers_sha256': sha(Path(__file__).with_name('broad_styleguide_report.py')),
               'cohort_ids': ids, 'completed': {a: len(p) for a, p in arms.items()},
               'scope': 'Paired experimental writers; no production acceptance or population claim.'}
    (run / 'report.manifest.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
    parts += ['<footer><a href="report.manifest.json">Visningskvitto</a> · Fiktiva personer och utvecklingsmaterial.</footer></main><script>', SCRIPT, '</script></body></html>']
    output.write_text(''.join(parts), encoding='utf-8')
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True, type=Path)
    print(render(parser.parse_args().run))
