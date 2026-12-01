"""Audit and display the preserved R25 responses; never call inference or edit them."""
import copy
import hashlib
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))
import rich_pipeline as pipeline
import perspective_run as experiment

RUN = experiment.RUN
ARMS = experiment.task.ARMS
LABELS = {'demographics': 'A · Demografisk grund', 'statistics': 'B · Statistiskt underlag',
          'biography': 'C · Samma underlag + biografi'}
FIELDS = dict(zip((
    'persona', 'cultural_background', 'professional_persona', 'skills_and_expertise',
    'hobbies_and_interests', 'career_goals_and_ambitions', 'sports_persona',
    'arts_persona', 'travel_persona', 'culinary_persona', 'healthcare_persona'), (
    'Porträtt', 'Bakgrund och sammanhang', 'Arbete och vardag', 'Kunskaper och färdigheter',
    'Intressen', 'Framtid och ambitioner', 'Idrott och rörelse', 'Konst och kultur',
    'Resor', 'Mat', 'Hälsa')))


def evidence(source, pointer, quote):
    return {'source': source, 'pointer': pointer, 'quote': quote}


def assessment(cases):
    """Non-blind editorial observations, with exact quotations checked below."""
    notes = [
        {
            'judgment': 'Litet tillskott, ingen tydlig förändring av perspektivet',
            'summary': 'Statistiken skiljer mellan regelbunden läsning och uteblivna biblioteksbesök. '
                'Biografin tillför genrer och hemrutiner, men resonemanget om snabba lån, öppettider '
                'och säkerhet är nästan detsamma som i B.',
            'findings': [
                {'kind': 'Statistisk förankring', 'text': 'B och C behåller att Håkan läser varje vecka '
                    'men inte har besökt bibliotek under referensåret. Här är frånvaron relevant för '
                    'frågan; det är inte en onödig lista över sådant han inte gör.',
                 'evidence': [evidence('profile', '/selected_components/7/value', 'none_in_year'),
                    evidence('profile', '/selected_components/21/value', 'at_least_weekly'),
                    evidence('answer:statistics', '/answer', 'inte varit på biblioteket på ett helt år')]},
                {'kind': 'Förenlig biografisk detalj', 'text': 'C använder de specifika läsintressen '
                    'som redan finns i biografin. Det är ett litet individuellt tillskott, men det '
                    'leder inte till ett särskilt eget sätt att använda tjänsten.',
                 'evidence': [evidence('profile', '/texts/professional_persona', 'biografier eller historiska verk'),
                    evidence('answer:biography', '/answer', 'biografier och historiska verk')]},
            ],
        },
        {
            'judgment': 'Ingen tydlig vinst av biografin',
            'summary': 'B tar upp Sagas arkivintresse. C återgår till allmänna lån, promenader och '
                'administration. A gör henne till student utan att det har etablerats i just A:s underlag.',
            'findings': [
                {'kind': 'Ny, oetablerad livsuppgift', 'text': 'A säger att Saga är student. Hennes '
                    'avslutade utbildningsnivå och okända sysselsättningsstatus fastställer inte det. '
                    'Det kan vara förenlig fiktion, men ska inte beskrivas som en statistiskt stödd '
                    'uppgift eller en bevisad motsägelse. C har faktiskt fått en biografi som nämner studier.',
                 'evidence': [evidence('answer:demographics', '/answer', 'Som student'),
                    evidence('payload:demographics', '/person/education_level', 'eftergymnasial utbildning, mindre än 3 år'),
                    evidence('profile', '/texts/professional_persona', 'Hennes vardag präglas för närvarande av studier och hemmet.')]},
                {'kind': 'Särdrag utan fortsatt verkan', 'text': 'Arkivbesöken ger B en särskild '
                    'utgångspunkt. Den försvinner i C trots att den är tydlig i biografin. Ingen '
                    'enskild detalj måste överleva; här saknas också ett tydligare ersättande perspektiv.',
                 'evidence': [evidence('profile', '/selected_components/17/value', 'monthly_less_than_weekly'),
                    evidence('answer:statistics', '/answer', 'Jag gillar också att hänga i arkiv'),
                    evidence('profile', '/texts/cultural_background', 'Saga besöker regelbundet det lokala arkivet')]},
                {'kind': 'Fiktiv precisering', 'text': 'C säger att hon lånar böcker varje månad. '
                    'Källkomponenten gäller biblioteksbesök. Lån är en rimlig möjlig precisering, '
                    'men besök och lån är olika mått. Detta är inte i sig en logisk motsägelse.',
                 'evidence': [evidence('profile', '/selected_components/9/label_sv', 'Besökt bibliotek'),
                    evidence('answer:biography', '/answer', 'Jag lånar böcker varje månad')]},
            ],
        },
        {
            'judgment': 'Samma huvudsakliga perspektiv; ärvd precisering',
            'summary': 'Alla tre svar bygger på väktarens arbetstider. Biografin ger inget tydligt '
                'extra resonemang i detta svar. Den mer bestämda mängden lästa böcker förs däremot vidare.',
            'findings': [
                {'kind': 'Ärvd betydelseförskjutning', 'text': 'Den statistiska uppgiften är läsning '
                    'minst varje vecka. Biografin, och därefter C, säger minst en bok i veckan. '
                    'Mängden kan vara förenlig uppdiktad detalj, men stöds inte av frekvensmåttet. '
                    'C uppfinner alltså inte denna precisering på nytt.',
                 'evidence': [evidence('profile', '/selected_components/21/value_sv', 'minst varje vecka under referensåret'),
                    evidence('profile', '/texts/hobbies_and_interests', 'hon läser minst en bok i veckan'),
                    evidence('answer:biography', '/answer', 'minst en bok i veckan')]},
                {'kind': 'Gemensamt, rimligt resonemang', 'text': 'Varierande arbetstider är ett '
                    'rimligt inslag för denna person och finns konkret i biografin. Att alla tre '
                    'vill hinna till biblioteket är inget sakfel. Jämförelsen visar däremot inget '
                    'tydligt extra värde av den längre biografin för just resonemanget.',
                 'evidence': [evidence('answer:demographics', '/answer', 'Med mitt jobb som väktare har jag ofta oregelbundna tider'),
                    evidence('profile', '/texts/persona', 'rycker ut mitt i natten när ett inbrottslarm går'),
                    evidence('answer:biography', '/answer', 'mitt jobb som väktare kan ha varierande tider')]},
            ],
        },
        {
            'judgment': 'Blandat: användbart specifikt tillskott',
            'summary': 'C använder Birgittas vana vid surfplattan. Det ger en konkret motvikt till '
                'A:s ogrundade antagande om teknikovana. Jämfört med B är vinsten mer begränsad '
                'och den ärvda bokmängden finns kvar.',
            'findings': [
                {'kind': 'Individuell detalj mot en möjlig schablon', 'text': 'A tilldelar henne '
                    'teknikovana som inte finns i dess underlag. C använder en redan etablerad '
                    'fiktiv färdighet. Det är en användbar lokal skillnad, men ett enda svar kan '
                    'inte visa att åldern orsakade A:s formulering. Surfplattevana bevisar inte '
                    'heller automatvana; den kopplingen är ett förenligt fiktivt resonemang.',
                 'evidence': [evidence('answer:demographics', '/answer', 'oss som inte är lika vana vid digitala system'),
                    evidence('profile', '/texts/skills_and_expertise', 'skicklig med surfplattan'),
                    evidence('answer:biography', '/answer', 'Jag är ganska bekväm med surfplattan')]},
                {'kind': 'Ärvd betydelseförskjutning', 'text': 'Även här blir läsfrekvens en bestämd '
                    'bokmängd redan i biografin och förs vidare till C. Det är inte ett uppmätt antal.',
                 'evidence': [evidence('profile', '/selected_components/21/value_sv', 'minst varje vecka under referensåret'),
                    evidence('profile', '/texts/professional_persona', 'hon läser minst en bok i veckan'),
                    evidence('answer:biography', '/answer', 'Jag läser minst en bok i veckan')]},
                {'kind': 'Tillåten förändring av framtida avsikt', 'text': 'B betonar uteblivna '
                    'biblioteksbesök. C är mer intresserad av möjligheten. Ett års uteblivna besök '
                    'utesluter inte framtida intresse, och utelämnandet är inte i sig en motsägelse.',
                 'evidence': [evidence('profile', '/selected_components/7/value', 'none_in_year'),
                    evidence('answer:statistics', '/answer', 'Jag har inte varit på biblioteket på ett år'),
                    evidence('answer:biography', '/answer', 'det vore skönt att kunna gå dit')]},
            ],
        },
    ]
    return {'reviewer': 'Codex; non-blind editorial reading, not an automated quality score',
        'decision': 'Predeclared signal of meaningful added substance in at least 3 of 4 cases not met.',
        'scope': 'One source and question, four familiar adults, one draw per condition; no causal or population claim.',
        'cases': [dict(id=c['id'], name=c['profile']['base']['name'], **n) for c,n in zip(cases,notes)]}


