"""Exact paired viewer for the three-person writer-only meaning22 screen."""
import argparse
import json
import os
from pathlib import Path
from urllib.parse import quote

import meaning22_writer_run as runner
from broad_styleguide_report import CSS, EXTRA_CSS, FIELDS, LISTS, SCRIPT, versions, esc

ROOT = runner.ROOT
RESULTS = ROOT/'research/rich_personas/methods/MEANING22_RESULTS_2026-11-29.md'


def render(run):
    run = Path(run).resolve()
    manifest, cases, prompt = runner.frozen_inputs(run)
    profiles = [json.loads(line) for line in (run/'profiles.jsonl').read_text().splitlines() if line.strip()]
    current = {p['id']:p for p in profiles}
    runner.require(len(current) == len(profiles) and set(current) <= set(manifest['ids']), 'Duplicate/foreign profile')
    failures = {f['id']:f for f in runner.read(run/'failures.json')}
    runner.require(set(failures) <= set(manifest['ids']) and not(set(failures)&set(current)), 'Invalid failure ledger')
    runner.require([p['id'] for p in profiles] == [c['id'] for c in cases if c['id'] in current], 'Profile order differs')
    runner.require({p.stem for p in (run/'profiles').glob('*.json')} == set(current), 'Individual profile inventory differs')
    hashes = {}
    def bind(path):
        path = Path(path).resolve()
        hashes[str(path)] = runner.sha(path)
        return path
    def link(path, label):
        return '<a href="'+esc(quote(os.path.relpath(bind(path),run)))+'">'+esc(label)+'</a>'
    for name in ('manifest.json','cases.json','profiles.jsonl','failures.json','summary.json',
                 'experiment_inputs/prompt.txt','experiment_inputs/prompt.provenance.json','experiment_inputs/plan.md'):
        bind(run/name)
    for name in manifest['source_input_hashes']:
        bind(run/'source_snapshot'/name)
    for path in (Path(__file__), Path(runner.__file__), Path(__file__).with_name('broad_styleguide_report.py'),
                 Path(__file__).with_name('gemma_styleguide_report.py')):
        bind(path)
    usage = {'responses':0,'prompt_tokens':0,'completion_tokens':0,'total_tokens':0}
    for case in cases:
        ident = case['id']
        if ident in current:
            raw = runner.verify_receipt(run,case,manifest,prompt)
            expected = runner.profile_for(case,raw,run,manifest)
            runner.require(current[ident] == expected == runner.read(run/'profiles'/(ident+'.json')),
                           'Candidate profile differs from exact receipt: '+ident)
            bind(run/'profiles'/(ident+'.json'))
        for path in sorted((run/'stages'/ident).glob('*.json')):
            bind(path)
            if '.attempt' in path.name:
                envelope = runner.read(path)
                runner.require(path.name == 'prose.attempt1.json' and 'reused_from' not in envelope,
                               'Unexpected new stage/retry/replay')
                runner.require(envelope['receipt']['request'] == runner.candidate_request(case,prompt), 'Unexpected request')
                usage['responses'] += 1
                for key in ('prompt_tokens','completion_tokens','total_tokens'):
                    usage[key] += envelope['receipt'].get('usage',{}).get(key,0)
    runner.require(usage == runner.read(run/'summary.json')['new_writer_usage'], 'Summary usage differs')
    readings = []
    for path in sorted((run/'editorial_reviews').glob('*.json')):
        reading = runner.read(bind(path))
        for relative, expected in reading.get('source_sha256',{}).items():
            runner.require(runner.sha(bind(ROOT/relative)) == expected, 'Reading evidence changed: '+relative)
        readings.append((path,reading))
    provenance = runner.read(run/'experiment_inputs/prompt.provenance.json')
    decision = runner.read(bind(run/'decision.json')) if (run/'decision.json').exists() else None
    if decision is not None:
        runner.require(isinstance(decision,dict) and all(isinstance(decision.get(k),str) and decision[k].strip()
                       for k in ('decision','summary')), 'Decision needs nonempty decision and summary strings')
    baseline = 'Historiskt original · Gemma stilguide v1'
    p = ['<!doctype html><html lang="sv"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
        '<title>Innehållet i en vald detalj · Swedish Personas</title><style>',CSS,EXTRA_CSS,
        'pre{white-space:pre-wrap;overflow-wrap:anywhere}table{width:100%;border-collapse:collapse}td,th{text-align:left;padding:8px;border-bottom:1px solid #d4dbd2}blockquote{margin:12px 0;padding:12px 18px;border-left:3px solid #a3b8a9}',
        '</style></head><body data-view="new"><main><header class="card"><p class="eyebrow">Swedish Personas · separat skrivprov</p>',
        '<h1>Vad blir kvar av en vald detalj?</h1><p>Tre tidigare framtagna liv, ett nytt skrivsvar per person. Läs hela porträtten och växla mellan original, nytt skrivprov och jämförelse. Alla elva fält och båda listorna återges oförändrade.</p>',
        '<p class="status">Endast två meningar i skrivmodellens instruktion har ersatts. Detta är ett utvecklingsprov med historisk jämförelse, inte en ny produktionsversion eller ett representativt befolkningsurval.</p>',
        '<div class="facts"><span class="pill">',str(len(current)),' av 3 färdiga</span><span class="pill">',str(len(failures)),' med sparat fel</span><span class="pill">',str(3-len(current)-len(failures)),' utan slutresultat</span></div>',
        '<p class="muted">',esc(manifest['model']),' · temperatur 0,7 · svarstak 8192 token. Samtliga indata och större livsomständigheter är desamma som i recept 0.21. Inga nya liv, arbeten, egenskapsändringar eller modellbedömningar har skapats.</p>']
    if decision:
        p += ['<aside class="notice" id="decision"><strong>',esc(decision['decision']),'</strong><p>',esc(decision['summary']),
              '</p>',link(run/'decision.json','Sparat beslut'),'</aside>']
    p += ['</header><nav class="nav"><a href="#method">Det avgränsade försöket</a><a href="#reading">Redaktionell läsning och resultat</a></nav>',
        '<div class="controls"><label>Version<select id="view"><option value="new">Nytt skrivprov</option><option value="prior">Historiskt original v1</option><option value="compare">Jämför sida vid sida</option></select></label>',
        '<label>Person<select id="person-filter"><option value="all">Alla personer</option>']
    p += ['<option value="'+esc(c['id'])+'">'+esc(c['base']['name'])+'</option>' for c in cases]
    p += ['</select></label><label>Textfält<select id="field-filter"><option value="all">Alla elva fält</option>']
    p += ['<option value="'+field+'">'+esc(label)+'</option>' for field,label in FIELDS.items()]
    p += ['</select></label><span id="visible-count" class="muted" aria-live="polite"></span></div>']
    for case in cases:
        ident, prior = case['id'],case['source_profile']
        profile = current.get(ident)
        p += ['<article class="person" id="person-',esc(ident),'" data-person-id="',esc(ident),'"><h2>',esc(case['base']['name']),
              '</h2><p class="muted">',esc(case['base']['age']),' år · ',esc(case['base']['kommun']),'</p>']
        if profile is None:
            p += ['<p class="notice">',('Sparat fel; ingen färdig ny text.' if ident in failures else 'Inväntar nytt slutresultat.'),' Personen finns kvar i jämförelsen.</p>']
        if ident in failures:
            p += ['<details><summary>Sparat fel</summary><pre>',esc(json.dumps(failures[ident],ensure_ascii=False,indent=2)),'</pre></details>']
        p += ['<div class="fields">']
        for field,label in FIELDS.items():
            p += ['<section class="field" data-field="',field,'"><h3>',esc(label),'</h3>',versions(prior,profile,field=field,baseline_label=baseline),'</section>']
        p += ['</div><div class="lists">']
        for key,label in LISTS.items():
            p += ['<section><h3>',esc(label),'</h3>',versions(prior,profile,list_key=key,baseline_label=baseline),'</section>']
        p += ['</div><details class="person-footer"><summary>Exakta indata och resultat</summary><p class="evidence-links">',
              link(run/'source_snapshot/profiles'/(ident+'.json'),'Hela ursprungspersonen'),
              link(run/'cases.json','Frysta fall, liv och skrivunderlag')]
        if profile:
            p += [link(run/'profiles'/(ident+'.json'),'Nytt resultat med oförändrat livsunderlag'),
                  link(run/'stages'/ident/'prose.attempt1.json','Exakt nytt modellsvar')]
        p += ['</p></details></article>']
    p += ['<section class="card" id="method"><h2>Vad prövas?</h2><p>Det befintliga produktionsflödet har redan tilldelat källgrundade egenskaper, byggt livsunderlag, fastställt arbetsprofil och valt berättelseprioriteringar. Här återanvänds allt detta exakt, inklusive relationssammanhang och det fullständiga skrivunderlaget. Endast den markerade instruktionen ändras. Den ursprungliga stilguiden och produktionskoden är orörda.</p>',
          '<details><summary>Den exakta ändringen i skrivinstruktionen</summary><h3>Tidigare</h3><pre>',esc(provenance['old']),
          '</pre><h3>I detta skrivprov</h3><pre>',esc(provenance['new']),'</pre></details>',
          '<p>',str(usage['responses']),' nya mottagna skrivsvar · ',str(usage['prompt_tokens']),' indatatoken + ',str(usage['completion_tokens']),
          ' utdatatoken = ',str(usage['total_tokens']),' token. Historiska original och deras tidigare modellkostnad ingår inte i denna summa.</p>',
          '<p class="muted">Ett svar per fall kan visa en användbar riktning, men isolerar inte effekten från stokastisk variation. Inga schema-, språk- eller kvalitetsomtag görs; misslyckade och ofullständiga svar behålls.</p>',
          '<p class="evidence-links">',link(run/'experiment_inputs/plan.md','Förhandsplan'),link(run/'experiment_inputs/prompt.txt','Full skrivinstruktion'),
          link(run/'experiment_inputs/prompt.provenance.json','Ändringens ursprung'),link(run/'manifest.json','Fryst försöksdeklaration'),
          link(run/'summary.json','Utfall och ny användning'),'</p></section>',
          '<section class="card" id="reading"><h2>Redaktionell läsning och resultat</h2><p>Bedömningarna nedan är sparade redaktionella läsningar av Codex. De är separata från biografierna och från de tekniska proven av filernas överensstämmelse.</p>']
    if not readings:
        p += ['<p class="notice">Ingen redaktionell läsning finns sparad ännu. Ingen förbättring eller acceptans påstås.</p>']
    for path,reading in readings:
        for person in reading.get('profiles',[]):
            p += ['<h3>',esc(person.get('name',person['id'])),'</h3><p>',esc(person['whole_portrait_judgment']),
                  '</p><details><summary>Konkreta iakttagelser och belägg</summary>']
            for finding in person.get('findings',[]):
                p += ['<p><strong>',esc(finding['kind']),'</strong> · ',esc(finding['claim']),'</p>']
                for ref in finding.get('evidence',[]):
                    if 'quote' in ref:
                        p += ['<blockquote>',esc(ref['quote']),'</blockquote>']
            p += ['<p>',link(path,'Full läsning med exakta källvägar'),'</p></details>']
    for path,label in ((RESULTS,'Samlat resultat och nästa beslut'),(run/'editorial_review_audit.json','Kontroll av läsningarnas belägg'),
                       (run/'execution_audit.json','Kontroll av körning och frysta indata')):
        if path.exists():
            p += ['<p>',link(path,label),'</p>']
    p += ['</section></main><script>',SCRIPT,'</script></body></html>']
    report = run/'report.html'
    report.write_text(''.join(p))
    sidecar = {'version':'meaning22-paired-report-0.1','report_sha256':runner.sha(report), 'source_sha256':hashes,
               'expected_people':3,'completed_people':len(current),'failed_people':len(failures),
               'scope':'Exact paired display and saved editorial readings; no causal or population acceptance.'}
    runner.pipeline.write_json(run/'report.manifest.json',sidecar)
    return sidecar


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path,required=True)
    args = parser.parse_args()
    result = render(args.run)
    print(json.dumps({k:v for k,v in result.items() if k!='source_sha256'}))
