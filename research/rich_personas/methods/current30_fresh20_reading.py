"""Bind the completed full reading to the twenty unedited output records."""
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
RUN=ROOT/'artifacts/rich/gemma_current30_fresh20_verified'
read=lambda p:json.loads(p.read_text())
profiles=[json.loads(s) for s in (RUN/'profiles.jsonl').read_text().splitlines() if s.strip()]
notes=read(RUN/'reading_notes.json')
e=read(RUN/'execution_evidence.json')
d=read(RUN/'lexical_diagnostics.json')
assert sorted(n['index'] for n in notes['people'])==list(range(20))
assert all(n['all_eleven_fields_and_two_lists_read'] for n in notes['people'])

def quote(name,field,text):
 p=next(p for p in profiles if p['base']['name']==name)
 assert text in p['texts'][field], (name,field,text)
 return {'id':p['id'],'name':name,'path':'texts.'+field,'quote':text}

counts={r['term']:r['people'] for r in d['terms']}
findings=[
 {'title':'Fulla porträtt med användbara vardagsrelationer.',
  'kind':'editorial_strength',
  'description':'Samtliga tjugo personer har elva fält och båda listorna. Medianen är '+str(e['words']['median'])+' ord, med ett spann på '+str(e['words']['min'])+'–'+str(e['words']['max'])+'. Ella blir irriterad på Johan och de tävlar med tandkrämsskum; Sara läser med Leo och dansar till radion; Håkans arkivprojekt tränger undan städningen. Anna Anderssons två egna barn skiljs tydligt från styvdottern. Det ger personlighet och sammanhang utan obligatorisk tragedi. Ordantal och fulla fält är omfattning, inte bevis på litterär kvalitet.',
  'references':[quote('Ella Larsson','professional_persona','korsar Ella armarna och vägrar prata'),
                quote('Ella Larsson','sports_persona','vem som kan skapa mest tandkrämsskum'),
                quote('Sara Wågström','hobbies_and_interests','hon och Leo dansa till musiken från radion'),
                quote('Håkan Torstensson','professional_persona','vardagssysslor som städning får stå tillbaka'),
                quote('Anna Andersson','cultural_background','utöver de egna barnen Lukas och Saga bor även styvdottern Maja i hushållet')]},
 {'title':'De återkommande berättarmönstren är fortfarande tydliga.',
  'kind':'editorial_pattern_with_descriptive_counts',
  'description':'I detta urval förekommer balans-stammen hos '+str(counts['balans (word stem)'])+' av 20 personer, lugn-stammen hos '+str(counts['lugn (word stem)'])+', struktur-stammen hos '+str(counts['struktur (word stem)'])+' och ordet besitter hos '+str(counts['besitter'])+'. Det är exakta ord-/stamräkningar, inte personlighetsmått eller automatiska underkännanden. Läsningen visar samtidigt återkommande kontraster mellan två världar, aktivitet som återhämtning och berättarens beröm av vanlig kompetens. Ett enstaka lugnt liv eller en varm formulering är inte problemet; samma behandling av olika människor begränsar variationen.',
  'references':[quote('Björn Juncke','persona','rör sig mellan två världar'),
                quote('Eva Toukabri','persona','finner sin balans'),
                quote('Birgitta Risberg','skills_and_expertise','besitter en god läsförmåga')]},
 {'title':'Rena språkfel finns kvar i den visade originaltexten.',
  'kind':'language_errors',
  'description':'Lenas utbildning kallas en kortare programvara. Filip har dötts i kyrkan, där döpts avses. Saga träffas av sina vänner; Anna får frisk luft ocht tankestilla. Det är konkreta språkfel, skilda från redaktionella smakfrågor. Rapporten rättar dem inte i efterhand.',
  'references':[quote('Lena Nord','cultural_background','en kortare programvara'),
                quote('Filip Larsson','cultural_background','har han dötts i den lokala kyrkan'),
                quote('Saga Källarsson','hobbies_and_interests','träffas hon av sina vänner'),
                quote('Anna Zetterlind','sports_persona','ocht tankestilla')]},
 {'title':'Barnens hälsa försäkras utan ett tilldelat hälsounderlag.',
  'kind':'unsupported_health_assertions',
  'description':'Ella och Leo kallas friska; Filip sägs åtnjuta god hälsa. De tre barnen har inga tilldelade hälsokomponenter och grundposternas conditions och health_contact är okända. Det är därför modellpåståenden, inte resultat från hälsostatistiken. Att sakna hälsodata betyder varken frisk eller sjuk. De vanliga syskonlekarna är däremot tillåten vardagsfiktion och ska inte rensas bort för att de saknar en egen frekvenstabell.',
  'references':[quote('Ella Larsson','healthcare_persona','Ella är en frisk och aktiv flicka'),
                quote('Leo Andersson','healthcare_persona','Leo är en frisk tolvåring'),
                quote('Filip Larsson','healthcare_persona','Filip åtnjuter en god hälsa')]},
 {'title':'Fakta kan bevaras men ändå få en pålagd förklaring.',
  'kind':'fictional_interpretation_and_narrative_weight',
  'description':'Sagas lagföringshistorik får en berättelse om felsteg som hon lämnat bakom sig. Eva har en ovanlig men möjlig religionskombination som skribenten kallar paradox. Williams migration får bära en stor del av hans personliga utveckling. Fiktiva motiv får finnas, men de är inte statistiskt belagda orsaker och behöver inte bli ett standardmönster. Ovanliga kombinationer ska kunna stå kvar utan en obligatorisk försoning eller förklaring.',
  'references':[quote('Saga Källarsson','persona','en tid av felsteg som hon lämnat bakom sig men som format hennes vuxenliv'),
                quote('Eva Toukabri','healthcare_persona','Hennes andliga liv är präglat av en paradox'),
                quote('William Pizarro','persona','varje ny inlärd fras på svenska')]},
 {'title':'Vissa fält återger kategorier i stället för ett eget liv.',
  'kind':'editorial_specificity_gap',
  'description':'Lena spelar ett ospecificerat musikinstrument och är med i en idrotts- eller friluftsförening. Annas text nämner registerposition och screeningverktyg. Flera mat- och resefält berättar mer om samvaro eller återhämtning än om någon särskild måltid eller utflykt. Här finns fortfarande utrymme för den förenliga kreativa konkretisering användaren efterfrågat; lösningen är inte att kräva samma rätt, resa eller detaljtyp av alla.',
  'references':[quote('Lena Nord','hobbies_and_interests','ett musikinstrument'),
                quote('Anna Zetterlind','cultural_background','registrerad som barn i hushållet'),
                quote('Anna Zetterlind','healthcare_persona','screeningverktyg')]},
 {'title':'Slutförd leverans, med öppet redovisad återupptagning.',
  'kind':'technical_scope_and_limits',
  'description':'Första passet gav '+str(e['recovery']['original_complete'])+' färdiga personer och '+str(len(e['recovery']['original_failures']))+' stopp vid kontextbudgeten för rättningsanrop. Samma tjugo faktaposter och skrivinställningar behölls; de redan färdiga porträtten är exakt bevarade. Två återupptagningar löste två fall. För de sista två tillkom testade kodrättelser för en explicit hälsoreferens och två härledda födelseåldrar; därefter behövdes bara de saknade skrivstegen. Hela urvalet exporteras med noll tappade personer. Detta är ett aktuellt utvecklingsurval, inte en kontrollerad stiljämförelse eller en validering av sällsynta befolkningsandelar.',
  'references':[]}
]
for name in ('Ella Larsson','Leo Andersson','Filip Larsson'):
 p=next(p for p in profiles if p['base']['name']==name)
 assert p['base']['conditions'] is None and p['base']['health_contact'] is None
 assert not any(a['id'].startswith('health_') for a in p['selected_components'])
