"""Local before/after reading report; no inference, ranking or automatic selection."""
import argparse
import hashlib
import html
import json
from pathlib import Path

FIELDS = {
    "persona": "Porträtt", "cultural_background": "Bakgrund och sammanhang",
    "professional_persona": "Arbetsliv och vardag", "skills_and_expertise": "Kunskaper och färdigheter",
    "hobbies_and_interests": "Intressen", "career_goals_and_ambitions": "Planer och ambitioner",
    "sports_persona": "Rörelse och idrott", "arts_persona": "Konst och kultur",
    "travel_persona": "Resor och utflykter", "culinary_persona": "Mat och måltider",
    "healthcare_persona": "Hälsa och omsorg",
}
STYLE = """
:root{font:17px/1.65 system-ui,sans-serif;color:#243b3a;background:#f4f3ed}
*{box-sizing:border-box}body{margin:0}main{max-width:1300px;margin:auto;padding:36px}
h1,h2{font-family:Georgia,serif;line-height:1.18}h1{font-size:40px}h2{font-size:30px}
h3{margin:0 0 16px}p{margin:0 0 16px}.intro,.reading,.person{background:#fffefa;border:1px solid #d4ded8;border-radius:12px;padding:28px;margin-bottom:24px}
.muted{color:#526863;font-size:14px}.badge{color:#8d4519;font-weight:650}.controls{position:sticky;top:0;background:#f4f3edf5;padding:16px 0;z-index:2;display:flex;gap:16px;align-items:center;flex-wrap:wrap}
select{font:inherit;padding:8px;max-width:100%}.compare{display:grid;grid-template-columns:1fr 1fr;gap:32px}
.text{white-space:pre-wrap;overflow-wrap:anywhere}.label{font-size:12px;letter-spacing:.09em;text-transform:uppercase;font-weight:700;color:#3c7164;margin-bottom:12px}
li{margin-bottom:8px}details{font-size:14px;margin:20px 0}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px}
[hidden]{display:none!important}a{color:#176958}table{border-collapse:collapse;width:100%;font-size:14px}td,th{text-align:left;border-bottom:1px solid #d4ded8;padding:8px}
@media(max-width:760px){main{padding:16px}.intro,.reading,.person{padding:20px}.compare{grid-template-columns:1fr;gap:20px}h1{font-size:30px}.controls{position:static}}
@media print{.controls{display:none}.field[hidden]{display:block!important}.person{break-inside:avoid}.compare{grid-template-columns:1fr 1fr}main{padding:0}}
"""


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def profiles(path):
    rows = [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]
    result = {row['id']: row for row in rows}
    if len(result) != len(rows):
        raise ValueError('Duplicate profile IDs: ' + str(path))
    return result


def validate_model_only(run, baseline, manifest, baseline_manifest, case_ids, completed_ids):
    """Verify fixed inputs and exactly the declared request-setting differences."""
    changed_keys = manifest.get('changed_request_keys', ['model'])
    if (not isinstance(changed_keys, list) or not changed_keys or
            not all(isinstance(key, str) and key for key in changed_keys) or
            len(changed_keys) != len(set(changed_keys)) or 'model' not in changed_keys or 'messages' in changed_keys):
        raise ValueError('Declare unique changed request keys including model, never messages')
    if manifest['model'] == baseline_manifest['model']:
        raise ValueError('A model-only comparison must name two different models')
    if read(run / 'prompts.json') != read(baseline / 'prompts.json'):
        raise ValueError('Model-only comparison changed its frozen prompts')
    before = read(baseline / 'cases.json')
    after = read(run / 'cases.json')
    for label, cases in [('baseline', before), ('comparison', after)]:
        if len(cases) != len(case_ids) or {c['id'] for c in cases} != set(case_ids):
            raise ValueError('Model-only ' + label + ' cases do not match the full sampled cohort')
    before = {c['id']: c for c in before}
    for case in after:
        ident = case['id']
        if 'payload' not in case or case['payload'] != before[ident].get('payload'):
            raise ValueError('Model-only comparison changed frozen case input: ' + ident)
    verified = []
    for ident in completed_ids:
        requests = []
        for directory, expected in ((baseline, baseline_manifest['model']), (run, manifest['model'])):
            receipt = read(directory / 'stages' / ident / 'prose.attempt1.json')['receipt']
            request = dict(receipt['request'])
            if request.get('model') != expected or receipt.get('model') != expected:
                raise ValueError('Recorded request model disagrees with manifest: ' + ident)
            requests.append(request)
        actual = {key for key in set(requests[0]) | set(requests[1])
                  if (key not in requests[0] or key not in requests[1] or requests[0][key] != requests[1][key])}
        if actual != set(changed_keys):
            raise ValueError('Actual request differences disagree with changed_request_keys: ' + ident)
        verified.append(ident)
    return {'frozen_payloads_and_prompts_identical': True,
            'declared_changed_request_keys': changed_keys,
            'verified_completed_attempt1_ids': sorted(verified),
            'not_verified_attempt1_ids': sorted(set(case_ids) - set(verified))}


