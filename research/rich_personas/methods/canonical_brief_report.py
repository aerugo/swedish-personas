"""Read-only paired report for canonical versus full writer input.

All declared people remain visible, including pending/failed outputs. The broad
report loader verifies actual writer receipts; this renderer adds explicit
historical-input and usage boundaries without changing any generated text.
"""
import argparse
import hashlib
import json
from pathlib import Path

from broad_styleguide_report import (CSS, EXTRA_CSS, FIELDS, LISTS, SCRIPT, esc,
                                    load, local_link, read, sha, versions)

ROOT = Path(__file__).resolve().parents[3]


def usage(paths):
    result = {"responses": 0, "prompt_tokens": 0, "completion_tokens": 0,
              "total_tokens": 0, "responses_without_complete_usage": 0}
    for path in paths:
        receipt = read(path)["receipt"]
        result["responses"] += 1
        values = receipt.get("usage") or {}
        if not all(type(values.get(k)) is int and values[k] >= 0 for k in
                   ("prompt_tokens", "completion_tokens", "total_tokens")):
            result["responses_without_complete_usage"] += 1
        for key in ("prompt_tokens", "completion_tokens", "total_tokens"):
            if type(values.get(key)) is int and values[key] >= 0:
                result[key] += values[key]
    return result


def require(condition, message):
    if not condition:
        raise ValueError(message)


