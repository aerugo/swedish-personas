"""Render the complete Gemma style-guide pilot; no inference or quality grading."""
import argparse
import hashlib
import html
import json
import os
from pathlib import Path

from writer_structure_report import FIELDS


CSS = """
:root{font:17px/1.7 system-ui,sans-serif;color:#263c39;background:#f3f1e9}
*{box-sizing:border-box}body{margin:0}main{max-width:1160px;margin:auto;padding:36px}
h1,h2,h3{line-height:1.22}h1,h2{font-family:Georgia,serif}h1{font-size:44px;margin:14px 0 24px}h2{font-size:30px}h3{font-size:19px}
p{margin:0 0 16px}a{color:#216851;overflow-wrap:anywhere}section,.person{margin:0 0 24px}
.card,.person{background:#fffefa;border:1px solid #d4dbd2;border-radius:14px;padding:30px}
.eyebrow{font-size:12px;font-weight:750;letter-spacing:.13em;text-transform:uppercase;color:#3d7162}
.status{color:#8c481e;font-weight:700}.muted{color:#566960;font-size:14px}.facts{display:flex;flex-wrap:wrap;gap:8px;margin:20px 0}
.pill{background:#eaf0e7;border-radius:20px;padding:4px 12px;font-size:14px}.nav{display:flex;gap:18px;flex-wrap:wrap;padding:10px 0 24px}
.fields{display:grid;grid-template-columns:1fr 1fr;gap:26px 34px}.field{margin:0;border-top:1px solid #dde1d8;padding-top:14px;min-width:0}
.field:first-child{grid-column:1/-1}.field h3{margin:0 0 10px}.text{white-space:pre-wrap;overflow-wrap:anywhere}
.person>h2{margin:0 0 8px}.lists{display:grid;grid-template-columns:1fr 1fr;gap:24px;border-top:1px solid #dde1d8;margin-top:26px}
li{margin:5px 0}details{margin:18px 0}summary{cursor:pointer;font-weight:650}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:13px;line-height:1.6;background:#f1f3ed;padding:18px;border-radius:8px}
.table-wrap{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14px}th,td{border-bottom:1px solid #d4dbd2;padding:10px;text-align:left;vertical-align:top;overflow-wrap:anywhere}
.model{max-width:300px}code{overflow-wrap:anywhere}section,article{scroll-margin-top:20px}
@media(max-width:700px){main{padding:16px}.card,.person{padding:21px}.fields,.lists{grid-template-columns:1fr;gap:20px}h1{font-size:34px}h2{font-size:27px}.model{max-width:170px}}
@media print{main{padding:0}.nav{display:none}.field{break-inside:avoid}details[open]{display:block}}
"""


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(",", ":")).encode()).hexdigest()


def esc(value):
    return html.escape(str(value), quote=True)


def valid_id(ident):
    return isinstance(ident, str) and ident and Path(ident).name == ident and ident not in (".", "..")


