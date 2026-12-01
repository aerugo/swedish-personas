"""Source-bounded editorial reading; not an automatic literary evaluator."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
RUN=ROOT/'artifacts/rich/gemma_readable_dossier_pair3'
CASES=json.loads((RUN/'cases.json').read_text())
IDS=[c['id'] for c in CASES]
ARMS=('control','readable_dossier')
profiles={a:{p['id']:p for p in map(json.loads,(RUN/'arms'/a/'profiles.jsonl').read_text().splitlines())} for a in ARMS}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def ref(arm,person,field,quote):
    assert quote in profiles[arm][IDS[person]]['texts'][field]
    return {'arm':arm,'id':IDS[person],'field':field,'quote':quote}


findings=[
 {'title':'Claes: mer dramatik, mindre konkret umgänge.',
  'description':'Kandidaten gör osäker läggning, depression och spel till en genomgående berättelse om inre kamp. Kontrollens öppning börjar i arbetet. Brädspelen med Karin eller vänner, ett valt ämne och en befintlig livsanteckning, försvinner helt ur kandidaten. Utbildningen finns kvar i båda. Helhetsbedömning: kandidaten är svagare.',
  'references':[ref('readable_dossier',0,'persona','spänningsfältet mellan trygghet och osäkerhet'),
                ref('readable_dossier',0,'career_goals_and_ambitions','försöker bryta mönster som riskerar att bli problematiska'),
                ref('control',0,'hobbies_and_interests','ett brädspel tillsammans med Karin eller vänner någon gång i månaden')]},
 {'title':'Claes: kliniska och personliga tolkningar går längre än underlaget.',
  'description':'Osäker självbild fanns redan i livsanteckning d21 och ska inte tillskrivas dossierändringen. Kandidaten förstärker den till kamp och lägger till medicinsk behandling av depressionen utan att denna behandling är etablerad i materialet. Båda versionerna förskjuter kostnadshindret från tillgång till bil till egen bil. I kandidaten står också det felaktiga boendena om människorna på boendet.',
  'references':[ref('readable_dossier',0,'healthcare_persona','parallellt med den medicinska behandlingen av depressionen'),
                ref('readable_dossier',0,'culinary_persona','ser till att boendena får rätt näring'),
                ref('readable_dossier',0,'persona','inte har råd med en egen bil')]},
 {'title':'Johan: mer uppskattande bedömning än personligt innehåll.',
  'description':'Kandidaten utvecklar lugn, noggrannhet, pålitlighet och balans utan motsvarande nya handlingar mellan Johan och Maria eller någon annan person. Kontrollens konkreta utbildnings- och vigselhistoria ersätts av ytterligare förklaringar av tro och tradition. Dessa vanliga fakta är inte obligatoriska ämnen, men ersättningen gör inte porträttet rikare. Helhetsbedömning: kandidaten är svagare.',
  'references':[ref('readable_dossier',1,'persona','att göra rätt för sig, att vårda sina relationer'),
                ref('readable_dossier',1,'career_goals_and_ambitions','en pålitlig kollega och partner'),
                ref('control',1,'cultural_background','För tio år sedan gifte han sig med Maria')]},
 {'title':'Johan: tydlig frekvensförskjutning.',
  'description':'Kandidaten skriver veckovisa promenader i naturen. som_outdoors är minst månadsvis men mer sällan än varje vecka under de senaste tolv månaderna. En senare spårning visar att veckovisa naturpromenader redan står i livsanteckning d12, där fotografering och naturvistelse har blandats. Dossiern behåller rätt statistiskt intervall men också den felaktiga äldre anteckningen. Sluttexten upprepar alltså en ärvd konflikt; felet uppstod inte först hos slutskribenten.',
  'references':[ref('readable_dossier',1,'sports_persona','De veckovisa promenaderna i naturen är en viktig del av hans rutiner')]},
 {'title':'Martin: familjen tunnas ut medan förklaringarna växer.',
  'description':'Kandidaten kallar Martin en trygg punkt, beskriver arbetet som meditation och förklarar hans samhällsengagemang genom migrationen. Leo och Maya finns namngivna i kontrollen och det fasta hushållet men försvinner ur kandidatens alla elva fält och listor. Täljkniven är tillåten vardagsfiktion; den gör dock inte relationerna mer levande. Helhetsbedömning: kandidaten är svagare.',
  'references':[ref('readable_dossier',2,'persona','en sorts meditation i det praktiska arbetet'),
                ref('readable_dossier',2,'persona','en trygg punkt för sin fru Saras och deras två styvbarn'),
                ref('control',2,'professional_persona','hennes två barn, Leo och Maya')]},
 {'title':'Martin: ett onödigt negativt besked och en ärvd frekvenskonflikt.',
  'description':'Diabetesmeningen kommer från ett faktiskt negativt självrapporterat basmått; den är alltså inte uppfunnen ur tomma intet. Den är ändå en onödig frånvaromening. Veckovisa politiska diskussioner går över den statistiska månadsfrekvensen, men livsanteckning d11 blandar redan ofta politik med vänner som träffas varje vecka. Båda versionernas årliga semesterformulering finns också i ett tidigare fiktivt utkast; statistiken fastställer bara en genomförd resa senaste året. Dessa ingångsproblem ska hållas isär från dossierns tekniska täckning.',
  'references':[ref('readable_dossier',2,'healthcare_persona','Han har inga problem med diabetes och lever ett balanserat liv.'),
                ref('readable_dossier',2,'hobbies_and_interests','vänner varje vecka för att diskutera aktuella samhällsfrågor')]},
 {'title':'Mer text blir inte mer vardagsliv.',
  'description':'Kandidaternas matfält beskriver måltider som gemenskap eller räknar upp vad maten inte är. De utvecklar inte något jämförbart med Fredriks fisk i ugn, Julias pannkakssmet eller Stigs dotter som köper teaterbiljetter. Sådana exempel är kvalitetsreferenser, inte obligatoriska ämnen. Kandidaterna har sammanlagt 328 fler ord än kontrollerna, utan en klar helhetsvinst.',
  'references':[ref('readable_dossier',1,'culinary_persona','utan några stora specialiteter eller strikta dieter'),
                ref('readable_dossier',0,'culinary_persona','måltiderna en naturlig del av det gemensamma livet i huset')]},
 {'title':'Formuleringarna förblir utbytbara.',
  'description':'Johan och Martin får båda den ordagranna formuleringen inte en man för stora gester eller högljudda deklarationer. Kulturöppningarna varierar något mer, men den centrala tonen och förklaringarna upprepas. Detta är en kontroll av exakta strängar och en redaktionell läsning, inte en automatisk kvalitetsklassificering.',
  'references':[ref('readable_dossier',1,'persona','inte en man för stora gester eller högljudda deklarationer'),
                ref('readable_dossier',2,'persona','inte en man för stora gester eller högljudda deklarationer')]},
]

for i,term in ((0,'brädspel'),(2,'Leo'),(2,'Maya')):
    p=profiles['readable_dossier'][IDS[i]]
    assert term.lower() not in json.dumps({k:p[k] for k in ['texts','skills_and_expertise_list','hobbies_and_interests_list']},ensure_ascii=False).lower()

source_checks=[]
for i,ident in [(1,'som_outdoors'),(2,'som_political_discussion')]:
    row=next(a for a in CASES[i]['source_profile']['selected_components'] if a['id']==ident)
    assert row['value']=='monthly_less_than_weekly'
    source_checks.append({'id':IDS[i],'component':ident,'value':row['value'],
                          'reference_period':row['reference_period']})
diabetes=next(x for x in CASES[2]['payload']['givna_forhallanden']['base']['health_observations'] if x['indicator']=='Diabetes')
assert diabetes['value'] is False
source_checks.append({'id':IDS[2],'base_observation':diabetes,'finding':'unnecessary negative; observed endpoint exists'})
source_checks.append({'id':IDS[0],'fixed_timeline':CASES[0]['payload']['givna_forhallanden']['liv']['timeline'][0],
                      'finding':'two-year schooling is established fictional history; not a newly invented narrowing'})

reading={'title':'Läsbart statistikunderlag: sex fullständiga porträtt',
 'subtitle':'Tre välkända utvecklingspersoner · Gemma 4 31B · Alla elva fält · Oförändrade modellsvar',
 'summary':'Ingen klar helhetsvinst i de tre paren. Den nya representationen införs inte i produktionen.',
 'arm_titles':{'control':'Kontroll: tidigare fullständigt underlag','readable_dossier':'Kandidat: läsbara statistikuppgifter'},
 'method':['360 granskade värdebeskrivningar och sex personlighetsrader har kontrollerats mot de ursprungliga tilldelningarna. Alla 366 rader, måttgränser, år, perioder och tysta begränsningar finns kvar. Numeriska personlighetskvitton ligger i en separat liggare.',
           'Alla fasta livsuppgifter, 69 berättelseanteckningar, 64 prioriteringar, ingångar och tio aspekter är oförändrade. Även stilguiden, temperatur 0,7 och gränsen på 8192 utdatatoken är desamma. Inga extra genereringssteg eller efterhandsrättningar används.',
           'Sex nya anrop avslutas utan omförsök. Kandidaten använder 15,6 procent färre indatatoken men ger 15,7 procent fler ord. Kortare indata och längre utdata räcker inte för ett godkänt skrivresultat.'],
 'findings':findings,
 'scope':'Codex har läst alla 66 fält och tolv listor. Jämförelsen är inte blind och personerna är välkända vuxna män från utvecklingsarbetet. Den visar inte populationens kvalitet eller hur ett färdigt recept fungerar på nya personer. Vanlig förenlig fiktion är tillåten; ny detalj är inte ett fel bara för att den saknar en egen statistikpost.',
 'pipeline':['Behåll den befintliga Gemma-stilguiden och produktionsvägen. Den granskade dossierprojektionen är en inaktiv forskningsvariant; faktatäckning och sex tester passerar, men den fördeklarerade skrivtröskeln gör det inte.',
             'Inför inte ytterligare komprimering eller allmänna kreativitetsinstruktioner som automatisk följd av detta försök. Underlaget har blivit kortare utan att personerna blivit mer levande.',
             'Nästa undersökning gäller livsmaterialets kvalitet: skilj verkliga scener och relationer från bedömningar av karaktär, återhämtning och identitetskamp. Spåra särskilt hur d21:s osäkra självbild och d11:s frekvensblandning uppstår. Använd den tidigare positiva jämförelsen med författade livsanteckningar som referens, utan att göra en scen eller motgång obligatorisk.',
             'Behåll den statistiska samplingen, all aspektvariation, de ovanliga kombinationerna och den nya verifierade persistensen. Starkare samband eller fler negativa livshändelser ska inte användas för att skapa skenbar individualitet. Bredare färsk acceptans återstår.'],
 'inference':'Modell: nvidia/google/gemma-4-31b-it på den auktoriserade NVIDIA-endpointen. Sex nya anrop, 134 070 token totalt. Modellutdata visas oförändrade.',
 'links':[['Fördeklarerat försök','../../../research/rich_personas/methods/READABLE_DOSSIER_PLAN_2026-11-29.md'],['Källtäckning','coverage.json'],['Källkontroller','source_checks.json'],['Kostnad och utfall','summary.json'],['Frysta körvillkor','manifest.json']],
 'profile_hashes':{a:sha(RUN/'arms'/a/'profiles.jsonl') for a in ARMS},
 'decision':{'clear_whole_portrait_gains':0,'pairs':3,'candidate_advanced':False,'production_active':False}}
(RUN/'source_checks.json').write_text(json.dumps(source_checks,ensure_ascii=False,indent=2)+'\n')
(RUN/'editorial_reading.json').write_text(json.dumps(reading,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'findings':len(findings),'verified_quotes':sum(len(f['references']) for f in findings),'decision':reading['decision']}))