def render(run, output=None):
    data = load(run)
    run, manifest, cases, profiles = data["run"], data["manifest"], data["cases"], data["profiles"]
    output = Path(output).resolve() if output else run / "report.html"
    require(manifest.get("writer_brief") == "canonical" and manifest.get("stage_scope") == "writer_only",
            "This report expects a declared canonical writer-only experiment")
    require(manifest["writer_contract"]["prompt_sha256"] ==
            manifest["source_generation_contract"]["writer_contract"]["prompt_sha256"],
            "Comparison changes the writer system prompt")
    bindings = {str(run / name): sha(run / name) for name in
                ("manifest.json", "cases.json", "prompts.json", "sampled.json", "registry.json", "input_audit.json")}
    for name in ("profiles.jsonl", "failures.json", "failure_events.jsonl", "summary.json"):
        if (run / name).exists():
            bindings[str(run / name)] = sha(run / name)
    for relative, expected in manifest["source_input_hashes"].items():
        path = run / "source_snapshot" / relative
        require(sha(path) == expected, "Historical source snapshot changed: " + relative)
        bindings[str(path)] = expected
    for case in cases:
        prior = case["source_profile"]
        current = profiles.get(case["id"])
        if current:
            for key in ("base", "initial_components", "selected_components", "life_record",
                        "narrative_selection", "work_record", "established_work", "entrypoint_plan"):
                require(current[key] == prior[key], "Comparison changed fixed input: " + case["id"] + " / " + key)
            bindings[str(run / "profiles" / (case["id"] + ".json"))] = sha(run / "profiles" / (case["id"] + ".json"))
    new_receipts = sorted((run / "stages").glob("*/prose.attempt*.json"))
    historical_receipts = sorted((run / "source_snapshot" / "stages").glob("*/prose.attempt*.json"))
    require(all(not read(path).get("reused_from") for path in new_receipts),
            "New writer receipts include cross-run replay; report scope must be revised")
    for path in (run / "stages").glob("*/*.json"):
        bindings[str(path)] = sha(path)
    new_usage, old_usage = usage(new_receipts), usage(historical_receipts)
    outcome = read(run/'editorial_reading.json') if (run/'editorial_reading.json').exists() else None
    if outcome:
        require(outcome.get('profiles_jsonl_sha256')==sha(run/'profiles.jsonl'), 'Outcome refers to other profiles')
    failed = sum(c["id"] not in profiles and c["id"] in data["failures"] for c in cases)
    pending = len(cases) - len(profiles) - failed
    title = "Samma liv, annat skrivarunderlag"
    extra = "pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px}.table-wrap{overflow-x:auto}th,td{text-align:left;padding:7px 12px 7px 0}details{margin:16px 0}.source-id{overflow-wrap:anywhere}"
    parts = ['<!doctype html><html lang="sv"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
        '<title>',title,' · Swedish Personas</title><style>',CSS,EXTRA_CSS,extra,
        '</style><body data-view="compare"><main><header><p class="eyebrow">Swedish Personas · utvecklingsprov</p><h1>',title,'</h1>',
        '<p>Alla åtta personer skrivs om med samma Gemma-modell och oförändrad svensk stilguide v1. Till vänster visas skrivningen från det fullständiga underlaget; till höger skrivningen från en kanonisk brief. Alla elva textfält och båda listorna återges ordagrant.</p>',
        '<p>Liv, komponentvärden, arbetsprofiler, berättelseurval och bakgrundsingångar är oförändrade. Det nya försöket ändrar hur samma uppgifter presenteras för skribenten. Repetitiva granskningsuppgifter och vissa återgivna fakta ersätts med hänvisningar; berättelsematerialets text finns kvar. Detta är ett nytt stokastiskt skrivprov, inte en uppmätt effekt av komprimering.</p>',
        '<p class="notice">Färdiga fält och korrekta kvitton betyder inte godkänd prosa. Läsbedömningarna nedan skiljer styrkor, stilavvägningar och faktafel. Inga tidigare lässlutsatser återanvänds som bedömning av de nya texterna.</p>',
        '<p class="status">',str(len(profiles)),' av ',str(len(cases)),' färdiga · ',str(failed),' med sparat fel · ',str(pending),' utan slutresultat</p>',
        '<p class="source-id">',esc(manifest['model']),' · ',str(manifest['max_tokens']),' token svarstak · temperatur ',str(manifest['temperature']),'</p></header>']
    if outcome:
        parts += ['<section id="outcome"><h2>Utfall och nästa beslut</h2><p>',esc(outcome.get('summary','')),
                  '</p><p><a href="',local_link(run/'editorial_reading.json',output),'">Läs den samlade bedömningen med avgränsningar</a></p></section>']
    parts += [
        '<section><h2>Försökets avgränsning</h2><p>Bara skrivsteget körs här. Statistikurval, klassificering, familj, livsanteckningar och arbetsuppgifter kommer från den föregående kompletta körningen. Mappen <code>source_snapshot</code> innehåller historiska indata och kvitton; de är inte nya modellkörningar. Ursprungliga fel i livsunderlaget är kvar och kan fortfarande påverka skrivningen.</p>',
        '<p>En kortare JSON-representation garanterar varken ett rikare porträtt eller bättre faktabevarande. Korta och långa liv får lika mycket uppmärksamhet i granskningen; längd och detaljantal är inga kvalitetsbetyg. Inget extra modellomdöme har beställts.</p>',
        '<div class="evidence-links"><a href="',local_link(Path(manifest['baseline_run'])/'report.html',output),'">Rapport för jämförelseversionen</a><a href="',local_link(run/'input_audit.json',output),'">Kontroll av oförändrade indata</a><a href="',local_link(run/'cases.json',output),'">Båda frysta skrivarunderlagen</a></div></section>',
        '<div class="controls"><label>Vy<select id="view"><option value="compare">Jämför sida vid sida</option><option value="new">Kanonisk brief</option><option value="prior">Fullständigt underlag</option></select></label>',
        '<label>Person<select id="person-filter"><option value="all">Alla åtta personer</option>']
    for case in cases:
        parts += ['<option value="',esc(case['id']),'">',esc(case['base']['name']),'</option>']
    parts += ['</select></label><label>Textfält<select id="field-filter"><option value="all">Alla elva fält</option>']
    for field,label in FIELDS.items():
        parts += ['<option value="',field,'">',esc(label),'</option>']
    parts += ['</select></label><span id="visible-count" class="inline-count"></span></div>']
    for case in cases:
        ident = case['id']; old = case['source_profile']; current = profiles.get(ident)
        parts += ['<article class="person" id="',esc(ident),'" data-person-id="',esc(ident),'"><h2>',esc(case['base']['name']),
            ' <span class="inline-count">',str(case['base']['age']),' år · ',esc(case['base']['kommun']),'</span></h2>']
        if current is None:
            parts += ['<p class="notice">', 'Sparat fel; ingen färdig ny biografi.' if ident in data['failures'] else 'Ingen färdig ny biografi finns ännu.',
                      ' Personen ligger kvar i redovisningen.</p>']
        if ident in data['failures']:
            parts += ['<details><summary>Sparade fel</summary><pre>',esc(json.dumps(data['failures'][ident],ensure_ascii=False,indent=2)),'</pre></details>']
        parts += ['<div class="fields">']
        for field,label in FIELDS.items():
            parts += ['<section class="field" data-field="',field,'"><h3>',esc(label),'</h3>',
                      versions(old,current,field=field,baseline_label='Fullständigt underlag · stilguide v1'),'</section>']
        parts += ['</div><details><summary>Kunskaper och intressen — båda listorna</summary>']
        for key,label in LISTS.items():
            parts += ['<h3>',esc(label),'</h3>',versions(old,current,list_key=key,baseline_label='Fullständigt underlag · stilguide v1')]
        parts += ['</details><details><summary>Gemensamt livsunderlag, arbetsprofil och bakgrundsingång</summary><p>Detta underlag är identiskt i båda skrivningarna. Statistiska tilldelningar och modellens fiktiva tillägg har olika ursprung.</p><pre>',
                  esc(json.dumps({k:old.get(k) for k in ('life_record','established_work','entrypoint_plan')},ensure_ascii=False,indent=2)),
                  '</pre></details><p class="source-id">',esc(ident),'</p><div class="evidence-links"><a href="',
                  local_link(run/'source_snapshot'/'profiles'/(ident+'.json'),output),'">Historisk komplett personpost</a>']
        if current:
            parts += ['<a href="',local_link(run/'profiles'/(ident+'.json'),output),'">Ny personpost</a>']
        parts += ['</div></article>']
    parts += ['<section><h2>Läsning av detta skrivprov</h2>']
    reading_found = False
    for name,label in [('reading_first4_vs_full.json','Martin, Yvonne, Asha och Christoffer'),
                       ('reading_last4.json','Rickard, Fredrik, Erik och Liam'),
                       ('editorial_reading.json','Samlad bedömning')]:
        path = run/name
        if not path.exists():
            continue
        reading_found = True
        reading = read(path)
        for binding in reading.get('source_bindings',{}).values():
            source = Path(binding['path'])
            if not source.is_absolute():
                source = ROOT/source
            require(sha(source)==binding['sha256'],'Reading source changed: '+str(source))
            bindings[str(source)] = binding['sha256']
        if reading.get('profiles_jsonl_sha256'):
            require(reading['profiles_jsonl_sha256']==sha(run/'profiles.jsonl'),'Reading refers to a different new profile set')
        bindings[str(path)] = sha(path)
        summary = reading.get('summary')
        parts += ['<h3>',label,'</h3>']
        if isinstance(summary,str):
            parts += ['<p>',esc(summary),'</p>']
        parts += ['<p><a href="',local_link(path,output),'">Läs protokollet med exakta citat och ursprung</a></p>']
    if not reading_found:
        parts += ['<p>Ingen slutlig läsbedömning finns ännu. Rapporten visar resultaten utan något påstående om förbättring.</p>']
    audit_path = run/'usage_and_output.json'
    if audit_path.exists():
        bindings[str(audit_path)] = sha(audit_path)
        parts += ['<p><a href="',local_link(audit_path,output),'">Kontroll av tokenåtgång, frysta indata och textfält</a></p>']
    parts += ['</section><section><h2>Historisk och ny tokenåtgång</h2><p>Den första raden avser bara de sparade skrivsvaren bakom jämförelsetexterna. Den andra avser nya skrivsvar i detta försök, inklusive eventuella formatomtag. Historiska kvitton räknas inte som ny inferens. Hela det tidigare experimentets arbete, livsgenerering och omtag ingår inte i jämförelseraden.</p>',
              '<div class="table-wrap"><table id="writer-usage"><thead><tr><th>Omfattning</th><th>Svar</th><th>Indata</th><th>Utdata</th><th>Totalt</th></tr></thead><tbody>']
    for label,totals in [('Historiska skrivsvar · fullständigt underlag',old_usage),('Nya skrivsvar · kanonisk brief',new_usage)]:
        parts += ['<tr><td>',label,'</td>']
        for key in ('responses','prompt_tokens','completion_tokens','total_tokens'):
            parts += ['<td>',format(totals[key],',').replace(',',' '),'</td>']
        parts += ['</tr>']
    parts += ['</tbody></table></div><p class="muted">Tokenuppgifter kommer från sparade leverantörssvar. Saknad användning och serverförbrukning utan ett sparat svar kan inte räknas. Historiska svar utan komplett tokenuppgift: ',
              str(old_usage['responses_without_complete_usage']),'; nya: ',str(new_usage['responses_without_complete_usage']),'.</p></section>']
    baseline_report = Path(manifest['baseline_run'])/'report.html'
    if baseline_report.exists():
        bindings[str(baseline_report)] = sha(baseline_report)
    receipt_path = output.with_suffix('.manifest.json')
    receipt = {'purpose':'All declared source lives, full eleven fields and both lists; no inference or grading',
        'run':str(run),'baseline':manifest['baseline_run'],'cohort_ids':[c['id'] for c in cases],
        'completed':len(profiles),'failed':failed,'pending':pending,
        'historical_writer_usage':old_usage,'new_writer_usage':new_usage,
        'historical_receipts_are_new_inference':False,'source_hashes':bindings,
        'renderer_sha256':sha(Path(__file__)),'visual_helpers_sha256':sha(Path(__file__).with_name('broad_styleguide_report.py'))}
    receipt_path.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    parts += ['<footer><p><a href="',local_link(receipt_path,output),'">Visningskvitto med kontrollsummor</a>. Fiktiva personer och utvecklingsmaterial; ingen kvalitet eller befolkningsrepresentativitet är certifierad.</p></footer></main><script>',SCRIPT,'</script></body></html>']
    output.write_text(''.join(parts),encoding='utf-8')
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--output',type=Path)
    args = parser.parse_args()
    print(render(args.run,args.output))