def usage_rows(run, cases, manifest, profiles, prompts):
    rows, hashes = [], {}
    for case in cases:
        ident = case["id"]
        paths = sorted((run / "stages" / ident).glob("prose.attempt*.json"))
        totals = {"prompt_tokens": 0, "completion_tokens": 0}
        missing, models, budgets = 0, set(), set()
        for path in paths:
            data = read(path)
            hashes[str(path.relative_to(run))] = sha(path)
            receipt = data.get("receipt")
            if not isinstance(receipt, dict):
                missing += 1
                continue
            request = receipt.get("request", {})
            if receipt.get("model") != manifest["model"] or request.get("model") != manifest["model"]:
                raise ValueError("Receipt model differs from manifest: " + ident)
            messages = request.get('messages', [])
            if (len(messages) < 2 or messages[0] != {'role': 'system', 'content': prompts['writer']} or
                    messages[1].get('role') != 'user' or json.loads(messages[1].get('content', 'null')) != case['payload'] or
                    request.get('max_tokens') != manifest['max_tokens'] or request.get('temperature') != manifest['temperature']):
                raise ValueError('Receipt prompt, case input or decoding settings differ from the frozen run: ' + ident)
            models.add(receipt["model"])
            budgets.add(request.get("max_tokens"))
            usage = receipt.get("usage") or {}
            if any(type(usage.get(k)) is not int or usage[k] < 0 for k in totals):
                missing += 1
            else:
                for key in totals:
                    totals[key] += usage[key]
        if ident in profiles:
            final_path = run / "stages" / ident / "prose.json"
            result = read(final_path)
            hashes[str(final_path.relative_to(run))] = sha(final_path)
            if result.get("model") != manifest["model"] or not paths:
                raise ValueError("Completed profile has no matching saved model stage: " + ident)
            expected = result["result"]
            profile = profiles[ident]
            if ({field: expected["texter"][label] for field, label in FIELDS.items()} != profile["texts"] or
                    expected["kunskaper"] != profile["skills_and_expertise_list"] or
                    expected["intressen"] != profile["hobbies_and_interests_list"]):
                raise ValueError("Profile text or lists differ from the saved writer result: " + ident)
        rows.append({"id": ident, "name": case["base"]["name"], "attempts": len(paths),
                     "models": sorted(models), "budgets": sorted(budgets, key=str),
                     "usage_unknown_attempts": missing, **totals})
    return rows, hashes


def load(run):
    manifest, cases, prompts = [read(run / name) for name in ("manifest.json", "cases.json", "prompts.json")]
    if manifest.get("recipe") not in ("gemma-swedish-style-guide-diagnostic-v1", "gemma-swedish-style-guide-diagnostic-v2"):
        raise ValueError("Unsupported experiment; this report's explanatory text must match its manifest")
    ids = [case.get("id") for case in cases]
    if any(not valid_id(i) for i in ids) or len(set(ids)) != len(ids) or len(ids) != manifest["expected_n"]:
        raise ValueError("Invalid, duplicate or incomplete case IDs")
    if digest(cases) != manifest["cases_sha256"]:
        raise ValueError("Cases differ from the frozen manifest")
    if hashlib.sha256(prompts["writer"].encode()).hexdigest() != manifest["prompt_sha256"]:
        raise ValueError("Prompt differs from the frozen manifest")
    values = [json.loads(line) for line in (run / "profiles.jsonl").read_text().splitlines() if line.strip()]
    profiles = {p["id"]: p for p in values}
    if len(profiles) != len(values) or set(profiles) - set(ids):
        raise ValueError("Duplicate or unplanned output IDs")
    for case in cases:
        profile = profiles.get(case["id"])
        if profile is None:
            continue
        if profile["base"] != case["base"] or set(profile["texts"]) != set(FIELDS):
            raise ValueError("Changed base or incomplete eleven-field profile: " + case["id"])
        if any(not isinstance(v, str) or not v.strip() for v in profile["texts"].values()):
            raise ValueError("Empty or invalid biography text")
        for key in ("skills_and_expertise_list", "hobbies_and_interests_list"):
            if not isinstance(profile.get(key), list) or not profile[key] or not all(isinstance(v, str) and v.strip() for v in profile[key]):
                raise ValueError("Missing or invalid skill/interest list")
    reading_path = run / "editorial_reading.json"
    reading = read(reading_path) if reading_path.exists() else None
    hashes = {name: sha(run / name) for name in ("manifest.json", "cases.json", "prompts.json", "profiles.jsonl")}
    if reading is not None:
        if reading.get("profiles_jsonl_sha256") != hashes["profiles.jsonl"]:
            raise ValueError("Editorial reading is not bound to these displayed profiles")
        for relative, expected in reading.get("input_hashes", {}).items():
            if Path(relative).is_absolute() or ".." in Path(relative).parts or sha(run / relative) != expected:
                raise ValueError("Editorial evidence hash mismatch: " + relative)
        hashes["editorial_reading.json"] = sha(reading_path)
    if (run / 'input_audit.json').exists():
        audit = read(run / 'input_audit.json')
        if audit.get('cases_sha256') != hashes['cases.json']:
            raise ValueError('Input audit does not match the displayed cases')
        hashes['input_audit.json'] = sha(run / 'input_audit.json')
    usage, receipt_hashes = usage_rows(run, cases, manifest, profiles, prompts)
    hashes.update(receipt_hashes)
    return manifest, cases, prompts, profiles, reading, usage, hashes


