"""Recorded complete-portrait reading and exact excerpts; not an API judge."""
import hashlib
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / 'artifacts/rich/gemma_life_reasoning_pair3'
read = lambda p: json.loads(p.read_text())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
CASES = read(RUN / 'cases.json')
IDS = [c['id'] for c in CASES]
ARMS = ('direct', 'thinking')
P = {a: {p['id']: p for p in map(json.loads, (RUN / 'arms' / a / 'profiles.jsonl').read_text().splitlines())} for a in ARMS}


def ref(a, i, f, q):
    assert q in P[a][IDS[i]]['texts'][f]
    return {'arm': a, 'id': IDS[i], 'field': f, 'quote': q}


findings = [
 {'title': 'Sofia: mer förklaring, mindre eget vardagsliv.',
  'description': 'Tankeläget gör migration, tro och utbildning till en sammanhängande förklaring av hennes omtanke och trygghetsbehov. Flera sådana tolkningar finns redan i de nya livsanteckningarna. Kontrollens spökmuffins med Maya försvinner. Båda versionerna är generiska; kontrollen är ändå starkare som helhet.',
  'references': [ref('thinking', 0, 'persona', 'Denna vilja att hjälpa andra bottnar i en komplex relation till hennes ursprung.'), ref('thinking', 0, 'persona', 'Integrationen i Sverige tog fart under gymnasietiden.'), ref('direct', 0, 'culinary_persona', 'bakar spökmuffins, något som alltid är en höjdpunkt för dottern Maya')]},
 {'title': 'Sofia: utbildningshistorien får nya påståenden.',
  'description': 'Underlaget anger gymnasial utbildning högst två år. Kontrollen gör den till avbrutna studier. Kandidatens livsanteckning förlägger utbildningen till Sverige och sluttexten lägger till språkinlärning och en avgörande integrationsroll. Vuxenstudier är möjliga; problemet är nya betydande historiska påståenden utan motsvarande redovisat modellantagande. Kandidaten gör också det breda hälsosvaret bra eller mycket bra till det enskilda svaret bra.',
  'references': [ref('direct', 0, 'cultural_background', 'innan hon valde att avbryta studierna'), ref('thinking', 0, 'persona', 'inte bara gav henne språket'), ref('thinking', 0, 'healthcare_persona', 'skattar hon sin allmänna hälsa som bra')]},
 {'title': 'Emelie: ovanliga kombinationer förklaras tillrätta.',
  'description': 'Muslimsk tillhörighet och medlemskap i Svenska kyrkan finns båda i underlaget och ska få samexistera. Kandidaten gör medlemskapet till ett sätt att balansera identitet och svensk kulturell förankring. Lagföringen blir djupare empati för elever, separationen en nödvändighet för Leo. Det är påhittade förklaringar, inte uppmätta samband. Dokumentärstunden med Leo är användbar vardagsfiktion, men helheten blir svagare.',
  'references': [ref('thinking', 1, 'cultural_background', 'För att balansera sin muslimska identitet med sin kulturella förankring i Sverige'), ref('thinking', 1, 'persona', 'format hans förmåga att se och förstå elever'), ref('thinking', 1, 'cultural_background', 'en stående tradition att se en dokumentär tillsammans varje vecka')]},
 {'title': 'Emelie: källmått, fiktion och språkfel är olika saker.',
  'description': 'Veckovis bokläsning blir minst en färdig bok i veckan. En sådan läsvana kan vara möjlig fiktion men är inte vad källan mäter; den ska inte redovisas som en uppmätt volym eller automatiskt som omöjlig. Kontrollens formulering att elvaårige Leo avslutade sin skolgång går längre än livsanteckningens skolavslutning. Kandidatens formella bönefrekvens är inte heller fastställd av ett icke-positivt svar på veckobön. Kontrollen är inte ett korrekt facit.',
  'references': [ref('thinking', 1, 'hobbies_and_interests', 'minst en bok i veckan'), ref('direct', 1, 'culinary_persona', 'När Leo avslutade sin skolgång'), ref('thinking', 1, 'cultural_background', 'ber sällan formellt')]},
 {'title': 'Fredrik: användbara nya detaljer, men inget tydligt helhetslyft.',
  'description': 'Kandidaten utvecklar sms och besök hos det barn som bor någon annanstans, gemensam kalenderplanering samt bachata och salsa. Naturfrekvensen ligger närmare tilldelningen och det osäkert avgränsade allmänna hälsosvaret upprepas inte. Detta ger en mindre fördel för kandidaten. Samtidigt återkommer samma ekonomiska spänning i porträtt och bakgrund, och nästan varje aktivitet förklaras som återhämtning. Kontakten med barnet är möjlig fiktion; att barnet inte längre bor hemma lägger däremot till en tidigare boendehistoria som inte är fastställd.',
  'references': [ref('thinking', 2, 'professional_persona', 'regelbundna sms och korta besök'), ref('thinking', 2, 'hobbies_and_interests', 'bachata och salsa'), ref('thinking', 2, 'cultural_background', 'en inneboende spänning i Fredriks liv')]},
 {'title': 'Fredrik: en förbättring av vissa källgränser.',
  'description': 'Kontrollen talar om regelbundna reservatsbesök trots ett intervall mer sällan än varje kvartal och väljer hälsosvaret någorlunda ur en bredare kategori. Kandidaten håller sig till månadsvis friluftsliv och enstaka reservatsutflykter samt beskriver de tilldelade lätta sömnbesvären. Personliga känslor kring ekonomin är tillåtna fiktiva val; de är inte nya självrapporterade stressmätningar eller belagda personlighetseffekter.',
  'references': [ref('direct', 2, 'travel_persona', 'regelbundna besök i nationalparker och naturreservat'), ref('direct', 2, 'healthcare_persona', 'Fredriks allmänna hälsa är någorlunda'), ref('thinking', 2, 'sports_persona', 'månadsvis ute i naturen')]},
 {'title': 'Mer beräkning löser inte materialproblemet.',
  'description': 'Tankeläget är verifierat i alla tre livssvar. Ändå dominerar korta källparafraser, omdömen och förklaringar av nytta eller återhämtning. Kandidaten ger 75 anteckningar och kontrollen 85; inga av dessa antal är ett kvalitetsmål. Slutporträtten blir ungefär lika långa. Det finns inga två tydliga helhetsvinster, så inställningen införs inte.',
  'references': []},
]