def render(run, baseline_run=None):
    run = Path(run)
    manifest = read(run / "manifest.json")
    connected = manifest.get('recipe') == 'rich-swedish-development-0.10'
    fixed_life = manifest.get('experiment') == 'fixed-life character writer diagnostic'
    model_only = fixed_life and manifest.get('comparison_kind') in ('model_only', 'model_and_settings')
    pure_model = model_only and set(manifest.get('changed_request_keys', ['model'])) == {'model'}
    comparison_validation = {}
    if model_only:
        declared = Path(manifest.get('baseline_run', ''))
        if not declared.is_absolute() or declared.resolve() == run.resolve():
            raise ValueError('Model-only comparison requires an absolute, different baseline_run')
        if baseline_run is not None and Path(baseline_run).resolve() != declared.resolve():
            raise ValueError('Requested baseline differs from the model-only manifest')
        baseline_run = declared
    summary = read(run / "summary.json")
    generation = baseline_run is not None
    baseline_manifest = {}
    if generation:
        baseline_run = Path(baseline_run)
        baseline_manifest = read(baseline_run / 'manifest.json')
        before_profiles = profiles(baseline_run / 'profiles.jsonl')
        after_profiles = profiles(run / 'profiles.jsonl')
        rows = read(run / 'sampled.json')
        baseline_rows = {r['id']: r for r in read(baseline_run / 'sampled.json')}
        case_ids = [r['id'] for r in rows]
        if len(set(case_ids)) != len(case_ids) or set(after_profiles) - set(case_ids):
            raise ValueError('Duplicate sampled IDs or profiles outside the sampled cohort')
        if any(baseline_rows.get(r['id']) != r for r in rows):
            raise ValueError('The before/after comparison must preserve sampled rows')
        if model_only:
            if set(baseline_rows) != set(case_ids) or not set(case_ids).issubset(before_profiles):
                raise ValueError('Model-only comparison requires the same complete baseline cohort')
            comparison_validation = validate_model_only(run, baseline_run, manifest, baseline_manifest, case_ids, after_profiles)
        cases = [{'id': r['id'], 'name': r['base']['name'], 'age': r['base']['age'],
                  'baseline_texts': before_profiles.get(r['id'], {}).get('texts', {})} for r in rows]
        results = {r['id']: {'result': after_profiles.get(r['id'], {}),
                            'status': 'completed_unreviewed' if r['id'] in after_profiles else 'failed'} for r in rows}
        summary = {**summary, 'completed_n': len(after_profiles)}
    else:
        cases = read(run / "cases.json")
        results = {c['id']: read(run / 'results' / (c['id'] + '.json')) for c in cases}
    reading = read(run / "editorial_reading.json") if (run / "editorial_reading.json").exists() else {}
    diagnostics = read(run / "narrative_diagnostics.json") if (run / "narrative_diagnostics.json").exists() else {}
    for relative, expected in diagnostics.get('input_hashes', {}).items():
        if relative not in {'manifest.json', 'profiles.jsonl', 'sampled.json'} or sha(run / relative) != expected:
            raise ValueError('Diagnostics do not match the displayed experiment: ' + relative)
    if generation and reading and reading.get('profiles_jsonl_sha256') != sha(run / 'profiles.jsonl'):
        raise ValueError('Reading does not match the generated profiles')
    for relative, expected in reading.get("input_hashes", {}).items():
        if Path(relative).is_absolute() or ".." in Path(relative).parts or sha(run / relative) != expected:
            raise ValueError("Reading does not match the displayed experiment: " + relative)
    esc = lambda value: html.escape(str(value), quote=True)
    before_label = ((baseline_manifest.get('model', 'okänd modell') + ' · ' + baseline_run.name)
                    if generation else 'Tidigare')
    after_label = manifest['model'] + ' · ' + run.name
    page_title = 'Samma liv, två skrivmodeller' if model_only else 'Bakgrund, sammanhang och variation'
    default_field = 'all' if model_only else 'cultural_background'
    parts = ['<!doctype html><html lang="sv"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
             '<title>', esc(page_title), '</title><style>', STYLE, '</style><main>',
             '<section class="intro"><p class="label">Swedish Personas · utvecklingsprov</p><h1>', esc(page_title), '</h1>',
             ('<p>Här ändras endast skrivmodellen jämfört med det sparade Gemma-provet. Personuppgifter, fryst livsunderlag, rättelser, urvalsbeslut, Fredrik-stilreferens och skrivinstruktion är identiska. För färdiga resultat kontrolleras även den första sparade begäran; endast modellfältet får skilja sig. Alla elva fält visas.</p>' if pure_model else
              '<p>Här jämförs skrivmodeller med samma personuppgifter, frysta livsunderlag, rättelser, urvalsbeslut, Fredrik-stilreferens och skrivinstruktion. Även följande anropsfält ändras: ' + esc(', '.join(manifest.get('changed_request_keys', []))) + '. Detta är alltså inte en ren modellväxling. De deklarerade skillnaderna kontrolleras mot första begäran för färdiga resultat. Alla elva fält visas.</p>' if model_only else
              '<p>Två skrivprov med oförändrade statistiska personuppgifter. Det nya provet använder tidigare, rikare livsunderlag med öppet redovisade rättelser och användarens Fredrik-text som stilreferens. Bara skrivningen anropas. Vänstersidan är det bevarade resultatet från ' + esc(baseline_run.name if generation else 'den tidigare körningen') + ', vars livsunderlag var annorlunda. Alla elva fält visas.</p>' if fixed_life else
              '<p>Jämför samma sex statistiskt tilldelade personer före och efter ändringar i både livsunderlag och skrivinstruktion. Grunduppgifter och komponenter är oförändrade; vardagsfiktionen har genererats på nytt och kan därför skilja sig. Alla elva fält visas.</p>' if generation else
              '<p>Jämför samma personer före och efter en ändrad skrivinstruktion. Grunduppgifter, komponenter, livsunderlag och stilreferenser är oförändrade. Alla elva fält visas; tidigare fel i livsunderlaget finns kvar som begränsning.</p>'),
             '<p class="badge">Ett utvecklingsprov – inte en godkänd utgåva.</p>',
             ('<p>Stilen ska bära en person genom konkreta handlingar, relationer och historia. Fredrik-exemplets brott, ekonomi och vardag överförs inte till andra. Vanlig förenlig fiktion får utvecklas; statistiska fakta och etablerad livshistoria ligger fast. Modelljämförelsen håller det redan rättade livsunderlaget och stilinstruktionen fasta. Två avsiktligt valda personer och en körning per modell räcker inte för att fastställa en allmän modellrangordning.</p>' if model_only else
              '<p>Stilen ska bära en person genom konkreta handlingar, relationer och historia. Fredrik-exemplets brott, ekonomi och vardag överförs inte till andra. Vanlig förenlig fiktion får utvecklas; statistiska fakta och etablerad livshistoria ligger fast. Både textunderlaget och skrivinstruktionen skiljer sig från det äldre provet, så jämförelsen isolerar inte effekten av någon enskild ändring.</p>' if fixed_life else
              '<p>Det nya försöket väljer vilka egenskaper och sammanhängande erfarenheter som ska få tyngd. Urvalet varierar med ett sparat slumpfrö; ovanliga egenskaper och betydelsefull historia kan få högre vikt. Alla fakta finns kvar som begränsningar. Livsunderlaget byggs utan en elvaämneslista och skribenten använder svenska fältbetydelser. Inga färdiga dispositionsmallar lottas fram.</p>' if connected else
              '<p>Den nya instruktionen definierar bakgrund bredare än religion och högtider, låter skribenten använda hela livsunderlaget och ger fälten olika uppgifter. Den tar bort fasta längdråd per fält och motverkar obligatoriska omdömen, hälsomotiveringar och ämneslistor. Inga alternativa dispositioner lottas fram ur en mallmeny.</p>'),
             '<p class="muted">', ('Vänster: ' + esc(before_label) + '. Höger: ' if generation else 'Modell: '), esc(manifest['model']), '. Färdiga: ', str(summary['completed_n']), ' av ', str(summary['expected_n']),
             ('. Enbart nya sluttexter; inga livs-, klassificerar-, redigerar- eller granskaranrop. Formatomtag sparas om de behövs.' if fixed_life else
              '. Nya livsunderlag och sluttexter; eventuella formatomtag är sparade. Ingen komponentredigering eller separat modellgranskare i detta prov.' if generation else
              '. En begäran per person; inga modellgranskare, omskrivningsslingor eller automatiska vinnare.'),
             ' Originalet är ett sparat utvecklingsresultat, inte en ny kontrollkörning.</p></section>']
    if fixed_life:
        parts += ['<section class="reading"><h2>Vad detta prov ändrar</h2>',
                  ('<p>' + ('Endast modellvalet ändras i detta steg. ' if pure_model else 'Modellval och de redovisade anropsinställningarna ändras i detta steg. ') + 'Den tidigare Gemma-körningens livsunderlag, rättelseprotokoll, källförankrade komponenter, sparade tyngdpunkter och skrivinstruktion återanvänds utan ny livsgenerering eller nya urvalsdrag. Bakgrundsarbetets ändringar ska därför inte räknas som nya effekter av Nemotron.</p>' if model_only else
                   '<p>De tidigare rika livsanteckningarna kopieras med ett spårbart rättelseprotokoll för bland annat tidsperioder, frekvenser och felmärkta fiktiva detaljer. Grunduppgifterna ändras inte. De arkiverade egenskapsvalen återanvänds utan nya slumpdrag; kopplingen till de äldre passagerna räknas och fryses innan skrivningen.</p>'),
                  '<p>Alla elva textfält och de två listorna behålls. Komponenternas personkrets, period, frekvens och betydelse gäller fortfarande; vardagsfiktion får konkretiseras men inte ändra familj, identitet, ekonomi, hälsa eller större livshändelser. Fördelningen av bekväma och besvärliga liv ändras inte för att få en viss ton.</p>',
                  '<p>Produktionsflödets korta trovärdighetsklassificering är oförändrad: endast betyg 1 öppnar komponentredigering. Det här skrivprovet anropar varken klassificerare, redigerare, livsgenerator eller stilgranskare. Det är ingen produktionsacceptans, inga nya fördelningsmått och inget automatiskt system som genererar flera biografier och väljer vinnare. <a href="../../../research/rich_personas/methods/NEXT_RETENTION_EXPERIMENT.md">Förhandsbestämd provplan</a>.</p></section>']
        if model_only:
            verified = len(comparison_validation['verified_completed_attempt1_ids'])
            missing = len(comparison_validation['not_verified_attempt1_ids'])
            baseline_budget = baseline_manifest.get('max_tokens')
            if baseline_budget is None and cases:
                first_receipt = read(baseline_run / 'stages' / cases[0]['id'] / 'prose.attempt1.json')['receipt']
                baseline_budget = first_receipt['request'].get('max_tokens', 'ej angivet')
            parts += ['<p><strong>Tokenbudget per svar:</strong> tidigare modell ', esc(baseline_budget),
                      ', jämförelsemodell ', esc(manifest.get('max_tokens', 'ej angivet')), '. Detta är taket för genereringen, inte den uppmätta förbrukningen.</p>']
            if manifest.get('reasoning_mode') == 'default':
                parts += ['<p>Modellens förvalda resonemangsläge är aktiverat enligt körningsmanifestet. Resonemanget använder också utrymme i svarbudgeten.</p>']
            elif manifest.get('reasoning_mode'):
                parts += ['<p>Resonemangsläge enligt körningsmanifestet: ', esc(manifest['reasoning_mode']), '.</p>']
            parts += ['<p class="muted">Identiska frysta indata kontrollerade. Första anropskvitton verifierade för ', str(verified),
                      ' färdiga resultat. Ej verifierade anrop: ', str(missing),
                      '. Saknade svar eller kvitton räknas inte som färdiga biografier.</p>']
        if manifest.get('prior_attempt_context'):
            prior = manifest['prior_attempt_context']
            parts += ['<section class="reading"><h2>Tidigare anrop och kostnadsunderlag</h2>',
                      '<p>De första Nemotron-anropen gav ingen biografitext; i det sparade diagnosanropet tog resonemanget slut på den tidigare svarbudgeten på 7 000 token.</p>',
                      '<p>Följande försök föregick den här körningen. Misslyckade anrop utan användningskvitto har okänd tokenåtgång, inte noll. Separata diagnostiska anrop ska hållas åtskilda från skrivprovet.</p><pre>',
                      esc(prior if isinstance(prior, str) else json.dumps(prior, ensure_ascii=False, indent=2)),
                      '</pre></section>']
        usage = diagnostics.get('usage_total', {})
        if usage:
            parts += ['<p class="muted">Kvitton i denna körning: ', esc(usage.get('requests_with_receipts', 'saknas')),
                      ' svar, ', esc(usage.get('prompt_tokens', 'saknas')), ' indatatoken och ',
                      esc(usage.get('completion_tokens', 'saknas')), ' utdatatoken. Detta täcker de sparade kvittona här; det är ingen total kostnad för tidigare försök eller anrop med okänd användning.</p>']
    elif generation:
        parts += ['<section class="reading"><h2>Förändringar i produktionen som prövas här</h2><ul>',
                  ('<li>Livsunderlaget utvecklar sammanhängande erfarenheter och relationer utan minimiantalet 18 detaljpunkter eller obligatoriska fälttaggar. Kontroller av källhänvisningar, ålder och hushåll finns kvar. Kvalitet avgörs genom läsning, inte genom att räkna punkter.</li>' if connected else
                   '<li>Livsunderlaget ska utveckla sammanhängande erfarenheter och relationer. Kravet på 32–45 små detaljpunkter är borttaget; befintliga kontroller av minst 18 detaljer, källhänvisningar, ålder och hushåll finns kvar.</li>'),
                  '<li>Bakgrund definieras som erfarenheter och sociala sammanhang. Religion och högtider är möjliga innehåll, inte en gemensam disposition för alla.</li>',
                  '<li>Alla elva slutliga fält behålls, men fasta längdråd per fält, standardöppningar och rutinmässiga motiveringar tas bort.</li>',
                  ('<li>Ett reproducerbart kodurval väljer tyngdpunkter före livsunderlaget och sammanhängande textmaterial efteråt. Vanliga drag kan utelämnas, ovanliga får normalt större utrymme. Urvalssannolikheter är redaktionella inställningar, inte svensk prevalens. Valda men outvecklade fakta förs vidare till skribenten.</li><li>Den fullständiga betydelsen av komponenterna bevaras, inklusive period och enhet. Svenska modellnycklar översätts till befintliga exportnycklar först efter validering; råsvar och urvalsbeslut sparas.</li>' if connected else ''),
                  '<li>Uppdiktade motiv och vardagshistorier ska märkas som fiktion. Statistiska mått behåller sin personkrets, period och betydelse.</li>',
                  '<li>Produktionsflödets korta trovärdighetsklassificering är oförändrad: endast lägsta betyget öppnar komponentredigering. Utvecklingsprovet stänger av detta steg för att hålla personerna konstanta.</li>',
                  '<li>Läsningen kontrollerar ämnesval och disposition över personer, upprepningar mellan fält, faktisk rikedom och trohet mot underlaget. Inga stilpoäng utlöser automatiska omskrivningar.</li>',
                  '</ul><p>Det första provet ändrade bara skrivinstruktionen och misslyckades med att bryta mönstret. ',
                  '<a href="../writer_structure_v1/report.html">Läs det bevarade första provet</a>.</p></section>']
    if reading:
        parts += ['<section class="reading"><h2>Läsning och kvarstående problem</h2><p>', esc(reading['summary']), '</p><ul>']
        for finding in reading.get('findings', []):
            parts += ['<li><strong>', esc(finding['title']), '</strong> ', esc(finding['description']), '</li>']
        parts += ['</ul><p class="muted">', esc(reading.get('scope', '')), '</p></section>']
    else:
        parts += ['<p class="badge">Redaktionell läsning återstår. Schema betyder inte god kvalitet.</p>']
    if generation and not fixed_life:
        usage = diagnostics.get('usage_total', {})
        parts += ['<section class="reading" id="research"><h2>' + ('Forskningsunderlag för detta försök' if connected else 'Vad forskningen ändrar i nästa försök') + '</h2>',
                  '<p>Nemotrons uppdelning mellan statistiskt urval, individuella fakta och skrivning är användbar. Dess publicerade skrivinstruktioner är däremot inget stilmål: de kräver bland annat kulturella förklaringar och specifika hälsotillstånd. I vår läsning av de första tio USA- och UK-posterna öppnar alla bakgrundstexter med ursprung eller uppväxt. Det är ett litet bekvämlighetsurval, inte ett populationsmått.</p>',
                  ('<p>Detta försök genomför de föreslagna ändringarna i livsunderlagets form och skribentens indata, tillsammans med det slumpade urvalet av tyngdpunkter. Det är ett samlat försök: resultatet kan inte isolera effekten av varje enskild ändring. Implementerad kod betyder inte att stilen, detaljbevarandet eller populationen är godkänd.</p>' if connected else
                   '<p>Nästa föreslagna prov ändrar livsunderlagets form och skribentens indata. Sammanhängande erfarenheter och relationer ska få utvecklas utan en elvaämneslista. Alla statistiska uppgifter sparas, men varje uppgift behöver inte bli ett huvudtema. Svensk fältbetydelse används under skrivningen och kopplas sedan till de befintliga exportnycklarna. Detta är ännu inte implementerat eller godkänt.</p>'),
                  '<p>Vi behåller elva sluttexter och den korta klassificeringen med redigering endast vid betyg 1. Inga nya automatiska gransknings- eller omskrivningsslingor införs. Porträttens kvalitet, populationens fördelning och användbarhet i senare uppgifter måste bedömas var för sig.</p>',
                  '<p><a href="../../../research/rich_personas/methods/PERSONA_RESEARCH_DECISIONS.md">Forskningsöversikt och beslut</a> · <a href="../../../research/rich_personas/methods/NEMOTRON_PERSONAS_REVIEW.md">Nemotron: källor, kod och faktisk text</a> · <a href="../../../research/rich_personas/methods/OTHER_PERSONA_PROJECTS_REVIEW.md">Övriga projekt</a></p>',
                  '<p class="muted">Detta försök: ', esc(usage.get('requests_with_receipts', 'saknas')), ' sparade modellsvar, ',
                  esc(usage.get('prompt_tokens', 'saknas')), ' indatatoken och ', esc(usage.get('completion_tokens', 'saknas')),
                  ' utdatatoken. Formatomtag ingår; det är inte en prisuppgift.</p></section>']
    parts += ['<div class="controls"><label for="field">Visa fält: </label><select id="field">',
              '<option value="all"', ' selected' if default_field == 'all' else '', '>Alla elva fält</option>']
    for field, label in FIELDS.items():
        parts += ['<option value="', field, '"', ' selected' if field == default_field else '', '>', esc(label), '</option>']
    parts += ['</select><span class="muted">Vänster: ', esc(before_label), ' · höger: ', esc(after_label), '</span></div>']
    for field, label in FIELDS.items():
        parts += ['<section class="field" data-field="', field, '"', ' hidden' if default_field != 'all' and field != default_field else '', '><h2>', esc(label), '</h2>']
        for case in cases:
            result = results[case['id']]
            before = case.get('baseline_texts', {}).get(field, '')
            after = result.get('result', {}).get('texts', {}).get(field, '')
            parts += ['<article class="person"><h3>', esc(case['name']), ' · ', str(case['age']), ' år</h3>',
                      '<div class="compare"><div><div class="label">', esc(before_label), ' · ', str(len(before.split())), ' ord</div><p class="text before">', esc(before), '</p></div>',
                      '<div><div class="label">', esc(after_label), ' · ', str(len(after.split())), ' ord</div><p class="text after">', esc(after or ('Inget färdigt fält: ' + result['status'])), '</p></div></div></article>']
        parts += ['</section>']
    parts += ['<details><summary>Körning, tokenanvändning och läsprotokoll</summary><pre>',
              esc(json.dumps({'manifest': manifest, 'summary': summary, 'editorial_reading': reading, 'diagnostics': diagnostics,
                             'comparison_validation': comparison_validation}, ensure_ascii=False, indent=2)),
              '</pre></details></main><script>document.getElementById("field").addEventListener("change",function(){document.querySelectorAll(".field").forEach(s=>s.hidden=this.value!=="all"&&s.dataset.field!==this.value);});</script></html>']
    return ''.join(parts)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--baseline-run', type=Path)
    args = parser.parse_args()
    args.output.write_text(render(args.run, args.baseline_run), encoding='utf-8')
    print(str(args.output.resolve()))