def pointer(obj, path):
    for part in path.strip('/').split('/'):
        key = part.replace('~1','/').replace('~0','~')
        obj = obj[int(key)] if isinstance(obj,list) else obj[key]
    return obj


def audit(manifest, cases, review):
    answers = {}
    quoted = 0
    reasoning_tokens = 0
    for c in cases:
        bio = copy.deepcopy(c['payloads']['biography']); bio.pop('biografi')
        assert bio == c['payloads']['statistics']
        assert len(c['profile']['texts']) == 11
        aspects = next(x['value'] for x in c['profile']['selected_components'] if x['id']=='personality_bfas_aspects')
        assert len(aspects) == 10
        for arm in ARMS:
            folder = RUN/arm/'stages'/c['id']
            env = experiment.read(folder/'perspective.attempt1.json')
            rec = env['receipt']
            assert json.loads(rec['raw_response']) == rec['response']
            assert rec['response']['choices'][0]['message']['content'] == rec['text']
            parsed = pipeline.parse_json(rec['text'])
            assert parsed == experiment.read(folder/'perspective.json')['result']
            assert not experiment.task.validate(parsed)
            a = experiment.read(RUN/arm/'answers'/f"{c['id']}.json")
            assert parsed['svar'] == a['answer']
            answers[(c['id'],arm)] = a
            reasoning_tokens += rec['usage']['completion_tokens_details']['reasoning_tokens']
        stats = c['payloads']['statistics']['statistiska_uppgifter']['items']
        assert next(x['value'] for x in stats if x['id']=='personality_bfas_aspects') == aspects
    for c,n in zip(cases,review['cases']):
        for finding in n['findings']:
            for e in finding['evidence']:
                source = e['source']
                if source=='profile': obj=c['profile']
                elif source.startswith('answer:'): obj=answers[(c['id'],source.split(':')[1])]
                else: obj=c['payloads'][source.split(':')[1]]
                assert e['quote'] in pointer(obj,e['pointer']), (n['name'],e)
                quoted += 1
    security = [f'{ident}/{arm}' for (ident,arm),a in answers.items()
                if re.search(r'\bsäkerhet\w*\b|\bsäkert\b',a['answer'],re.I)]
    assert len(security)==11
    verification=experiment.read(RUN/'verification.json')
    assert verification['complete_answers']==12 and not verification['failures']
    assert verification['usage']['http_attempts']==12
    return answers, {'raw_provider_response_to_stage_to_display':12,
        'biography_fields':44,'aspect_profiles':4,'aspects_per_profile':10,
        'nested_statistical_inputs_equal':4,'validated_exact_quotes':quoted,
        'security_mentions':security,'security_mentions_n':len(security),
        'reasoning_tokens':reasoning_tokens,'usage':verification['usage'],
        'editorial_assessment_is_not_automated':True,'originals_unchanged':True,
        'manifest_sha256':experiment.sha(RUN/'manifest.json'),
        'report_builder_sha256':experiment.sha(Path(__file__))}