reading = {
 'title': 'Tankeläge i livsbyggaren: sex fullständiga porträtt',
 'subtitle': 'Tre tidigare utvecklingspersoner · Gemma 4 31B · Oförändrad slutskribent · Alla elva fält',
 'summary': 'Ingen tydlig helhetsvinst; en mindre kandidatfördel och två kontrollfördelar. Tankeläget införs inte i produktionsvägen.',
 'arm_titles': {'direct': 'Kontroll: direkt livsgenerering', 'thinking': 'Kandidat: livsgenerering med tankeläge'},
 'method': ['Båda livsvillkoren får identiska meddelanden med fullständiga källramar, samma familj, historia, arbete, prioriteringar och tio personlighetsaspekter. Endast inställningen enable_thinking skiljer livsanropen. Slutskribenten använder den oförändrade föredragna svenska stilguiden och direkt läge i båda villkoren.',
            'Alla tolv nya anrop avslutas på första försöket. Temperatur 0,7 och högst 8192 utdatatoken per anrop gäller även tankeläget. Dess resonemang ryms inom samma utdatabudget. Ingen kritiker, omskrivning eller korrigering av genererad text används.',
            'Kandidatens livssvar redovisar 1249, 1056 och 1874 resonemangstoken; de nio övriga svaren redovisar noll. Alla sex porträtt och samtliga 160 livsanteckningar är lästa. Kostnad och längd är beskrivningar av försöket, inte kvalitetsbetyg.'],
 'findings': findings,
 'scope': 'Icke-blind Codex-läsning av välkända utvecklingsfall, inte oberoende mänsklig granskning eller befolkningsvalidering. Planens första beskrivning av två kvinnor och en man var felaktig: Emelie har uttryckligen tilldelats manlig identitet och han. Den rättelsen är dokumenterad; ingen person eller begäran ändrades. Tidigare versioner av källmodellen har kvar kända begränsningar.',
 'pipeline': ['Behåll direkt läge och den befintliga Gemma-stilguiden. Försöket motiverar ingen produktionsinställning, större resonemangsbudget eller extra omskrivningssteg.',
              'Skilj mellan statistiska samband och berättarens påhittade orsaker. En ovanlig kombination behöver ingen särskild förklarande historia. Låt däremot vanliga konkreta reaktioner, val och relationer få vara fiktion.',
              'Källspårningen visar att vissa fel redan föds i livsanteckningarna. Den korrigerade dossierläsningen bevarar Johan-felet som ett ärvt frekvensproblem. Nästa materialmekanism behöver visa hur faktisk källinformation utvecklas till användbart vardagsstoff; ytterligare allmänna instruktioner eller mer beräkning räcker inte som hypotes.',
              'Behåll alla tio aspekter, oförändrade samplingssannolikheter och den verifierade persistensen. Bredare beroenden, källtransport, rik svensk prosa och senare färsk acceptans återstår.'],
 'inference': 'Modell: nvidia/google/gemma-4-31b-it på NVIDIA-endpointen. Tolv nya svar, 309 876 token totalt, varav 4179 resonemangstoken. Körningen tog cirka 372 sekunder med högst två samtidiga villkor. Alla modelltexter visas oförändrade.',
 'links': [['Fördeklarerat protokoll', '../../../research/rich_personas/methods/LIFE_REASONING_PLAN_2026-11-29.md'],
           ['Rättelse av panelbeskrivning', 'protocol_amendments.json'], ['Alla livsanteckningar', 'life_material.html'],
           ['Källspårning', '../life_material_trace_v1/audit.json'], ['Kostnad och utfall', 'summary.json'], ['Fryst körning', 'manifest.json']],
 'profile_hashes': {a: sha(RUN / 'arms' / a / 'profiles.jsonl') for a in ARMS},
 'decision': {'clear_whole_portrait_gains': 0, 'modest_candidate_preferences': 1,
              'control_preferences': 2, 'pairs': 3, 'candidate_advanced': False, 'production_active': False}}