def render(run, prior_run=None, code_checks=None):
    run = Path(run).resolve()
    manifest, cases, prompts, profiles, reading, usage, hashes = load(run)
    version_two = manifest['recipe'] == 'gemma-swedish-style-guide-diagnostic-v2'
    baseline_link = None
    baseline_status = 'Tidigare skrivprov; bedömningen framgår av den länkade rapporten.'
    if manifest.get('baseline_run') and manifest.get('baseline_profiles_sha256'):
        baseline = Path(manifest['baseline_run'])
        if not baseline.is_absolute() or baseline.resolve() == run or sha(baseline / 'profiles.jsonl') != manifest['baseline_profiles_sha256']:
            raise ValueError('Baseline profile hash or path mismatch')
        if manifest.get('baseline_cases_sha256') and sha(baseline / 'cases.json') != manifest['baseline_cases_sha256']:
            raise ValueError('Baseline case hash mismatch')
        if (baseline / 'report.html').exists():
            baseline_link = os.path.relpath(baseline / 'report.html', run)
            hashes['linked_baseline'] = {'profiles_sha256': sha(baseline / 'profiles.jsonl'),
                                         'report_sha256': sha(baseline / 'report.html')}
            if (baseline / 'editorial_reading.json').exists():
                baseline_reading = read(baseline / 'editorial_reading.json')
                if baseline_reading.get('profiles_jsonl_sha256') != manifest['baseline_profiles_sha256']:
                    raise ValueError('Baseline editorial reading does not match the linked profiles')
                baseline_status = baseline_reading.get('report_status_sv') or baseline_reading.get('summary') or baseline_status
                if not isinstance(baseline_status, str):
                    raise ValueError('Baseline editorial status must be text')
                hashes['linked_baseline']['editorial_reading_sha256'] = sha(baseline / 'editorial_reading.json')
    if version_two and prior_run is not None:
        raise ValueError('Version 2 has different inputs; the prior-run context is only for the version 1 budget retry')
    prior = None
    if prior_run is not None:
        prior_run = Path(prior_run).resolve()
        before = read(prior_run / 'manifest.json')
        failures = read(prior_run / 'failures.json')
        if prior_run == run or any(before.get(k) != manifest.get(k) for k in ('cases_sha256', 'prompt_sha256', 'model')):
            raise ValueError('Prior failed run must have the same cases, prompt and model')
        if ({f['id'] for f in failures} != {c['id'] for c in cases} or
                not all('400' in f.get('error', '') and 'ContextWindowExceededError' in f['error'] for f in failures) or
                (prior_run / 'profiles.jsonl').read_text().strip()):
            raise ValueError('Prior failure explanation requires all cases to have recorded context-limit errors and no output')
        prior = {'count': len(failures), 'budget': before['max_tokens'],
                 'link': os.path.relpath(prior_run / 'failures.json', run),
                 'manifest_sha256': sha(prior_run / 'manifest.json'),
                 'failures_sha256': sha(prior_run / 'failures.json')}
    if code_checks is not None and (len(code_checks) != 3 or any(type(n) is not int or n < 0 for n in code_checks)):
        raise ValueError('Code checks must be three nonnegative counts: selector,pipeline,export')
    p = ['<!doctype html><html lang="sv"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
         '<title>Nytt skrivprov med Gemma · Swedish Personas</title><style>', CSS, '</style></head><body><main>',
         '<section class="card"><p class="eyebrow">Swedish Personas · språk och personporträtt</p><h1>Nytt skrivprov med Gemma</h1>',
         '<p>Två välkända utvecklingspersoner får nya texter med en svensk stilguide och tydligare skillnad mellan fasta uppgifter och redigerbar vardagsfiktion. Här visas hela resultatet: alla elva textfält och båda listorna.</p>',
         '<p class="status">Utvecklingsprov. Ingen godkänd utgåva och inget nytt, oberoende testurval.</p>',
         '<div class="facts"><span class="pill">', str(len(profiles)), ' av ', str(len(cases)), ' färdiga personer</span><span class="pill">Elva fält per person</span><span class="pill">', esc(manifest['model']), '</span></div>',
         '<p class="muted">Flera saker ändras samtidigt. Resultatet kan därför inte visa vilken enskild ändring som påverkar kvaliteten. Färdiga JSON-fält är inte samma sak som bra svenska eller trovärdiga porträtt.</p></section>',
         '<nav class="nav" aria-label="Personer">']
    for case in cases:
        p += ['<a href="#person-', esc(case['id']), '">', esc(case['base']['name']), '</a>']
    p += ['<a href="#guide">Stilguide och källor</a><a href="#changes">Vad som ändras</a></nav>']
    if version_two:
        p += ['<section class="card"><h2>Det nya i det andra skrivprovet</h2><ul>',
              '<li>Komponenternas nycklar och värden ligger en gång i kompakta rader med gemensamma kolumnnamn. Även övriga egenskaper och skillnaden mellan saknad nyckel och tomt värde bevaras. Formatet ska minska upprepning i indata utan att ändra betydelsen.</li>',
              '<li>Prioriterade uppgifter pekar på faktaradernas ID i stället för att upprepa hela beskrivningar.</li>',
              '<li>Bara valda fiktiva utkastdetaljer skickas till skribenten. Deras ordning blandas på ett reproducerbart sätt, så att den gamla ämnesordningen inte automatiskt blir textens disposition.</li>',
              '<li>Stilguiden innehåller nu användarens Fredrik-exempel och ett nyskrivet fiktivt exempel om ett barn. De visar ton och detaljnivå; deras livsinnehåll är inte fakta om personerna i detta prov. Den skickade instruktionen omfattar ', str(len(prompts['writer'].split())), ' ord.</li>',
              '<li>Samma två personer, rättade livsunderlag och urvalsbeslut återanvänds. Modellen är fortsatt ', esc(manifest['model']), ', med svarbudget ', esc(manifest['max_tokens']), ' och temperatur ', esc(manifest['temperature']), '.</li></ul>',
              '<p><strong>Bedömning av det tidigare provet, v1_8k:</strong> ', esc(baseline_status), '</p><p>Detta är ett nytt försök på samma utvecklingsfall, inte ett oberoende kvalitetstest eller en jämförelse som isolerar en enda förändring.</p>']
        if baseline_link:
            p += ['<p><a href="', esc(baseline_link), '">Läs det tidigare Gemma-provet</a>. De länkade personposternas kontrollsumma stämmer med detta försöks frysta manifest.</p>']
        else:
            p += ['<p class="muted">Någon verifierad tidigare HTML-rapport finns inte tillgänglig här.</p>']
        p += ['</section>']
    if reading:
        p += ['<section class="card"><h2>Redaktionell läsning</h2><p>', esc(reading.get('summary', 'Läsningen finns i det länkade underlaget.')), '</p><ul>']
        for finding in reading.get('findings', []):
            p += ['<li><strong>', esc(finding.get('title', 'Iakttagelse')), '</strong> ', esc(finding.get('description', '')), '</li>']
        p += ['</ul><p class="muted">', esc(reading.get('scope', '')), '</p><a href="editorial_reading.json">Hela läsningen med källkoppling</a></section>']
    else:
        p += ['<p class="status">Redaktionell läsning återstår. Texterna nedan är inte kvalitetsgodkända.</p>']
    for case in cases:
        ident, base = case['id'], case['base']
        p += ['<article class="person" id="person-', esc(ident), '" data-person-id="', esc(ident), '"><h2>', esc(base['name']), '</h2><p class="muted">', esc(base['age']), ' år · ', esc(base.get('kommun', '')), '</p>']
        if ident not in profiles:
            p += ['<p class="status">Ingen färdig biografi finns för denna person. Personen har inte utelämnats ur redovisningen.</p></article>']
            continue
        profile = profiles[ident]
        p += ['<div class="fields">']
        for field, label in FIELDS.items():
            p += ['<section class="field" data-field="', field, '"><h3>', esc(label), '</h3><p class="text">', esc(profile['texts'][field]), '</p></section>']
        p += ['</div><div class="lists">']
        for key, label in [('skills_and_expertise_list', 'Kunskaper'), ('hobbies_and_interests_list', 'Intressen')]:
            p += ['<div><h3>', label, '</h3><ul data-list="', key, '">']
            p += ['<li>' + esc(value) + '</li>' for value in profile[key]]
            p += ['</ul></div>']
        p += ['</div></article>']
    p += ['<section class="card" id="changes"><h2>', 'Gemensam grund och produktionsstatus' if version_two else 'Vad försöket ändrar i skrivflödet', '</h2><ul>',
          '<li>En svensk stilguide förenar tydliga verb och ord med konkreta detaljer, sammanhang och varierad rytm. Fyllighet ska komma från innehåll.</li>',
          '<li>Berättelsematerial kommer före kontrolluppgifterna. Tidigare påhittade vardagsdetaljer är uttryckligen redigerbara; familj, större historia och statistiska värden är fortsatt fasta.</li>',
          '<li>Urvalspolicyn ger vanliga frånvarosvar noll prioritet. Sådana svar ligger kvar som begränsningar och ska inte bli en uppräkning av vad personen inte gör. Bedömningen gäller betydelsen, inte ordet ”inte”: ekonomiska hinder och betydelsefulla förluster får fortfarande synas.</li>',
          '<li>Stigs två avvisade högtidsgester är borttagna ur utkastet. Den påhittade yrkestiteln ersätts med en bred beskrivning av administrativt arbete i kommunen. Detta är öppna rättelser av modellfiktion, inga nya statistikfakta.</li>',
          '<li>Gemma skriver samtliga elva fält i ett anrop per person. Eventuella formatomtag sparas. Ingen extra stilgranskare, klassificerare eller automatisk vinnare anropas här.</li></ul>',
          '<p>Den ändrade urvalsregeln är implementerad i kod och har kodtester. Stilguiden och det ändrade indataformatet prövas däremot i ett fristående skrivprov och är ännu inte kopplade till produktionsskrivningen. Produktionsflödets korta trovärdighetsklassificering påverkas inte: endast lägsta betyget öppnar komponentredigering. Inga nya regler för hur lyckliga eller svåra liv ska vara införs.</p>',
          '<p class="muted">', 'Urvalsbesluten från det föregående skrivprovet återanvänds. ' if version_two else 'Urvalets slumpström återanvänds, men den ändrade policyn ger nya prioriteringsbeslut. ',
          'Tysta begränsningar finns kvar i modellens indata och kan ändå läcka in i texten. Det måste kontrolleras i de faktiska biografierna. Dessa två personer säger inget om hela populationens fördelning eller stilens tillförlitlighet i nya fall.</p>',
          '<details><summary>Alla deklarerade ändringar och begränsningar</summary><pre>', esc(json.dumps({k: manifest.get(k) for k in ('changed_inputs', 'revision_policy', 'limits')}, ensure_ascii=False, indent=2)), '</pre></details></section>',
          '<section class="card" id="guide"><h2>Svensk skrivvägledning</h2><p>Stilguiden bygger på språk- och redaktionsråd. Källorna visar hur skribenter kan arbeta; de bevisar inte att modellen följer råden.</p><ul>',
          '<li><a href="https://www.arbetarhistoria.se/wp-content/uploads/2025/01/01-Svenska-Arbetarhistoria-Skrivanvisninga-WEBB.pdf#page=7">Arbetarhistorias skrivanvisningar, sidan 7</a>: begriplig men innehållsrik prosa, sammanhang och rytm.</li>',
          '<li><a href="https://www.isof.se/svenska-spraket/klarsprak/klarsprakshjalpen/skriv-klarsprak/anvand-ord-som-lasarna-forstar">Isof: ord som läsarna förstår</a>: konkret språk och tydlig handling.</li>',
          '<li><a href="https://www.a4.se/2022/09/28/sa-lyckas-du-med-personportratt/">A4: att skriva personporträtt</a>: relevanta detaljer och en ingång som passar personen.</li></ul>',
          '<p>Valet att inte räkna upp frånvarosvar kommer från användarens instruktion, inte från dessa källor. Vanlig fiktion får utvecklas, ovanliga egenskaper får finnas kvar och varje text behöver inte innehålla en scen eller konflikt.</p>',
          '<p><a href="../../../research/rich_personas/methods/SWEDISH_STYLE_GUIDE_RESEARCH.md">Källgranskning och tillämpningsgränser</a></p>',
          '<details><summary>Hela skrivinstruktionen som skickades till Gemma</summary><pre id="writer-prompt">', esc(prompts['writer']), '</pre></details></section>',
          '<section class="card"><h2>Modell och faktisk tokenåtgång</h2><p class="muted">Siffrorna nedan summerar sparade anropskvitton i denna körning, inklusive formatomtag. Saknad användning markeras som okänd och räknas inte som noll. Svarbudget är ett tak, inte förbrukning eller pris.</p>',
          '<div class="table-wrap"><table><thead><tr><th>Person</th><th>Modell i kvitto</th><th>Anrop</th><th>Indata</th><th>Utdata</th><th>Svarbudget</th></tr></thead><tbody>']
    for u in usage:
        suffix = ' + okänd' if u['usage_unknown_attempts'] else ''
        p += ['<tr><td>', esc(u['name']), '</td><td class="model">', esc(', '.join(u['models']) or 'Kvitto saknas'), '</td><td>', str(u['attempts']), '</td><td>', esc(str(u['prompt_tokens']) + suffix), '</td><td>', esc(str(u['completion_tokens']) + suffix), '</td><td>', esc(', '.join(str(v) if v is not None else 'Okänd' for v in u['budgets']) or 'Okänd'), '</td></tr>']
    p += ['</tbody></table></div><p class="muted">Modell, textfält och listor kontrolleras mot de sparade skrivresultaten. Detta kontrollerar spårbarhet, inte litterär kvalitet.</p>']
    if prior:
        p += ['<p class="muted">Ett tidigare försök gav ', str(prior['count']), ' HTTP 400-fel: svarbudgeten på ', esc(prior['budget']),
              ' token upptog hela kontextutrymmet och lämnade ingen plats för indata. Den här körningen använder ', esc(manifest['max_tokens']),
              ' som svarbudget, med samma prompt och fall. Inga biografier kom från de avvisade anropen; deras tokenåtgång är okänd. <a href="', esc(prior['link']), '">Sparade fel</a>.</p>']
        hashes['prior_context'] = prior
    if code_checks is not None:
        p += ['<p class="muted">Rapporterad kodkontroll: ', str(sum(code_checks)), ' godkända tester (', str(code_checks[0]),
              ' för urval, ', str(code_checks[1]), ' för pipeline och ', str(code_checks[2]),
              ' för export). Detta är kodtester, inte tester som godkänner prosans kvalitet.</p>']
        hashes['reported_code_checks'] = dict(zip(('selector', 'pipeline', 'export'), code_checks))
    if 'input_audit.json' in hashes:
        p += ['<p><a href="input_audit.json">Kontroll av bevarade indata och urvalsregler</a></p>']
    p += [
          '<p><a href="manifest.json">Körningsmanifest</a> · <a href="profiles.jsonl">Fullständiga personposter</a> · <a href="cases.json">Frysta indata och rättelser</a> · <a href="prompts.json">Promptfil</a></p>',
          '<details><summary>SHA-256 för redovisat underlag</summary><pre>', esc(json.dumps(hashes, ensure_ascii=False, indent=2)), '</pre></details></section></main></body></html>']
    return ''.join(p)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--prior-run', type=Path)
    parser.add_argument('--code-checks', help='Reported passing counts in selector,pipeline,export order')
    args = parser.parse_args()
    output = args.output or args.run / 'report.html'
    checks = [int(n) for n in args.code_checks.split(',')] if args.code_checks else None
    result = render(args.run, args.prior_run, checks)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(result, encoding='utf-8')
    print(output.resolve())