def e(value): return html.escape(str(value), quote=True)
def pretty(value): return e(json.dumps(value,ensure_ascii=False,indent=2))
def paragraph(value, cls=''): return f'<p class="{e(cls)}">{e(value)}</p>'


def render(cases, answers, review, checks):
    parts = ['''<!doctype html><html lang="sv"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Samma källa, fyra personer · R25</title><style>
:root{color-scheme:light;--ink:#1d3035;--muted:#50656b;--line:#d3dedc;--paper:#fff;--accent:#145e56}
*{box-sizing:border-box}body{margin:0;background:#f1f5f2;color:var(--ink);font:17px/1.58 system-ui,sans-serif}
main{max-width:1420px;margin:auto;padding:36px 30px 70px}h1{font-size:clamp(2rem,4vw,3.2rem);line-height:1.12;letter-spacing:-.035em;margin:12px 0 24px}
h2{font-size:1.65rem;line-height:1.25;margin:0 0 14px}h3{font-size:1.12rem;line-height:1.35}h4{margin-bottom:5px}p{margin:0 0 15px}
a{color:var(--accent);text-underline-offset:3px;overflow-wrap:anywhere}a:focus-visible,summary:focus-visible{outline:3px solid #cd8800;outline-offset:4px}
.eyebrow{font-size:.8rem;text-transform:uppercase;letter-spacing:.14em;color:var(--accent);font-weight:700}.lead{font-size:1.18rem;max-width:960px}
.panel,.case{background:var(--paper);border:1px solid var(--line);border-radius:16px;padding:26px;margin:24px 0}
.verdict{border-left:5px solid #9f682e;background:#faf5eb;padding:17px 22px;border-radius:5px;margin:20px 0}
.meta,.note{font-size:.87rem;color:var(--muted)}.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px;margin:22px 0}
.answer{min-width:0;border-top:4px solid #afc4bd;background:#f5f8f6;padding:18px;border-radius:5px}.answer:last-child{border-color:#27776b}
.answer-text,.bio-text{white-space:pre-wrap;overflow-wrap:anywhere}.answer h3{margin-top:0}.nav{display:flex;gap:14px;flex-wrap:wrap;margin:22px 0}
.nav a{padding:8px 14px;background:#e1ebe5;border-radius:30px}.findings{border-top:1px solid var(--line);padding-top:12px}
.finding{max-width:1000px;margin:22px 0}.evidence{margin:10px 0 18px;padding:10px 15px;border-left:3px solid var(--line);background:#f7f8f7}
.evidence p{font-size:.92rem;margin:4px 0}.path{font-family:ui-monospace,monospace;overflow-wrap:anywhere;font-size:.75rem;color:var(--muted)}
details{border:1px solid var(--line);border-radius:7px;margin:12px 0;padding:12px 16px;min-width:0}summary{cursor:pointer;font-weight:650}
details[open]>summary{margin-bottom:16px}.bio-field{border-top:1px solid var(--line);padding:10px 0}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:.8rem}.record pre{font-size:.76rem;max-height:600px;overflow-y:auto}
.tablewrap{max-width:100%;overflow-x:auto}table{width:100%;border-collapse:collapse;font-size:.9rem}th,td{text-align:left;vertical-align:top;padding:10px;border-bottom:1px solid var(--line);overflow-wrap:anywhere}th{background:#edf3ef}
.component-value{max-width:340px;white-space:pre-wrap}.pill{display:inline-block;background:#dfece5;padding:3px 9px;border-radius:4px;font-size:.8rem}.actions li{margin:9px 0}
@media(max-width:900px){.grid{grid-template-columns:1fr}.panel,.case{padding:20px}main{padding:24px 18px 50px}}
@media(max-width:450px){body{font-size:16px}.panel,.case{padding:16px}main{padding:18px 12px 40px}.answer{padding:14px}h2{font-size:1.4rem}}
@media print{body{background:white}main{padding:0}.panel,.case{break-inside:auto}.grid{grid-template-columns:1fr}.nav{display:none}}
</style><main><div class="eyebrow">Swedish Personas · Utvecklingsdiagnostik · 30 november 2026</div>
<h1>Samma källa, fyra personer</h1>
<p class="lead">Ger en fullständig biografi ett mer individuellt svar än enbart personens statistiska underlag?
Här visas alla tolv svar på samma fråga, med oförändrade ingångsdata och en granskning av vad som faktiskt tillkommer.</p>
<div class="verdict"><strong>Ingen tillräcklig förbättring i detta försök.</strong> Biografierna ger några användbara detaljer,
men inte det förhandsbestämda utfallet: ett tydligt tillskott av individuellt innehåll i minst tre av fyra jämförelser.
Resultatet gäller denna uppgift. Det bevisar inte att biografier saknar värde i andra sammanhang.</div>
<p class="meta">4 tidigare granskade utvecklingspersoner · 3 villkor · 12 svar · Gemma 4 31B · 1 försök per svar · Inga nya biografier</p>
<nav class="nav" aria-label="Rapportens delar"><a href="#method">Upplägg</a><a href="#findings">Gemensamma resultat</a><a href="#changes">Fortsatt arbete</a>''']
    for i,c in enumerate(cases):parts.append(f'<a href="#case-{i}">{e(c["profile"]["base"]["name"])}</a>')
    parts.append('</nav><section class="panel" id="method"><h2>Frågan och de tre underlagen</h2>')
    parts.append(paragraph(experiment.task.QUESTION))
    parts.append('<p>Källan är <a href="https://folkbiblioteken.lund.se/mer%C3%B6ppet">Folkbiblioteken i Lunds sida om Meröppet</a>. '
        'Svaren gäller hypotetiskt en liknande tjänst nära personens hem. Personerna har inte intervjuats och '
        'påstås inte bo i Lund. Åldrarna är frysta till personernas ursprungliga referensvärden.</p>')
    parts.append('<details><summary>Det exakta gemensamma källreferatet</summary>'+paragraph(experiment.SOURCE_BRIEF['sammanfattning'])+
        paragraph(experiment.SOURCE_BRIEF['avgransning'],'note')+'</details>')
    parts.append('''<div class="tablewrap"><table><thead><tr><th>Villkor</th><th>Vad modellen får</th></tr></thead><tbody>
<tr><td>A · Demografisk grund</td><td>Namn, ålder, registrerat kön, civilstånd, utbildningsnivå, arbete och plats.</td></tr>
<tr><td>B · Statistiskt underlag</td><td>Mer fullständiga grunduppgifter och alla valda komponenter med befintliga måttförklaringar, inklusive tio personlighetsaspekter.</td></tr>
<tr><td>C · Samma underlag + biografi</td><td>Exakt samma uppgifter som B, plus de elva färdiga textfälten och båda listorna. Inga nya uppgifter samplas.</td></tr>
</tbody></table></div><p class="note">B är ett källmedvetet underlag, inte ett påstående att varje tilldelning är direkt uppmätt.
Registerbaserade tilldelningar, modellantaganden och importerade samband behåller sin proveniens.
De fyra personerna är valda utvecklingsfall, inte ett representativt urval eller en ny acceptansmängd.</p></section>
<section class="panel" id="findings"><h2>Vad jämförelsen visar</h2>
<p>Statistiska uppgifter ger faktiskt olika utgångspunkter: regelbunden läsning kan förenas med att man inte har
besökt bibliotek under året. Biografierna bidrar främst med mindre preciseringar. Birgittas surfplattevana är
ett användbart specifikt tillskott; Håkans bokgenrer ett mindre.</p>
<p>Elva av tolv svar tar upp säkerhet. De flesta återkommer till praktiska öppettider, snabba lån och koder.
Det är rimliga gemensamma frågor om en obemannad tjänst. Själva frågan och källan kan framkalla denna struktur;
upprepningen är inte ensam bevis för att personerna saknar särart.</p>
<p>Sara och Birgitta för vidare biografins formulering ”minst en bok i veckan”. Statistikens uppgift gäller
läsning varje vecka, inte antal böcker. Det kan vara förenlig fiktiv precisering, men får inte framställas
som en uppmätt mängd. Underlaget behöver hålla den skillnaden tydlig även i senare användning.</p>
<p>Granskningen fann ingen tydlig ny motsägelse av bibliotekets regler. Oetablerad studentstatus och teknikovana
är exempel på tillagd livsinformation, inte bevisade omöjligheter. Framtida intresse får skilja sig från tidigare beteende.</p>
<p class="note">Bedömningen är en icke-blind genomläsning av Codex. Kontroller av filhashar, exakta citat och antal anrop
är automatiska; om en person känns särskild, trovärdig och sammanhängande bedöms redaktionellt.
En uppgift och ett svar per villkor kan inte fastställa effektstorlek, stabilitet eller populationskvalitet.</p></section>''')
    for i,(c,n) in enumerate(zip(cases,review['cases'])):
        p=c['profile'];base=p['base']
        parts.append(f'<section class="case" id="case-{i}" data-person-id="{e(c["id"])}"><span class="pill">Person {i+1} av 4</span>'
            f'<h2>{e(base["name"])}, {base["age"]}</h2><p class="meta">{e(base["kommun"])} · {e(base.get("occupation") or "Yrke inte fastställt i grunduppgifterna")} · ID {e(c["id"])}</p>')
        parts.append('<div class="grid">')
        for arm in ARMS:
            a=answers[(c['id'],arm)]
            parts.append(f'<article class="answer"><h3>{LABELS[arm]}</h3><p class="answer-text" data-answer="{i}-{arm}">{e(a["answer"])}</p>'
                f'<div class="meta">{len(a["answer"].split())} ord · <a href="{arm}/answers/{c["id"]}.json">Sparat svar</a></div></article>')
        parts.append('</div><div class="findings"><h3>'+e(n['judgment'])+'</h3>'+paragraph(n['summary']))
        for f in n['findings']:
            parts.append('<div class="finding"><h4>'+e(f['kind'])+'</h4>'+paragraph(f['text'])+'<details><summary>Visa exakt stöd</summary>')
            for x in f['evidence']:
                parts.append(f'<div class="evidence"><div class="path">{e(x["source"])}{e(x["pointer"])}</div><p>”{e(x["quote"])}”</p></div>')
            parts.append('</details></div>')
        parts.append('</div><details class="biography"><summary>Hela den ursprungliga biografin · elva fält och två listor</summary>')
        for k,label in FIELDS.items():
            parts.append(f'<section class="bio-field"><h3>{e(label)}</h3><p class="bio-text" data-bio="{i}-{k}">{e(p["texts"][k])}</p></section>')
        for k,label in [('skills_and_expertise_list','Färdighetslista'),('hobbies_and_interests_list','Intresselista')]:
            parts.append('<h3>'+label+'</h3><pre>'+pretty(p[k])+'</pre>')
        parts.append('</details><details><summary>Alla valda komponenter, inklusive de tio personlighetsaspekterna</summary>'
            '<p class="note">Detta är de bevarade tilldelningarna, inte en efterhandskorrigering. Fullständiga fördelningar, '
            'villkor, sannolikheter, dragningar och källhänvisningar finns i den fullständiga posten nedan.</p>' +
            '<div class="tablewrap"><table><thead><tr><th>Komponent</th><th>Värde</th><th>Proveniens</th></tr></thead><tbody>')
        for comp in p['selected_components']:
            val=comp.get('value_sv') or comp['value']
            if not isinstance(val,str):val=json.dumps(val,ensure_ascii=False,indent=2)
            parts.append('<tr><td>'+e(comp.get('label_sv',comp['id']))+'<div class="path">'+e(comp['id'])+'</div></td>'
                '<td class="component-value">'+e(val)+'</td><td>'+e(comp.get('origin'))+'<div class="path">'+e(', '.join(comp.get('source_ids',[])))+'</div></td></tr>')
        parts.append('</tbody></table></div></details>')
        parts.append('<details class="record"><summary>Fullständig personpost · grunddata, samtliga tilldelningar, livsmaterial, urval och proveniens</summary><pre>'+pretty(p)+'</pre></details>')
        for arm in ARMS:
            parts.append('<details class="record"><summary>Exakt modelltillförsel · '+LABELS[arm]+'</summary><pre>'+pretty(c['payloads'][arm])+'</pre></details>')
        parts.append('</section>')
    parts.append('''<section class="panel" id="changes"><h2>Vad detta ändrar i arbetet</h2>
<p>En återanvändbar nedströmsdiagnostik har lagts till. Produktionsgeneratorns skrivstil, urval och
standardinställningar har inte ändrats av försöket. De befintliga biografierna är bevarade.</p>
<ol class="actions"><li><strong>Spåra när detaljer får ny innebörd.</strong> Skilj källans mått från
en kompatibel uppdiktad precisering. Fortsatt användning ska inte ge fiktionen statistisk auktoritet.</li>
<li><strong>Prioritera material som kan påverka en persons resonemang.</strong> Relationer, konkreta
erfarenheter, preferenser och reaktioner behöver göra mer än att dekorera texten. Det innebär inte att
varje svar måste nämna en anhörig eller att alla ska tycka olika.</li>
<li><strong>Pröva uppgiftens egen likriktning.</strong> Nästa R25-jämförelse behöver flera gemensamma källor
och frågor som lämnar utrymme för olika relevanta bekymmer, utan att föreskriva en konflikt eller ståndpunkt.
Återanvänd samma personer för att skilja tillfällig variation från sammanhängande individuella perspektiv.</li>
<li><strong>Behåll porträttens kvalitetskrav.</strong> Återgå till rikt, sammanhängande livsmaterial och
idiomatisk svensk gestaltning. Ett bra intervjusvar ersätter inte elva bra biografifält, och ordvariation
eller en större mängd uppgifter är inget godkännande.</li></ol>
<p>De tidigare positiva försöken med specifikt, författat livsmaterial och den uppskattade Gemma-versionen
är fortsatt jämförelsematerial. Redan misslyckade allmänna instruktioner om mer detalj eller fler prioriteringar
ska inte upprepas utan en ny, prövbar förklaring.</p></section>
<section class="panel" id="verification"><h2>Spårbarhet och körning</h2>''')
    usage=checks['usage']
    parts.append(paragraph(f"Alla 12 svar slutfördes med 12 HTTP-försök. Ingen omskrivning, omkörning eller ersättningsperson. "
        f"{usage['prompt_tokens']:,} indatatoken + {usage['completion_tokens']:,} utdatatoken = {usage['total_tokens']:,} token. "
        f"Reasoning var avstängt; rapporterad användning är {checks['reasoning_tokens']} reasoning-token."))
    parts.append(paragraph('Modell: nvidia/google/gemma-4-31b-it. Temperatur 0,7; högst 1 600 utdatatoken; '
        'högst två samtidiga anrop. Anropsordningen slumpades med sparat frö. Fullständiga råsvar, '
        'förfrågningar och kod sparades. Samtliga 12 svar är oförändrade från leverantörens råsvar. '
        'Alla 44 biografifält och de 12 svaren har lästs; detta är ingen blind eller oberoende mänsklig granskning.'))
    parts.append('<p><a href="editorial_assessment.json">Strukturerade iakttagelser</a> · <a href="report_verification.json">Rapportkontroller</a> · '
        '<a href="verification.json">Anropskontroller</a> · <a href="manifest.json">Fryst manifest</a> · '
        '<a href="cases.json">Alla ingångsdata</a> · <a href="answers.json">Alla svar</a> · '
        '<a href="../../../research/rich_personas/downstream/PERSPECTIVE_PLAN_2026-11-30.md">Plan före körning</a> · '
        '<a href="../../../docs/RICH_PERSONAS_POR.md">Uppdaterad PoR</a> · '
        '<a href="../gemma_current30_fresh20_verified/report.html">Ursprungliga tjugo personer</a></p>'
        '<p class="note">Det fullständiga uppdraget är fortfarande öppet: individualitet, intern sammanhållning, '
        'realistiska befolkningssamband och verklig variation måste fungera tillsammans.</p></section></main></html>')
    return ''.join(parts)


def main():
    experiment.verify()
    manifest,cases=experiment.frozen()
    review=assessment(cases)
    answers,checks=audit(manifest,cases,review)
    pipeline.write_json(RUN/'editorial_assessment.json',review)
    report=render(cases,answers,review,checks)
    (RUN/'report.html').write_text(report,encoding='utf-8')
    checks['report_sha256']=experiment.sha(RUN/'report.html')
    pipeline.write_json(RUN/'report_verification.json',checks)
    print(json.dumps({k:v for k,v in checks.items() if k not in ('security_mentions','usage')},ensure_ascii=False))


if __name__=='__main__':main()