reading={
 'summary':'Tjugo kompletta, nya personer med flera användbara relationer och vardagshandlingar. Prosan är fortfarande ojämn: upprepade berättarmönster, språkfel och obelagda hälsopåståenden gör att detta är en leverans av nuvarande generator, inte ett godkännande för produktion.',
 'scope':'Icke-blind Codex-läsning av samtliga 220 fält och 40 listor, jämförd med de föredragna Stig/Julia-porträtten och användarens Fredrik Sunell-exempel. Källkontrollerna i fynden är riktade; detta är inte en full semantisk revision av varje fiktiv uppgift, en oberoende mänsklig bedömning eller ett extra modellgranskningssteg.',
 'findings':findings,'per_person_notes':'reading_notes.json',
 'profiles_jsonl_sha256':hashlib.sha256((RUN/'profiles.jsonl').read_bytes()).hexdigest(),
 'decision':{'requested_twenty_person_delivery_complete':True,'all_completed_portraits_read':True,
             'recipe_accepted':False,'production_active':False,'manual_prose_edits':False,
             'new_experiments_started_to_improve_this_sample':False},
 'next_steps':['Den aktuella försöksomgången är avslutad; visa hela urvalet och behåll resultat och fel för användarens bedömning.',
               'Kvarstående arbete i PoR gäller driftsäkerhet, naturlig och varierad prosa samt källtrogenhet. Ingen ny försöksgren eller produktionsaktivering ingår i denna leverans.']}
(RUN/'editorial_reading.json').write_text(json.dumps(reading,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'people_read':20,'fields_read':220,'lists_read':40,'quotes_checked':sum(len(f['references']) for f in findings)}))