sources = []
for c in CASES:
    selected = {'som_book_reading', 'som_outdoors', 'som_nature_reserve', 'weekly_prayer',
                'monthly_religious_attendance', 'health_good_general_health', 'health_stress_severity',
                'gender_identity_self_description', 'church_of_sweden_membership', 'personal_religious_affiliation'}
    sources.append({'id': c['id'], 'rows': [a for a in c['payloads']['notes']['components']['items'] if a['id'] in selected],
                    'fixed_core': c['fixed_core']})
(RUN / 'source_checks.json').write_text(json.dumps(sources, ensure_ascii=False, indent=2) + '\n')
(RUN / 'editorial_reading.json').write_text(json.dumps(reading, ensure_ascii=False, indent=2) + '\n')

esc = lambda s: html.escape(str(s), quote=True)
page = '<!doctype html><html lang="sv"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Livsanteckningar</title><style>body{max-width:1300px;margin:auto;padding:24px;background:#f3f2ed;color:#25332e;font:17px/1.6 system-ui}article{background:#fffefa;border:1px solid #d9ded5;border-radius:12px;padding:24px;margin:24px 0}.pair{display:grid;grid-template-columns:1fr 1fr;gap:36px}p{overflow-wrap:anywhere}small{color:#657066}a{color:#17624e}@media(max-width:800px){.pair{grid-template-columns:1fr}body{padding:12px}article{padding:16px}}</style><h1>Alla nya livsanteckningar</h1><p><a href="report.html">Till porträttjämförelsen</a>. Oförändrad genererad text; inga redaktionella omdömen inuti anteckningarna.</p>'
expected = []
for c in CASES:
    page += '<article><h2>' + esc(c['source_profile']['base']['name']) + '</h2><div class="pair">'
    for a in ARMS:
        page += '<div><h3>' + esc(reading['arm_titles'][a]) + '</h3>'
        for d in P[a][c['id']]['life_record']['details']:
            page += '<section><small>' + esc(d['id']) + '</small><p class="note">' + esc(d['text']) + '</p></section>'
            expected.append(d['text'])
        page += '</div>'
    page += '</div></article>'
page += '</html>'
(RUN / 'life_material.html').write_text(page)
(RUN / 'life_material_verification.json').write_text(json.dumps({'sha256': sha(RUN / 'life_material.html'), 'expected_notes': expected}, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({'findings': len(findings), 'quotes': sum(len(f['references']) for f in findings), 'notes': len(expected), 'decision': reading['decision']}))
