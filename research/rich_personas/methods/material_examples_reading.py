"""Nonblind Codex reading, tied to unchanged texts and original source frames."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / 'artifacts/rich/gemma_material_examples_pair3'
read = lambda p: json.loads(p.read_text())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
CASES = read(RUN / 'cases.json')
IDS = [c['id'] for c in CASES]
ARMS = ('direct', 'examples')
P = {a: {p['id']: p for p in map(json.loads, (RUN / 'arms' / a / 'profiles.jsonl').read_text().splitlines())} for a in ARMS}


def ref(a, i, f, quote):
    assert quote in P[a][IDS[i]]['texts'][f]
    return {'arm': a, 'id': IDS[i], 'field': f, 'quote': quote}


findings = [
 {'title': 'Sofia: några användbara detaljer, men fortfarande ett allmänt porträtt.',
  'description': 'Kandidaten behåller lagning av barnens kläder, bildredigering och politiskt intresse. Utbildningen beskrivs utan kontrollens påstående om exakt två års studier. Det är lokala förbättringar. Båda börjar ändå med lugn och utvecklar en berättarröst som förklarar balans, trygghet och återhämtning. Kandidatens nya sällskapsspel och halloween når inte sluttexten. Ingen tydlig helhetsvinst.',
  'references': [ref('examples',0,'hobbies_and_interests','lagar barnens utslitna kläder'), ref('examples',0,'persona','ett lugn som ofta är resultatet av en medveten ansträngning att hitta balans'), ref('direct',0,'persona','en lugn auktoritet')]},
 {'title': 'Emelie: ovanlig kombination blir återigen en förklarande historia.',
  'description': 'Underlaget tillåter muslimsk tillhörighet tillsammans med medlemskap i Svenska kyrkan. Kandidaten kallar kombinationen paradoxal och gör lagföringen till en av hans viktigaste livslärdomar. Båda versionerna hittar på en uppväxthistoria för kyrkomedlemskapet. Sådana tolkningar är inte skattade personlighetssamband. Kontrollens initiativrika lärare med ett belamrat skrivbord är något mer särskild; kandidaten blir mer allmän och förklarande. Kontrollen föredras, men är inget korrekt facit.',
  'references': [ref('examples',1,'cultural_background','en paradoxal tillhörighet'), ref('examples',1,'cultural_background','en av sina viktigaste livslärdomar'), ref('direct',1,'persona','rättningshögarna som breder ut sig över skrivbordet')]},
 {'title': 'Emelie: relationer och vardag förloras trots att materialet finns.',
  'description': 'Kandidatens livsanteckningar innehåller hamstern Buster och månatliga brädspel med Leo; båda försvinner ur samtliga elva fält och listor. Halloweenbakningen och användningen av egna foton i undervisningen överlever. Båda sluttexterna kallar Leo son, trots att den fasta familjekärnan bara etablerar ett boende barn och uttryckligen saknar registrerat eget barn. De upprepar också en alla hjärtans dag-måltid för barnet, nära ett kulturmönster användaren redan invänt mot. Detta är skilda frågor: familjeprecision, urval och kulturell trovärdighet.',
  'references': [ref('examples',1,'persona','relationen till sonen Leo'), ref('examples',1,'culinary_persona','På Alla hjärtans dag lagade han en speciell middag till Leo'), ref('examples',1,'culinary_persona','spökformade kakor')]},
 {'title': 'Fredrik: bättre familjeredovisning, men ny frekvensförlust.',
  'description': 'Kandidaten anger tre barn, två boende hemma, och bevarar den breda kategorin för självskattad allmän hälsa. Tjocka tröjor i ett kallt hem och katten i knät är tillåtna vardagliga påhitt. Samtidigt slår livsanteckning d24 ihop minst månadsvis friluftsliv och mer sällan än kvartalsvisa reservatsbesök till en kvartalsvis vana; sluttexten ärver det. Inledningen förstärker lätta sömnbesvär till sömnlösa nätter. Resultatet är blandat, utan tydlig helhetsvinst.',
  'references': [ref('examples',2,'cultural_background','pappa till tre barn, varav två bor i hemmet'), ref('examples',2,'professional_persona','tjocka tröjor'), ref('examples',2,'travel_persona','Någon gång per kvartal söker sig Fredrik ut till naturen eller ett naturreservat'), ref('examples',2,'persona','sömnlösa nätter')]},
 {'title': 'Personlighetssamband får inte bli obligatoriska motiv.',
  'description': 'Fredriks kontroll kopplar ramadanfirandet till föräldrarnas ursprung och beskriver det som en komplex relation till rötterna. Kandidaten tonar ned just detta men låter en utrikes född familjebakgrund ge naturlig interkulturell förmåga. Båda omger fritidsaktiviteter med samma förklaringar om mental hälsa och återhämtning. Vanliga motiv får vara fiktion; problemet är att samma förklaringsmönster tränger undan enskilda handlingar och relationer, inte att varje sådan mening i sig är förbjuden.',
  'references': [ref('direct',2,'cultural_background','en komplex relation till sina rötter'), ref('examples',2,'cultural_background','en naturlig medvetenhet om kulturella skillnader'), ref('examples',2,'career_goals_and_ambitions','nödvändiga investeringar i sin egen mentala hälsa')]},
 {'title': 'Kopieringskontrollen hittar inget tydligt innehållsövertagande.',
  'description': 'Inga av de visade exemplens kontrollerade personnamn återkommer. Sex fält eller anteckningar delar femordsfraser med exemplen, men alla är vanliga frekvensuttryck som minst en gång i veckan. Inget överfört kattinnehav eller separat partnerboende identifieras i läsningen. De tre kandidaterna får olika exempel men producerar, liksom kontrollerna, 30 korta anteckningar var. Det finns ingen tydlig överföring av exemplens utvecklade samspel. Avsaknad av strängträffar bevisar inte att exemplen saknar annan påverkan.',
  'references': []},
 {'title': 'Språket behöver fortfarande redaktionell utveckling.',
  'description': 'Kontrollen skriver livsmediepunkt och kandidaten kollegor kan skjutsas honom. Fredriks kandidat börjar med en behovskonstruktion med fel genus. Småfel är inte hela kvalitetsbedömningen, men de visar varför längre text och tekniskt lyckade anrop inte räcker. Urval, sammanhang och idiomatisk svenska måste fungera tillsammans.',
  'references': [ref('direct',1,'persona','hans livsmediepunkt'), ref('examples',1,'professional_persona','kollegor kan skjutsas honom'), ref('examples',2,'persona','ett behov av fysisk och mental utlopp')]},
]

reading = {
 'title': 'Källor till livsmaterial: sex fullständiga porträtt',
 'subtitle': 'Gemma 4 31B · Tre tidigare utvecklingspersoner · Varierade konkreta exempel · Alla elva fält',
 'summary': 'Ingen tydlig helhetsvinst i de tre paren. Exempelblocket införs inte i produktionsvägen.',
 'arm_titles': {'direct':'Kontroll: befintligt livsanrop','examples':'Kandidat: livsanrop med exempel'},
 'method': ['Kandidaten får två eller tre korta, källbundna exempel på hur statistiska uppgifter och etablerad fiktion kan utvecklas till vardagligt stoff. Fröet är fast. Exemplen kommer från andra personer, skiljer på underlag och nya påhitt och visas nedan via en separat sida.',
            'Alla tidigare uppgifter, deras ordning, familjekärnan, arbetet, prioriteringarna och de tio personlighetsaspekterna är identiska mellan villkoren. Kandidaten lägger till ett enda block i livsanropet. Slutskribenten får inte exemplen och använder samma föredragna svenska stilguide i båda villkoren.',
            'Alla tolv nya svar slutförs på första försöket, med direkt läge, temperatur 0,7 och 8192 utdatatoken. Ingen kritiker, omskrivning, textkorrigering eller extra materialgenerering används. Samtliga 66 fält, tolv listor och 180 livsanteckningar är lästa.'],
 'findings': findings,
 'scope': 'Icke-blind Codex-läsning av bekanta utvecklingsfall, inte en oberoende mänsklig granskning, färsk acceptansstudie eller uppskattning av befolkningseffekter. De femton biblioteksexemplen är författad fiktion från tre källpersoner; detta försök visar vuxenexempel från två av dem. Emelie har tilldelats manlig identitet och han. Äldre källmodellbegränsningar finns kvar.',
 'pipeline': ['Behåll den befintliga produktionsvägen. Biblioteket och urvalet är opt-in forskningskod; de nya exemplen klarar inte det fördeklarerade kravet på två tydligt bättre helhetsporträtt. Gör inte blocket större eller lägg till ett permanent extra anrop utifrån detta resultat.',
              'Personlighet och livsutfall ska kopplas med en kalibrerad gemensam sannolikhetsmodell. Redan tilldelade yrken och historier bevaras; nya utfall dras slumpmässigt. Alla tio aspekter och betydande individuell variation finns kvar. Författaren ska inte kompensera för generisk prosa genom starkare statistiska samband.',
              'Skilj på förekomst i personen, sannolikheten att välja en uppgift för texten och hur mycket plats den tar. En ovanlig egenskap bör ofta överleva urvalet men behöver inte dominera bakgrund, hobbyer och ambitioner. En utelämnad uppgift blir inte ett negativt populationsvärde.',
              'Nästa statistiska arbete följer J1–J4: källtransport och känslighet för domän/aspekt-bryggan, kompatibla beroenden och ett uttryckligt förfarande när en betingande uppgift ändras. Flera utfall får inte kopplas genom oberoende efterhandskorrigeringar.',
              'Nästa skrivdiagnos behöver undersöka faktiska lokala orsaker till att användbart samspel inte utvecklas och att konkreta detaljer försvinner. Återanvänd dessa svar före nya anrop. Den redan fungerande författade materialdiagnosen är en jämförelsepunkt, inte automatiskt en produktionslösning. Färsk acceptans och rika trovärdiga porträtt återstår.'],
 'inference': 'Modell: nvidia/google/gemma-4-31b-it på NVIDIA-endpointen. Tolv nya svar, 309 967 token totalt och noll resonemangstoken. Cirka 325 sekunder med högst två samtidiga villkor. Alla modelltexter visas oförändrade.',
 'links': [['Fördeklarerat protokoll','../../../research/rich_personas/methods/MATERIAL_EXAMPLES_PLAN_2026-11-29.md'],
           ['Alla exempel och livsanteckningar','life_material.html'], ['Överlappningskontroll','copying_checks.json'],
           ['Kontrollerade källramar','source_checks.json'], ['Kostnad och utfall','summary.json'], ['Fryst körning','manifest.json']],
 'profile_hashes': {a:sha(RUN/'arms'/a/'profiles.jsonl') for a in ARMS},
 'decision': {'clear_whole_portrait_gains':0,'mixed_pairs':2,'control_preferences':1,'pairs':3,'candidate_advanced':False,'production_active':False}}

sources = []
for c in CASES:
    selected = {'som_outdoors','som_nature_reserve','som_reading_to_child','som_board_games',
        'health_good_general_health','health_sleep_severity','health_stress_severity',
        'household_pet_cat','household_pet_other','church_of_sweden_membership','personal_religious_affiliation'}
    sources.append({'id':c['id'],'rows':[r for r in c['payloads']['notes']['components']['items'] if r['id'] in selected],
        'fixed_core':c['fixed_core']})
(RUN/'source_checks.json').write_text(json.dumps(sources,ensure_ascii=False,indent=2)+'\n')
(RUN/'editorial_reading.json').write_text(json.dumps(reading,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'findings':len(findings),'quotes':sum(len(f['references']) for f in findings),'decision':reading['decision']}))
