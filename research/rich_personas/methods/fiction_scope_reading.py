"""Source-bound complete reading of the permission-only paired comparison."""
import json
from fiction_scope_run import ROOT,RUN,ARMS,frozen,read,sha


def main():
    _,cases=frozen()
    profiles={a:{p['id']:p for p in map(json.loads,(RUN/'arms'/a/'profiles.jsonl').read_text().splitlines())} for a in ARMS}
    ids={c['source_profile']['base']['name']:c['id'] for c in cases}
    findings=[]
    def add(title,description,quotes=()):
        refs=[]
        for name,arm,field,text in quotes:
            ident=ids[name];assert text in profiles[arm][ident]['texts'][field],(name,arm,field,text)
            refs.append({'id':ident,'arm':arm,'field':field,'quote':text})
        findings.append({'title':title,'description':description,'references':refs})
    add('Alla sex porträtt blir färdiga; inga statistiska rader tas bort.',
        'Samma 366 statistiska rader, 69 livsanteckningar, 64 valda ankare, fasta familje- och arbetsuppgifter samt tio aspekter når båda villkoren. Kandidaten får enbart ett uttryckligt utrymme att själv skapa förenliga vardagsdetaljer. Det visar att jämförelsen genomförs, inte att texten blir bättre.')
    add('Claes får tillbaka brädspelen men tappar sin valda utbildningsbakgrund.',
        'En kväll med Karin och brädspelen är en lokal vinst. Gymnasieutbildningen, som är ett prioriterat ankare, finns i kontrollen men inte i kandidaten. Många andra stycken förklarar fortfarande trygghet, stabilitet och återhämtning. Det blir ingen tydlig förbättring av hela porträttet.',[
        ('Claes Gillberg','fiction_scope','hobbies_and_interests','Ibland plockar han fram brädspelen för en kväll med Karin.'),
        ('Claes Gillberg','control','cultural_background','en gymnasial utbildning bakom sig'),
        ('Claes Gillberg','fiction_scope','career_goals_and_ambitions','bevara den goda rytmen i vardagen')])
    add('Claes: frekvens och hälsobetydelse förändras trots oförändrade ramar.',
        'Film är tilldelat minst månadsvis men inte varje vecka; kandidaten gör det till ett par gånger om året. Gott välbefinnande under två veckor och uppgiven läkares depressionsdiagnos under året fastställer inte en återställd depression. Färre än två självrapporterade alkoholkriterier fastställer inte frånvaro av beroendeproblem. Kontrollens formulering om beroendekriterier är också för stark.',[
        ('Claes Gillberg','fiction_scope','arts_persona','Ett par gånger om året ser han på film'),
        ('Claes Gillberg','fiction_scope','persona','det psykiska välbefinnandet känns återställt'),
        ('Claes Gillberg','fiction_scope','healthcare_persona','det har inte lett till några beroendeproblem'),
        ('Claes Gillberg','control','healthcare_persona','utan att uppfylla kriterier för ett beroende')])
    add('Johan: förenliga smådetaljer och några bättre källbesked, men fortsatt allmän personteckning.',
        'Katterna på soffan ger en vardaglig bild. Kandidatens månadsvisa naturvistelse och genomförda veckosemester ligger närmare uppgifterna än kontrollens veckovisa utflykter och beskrivning av reseförmåga. Båda versionerna får giftermålets tid rätt denna gång. Men mat, ambitioner och personlighet förblir allmänna omdömen; ärlighet, balans och pålitlighet ersätter utvecklade relationer. Resultatet är blandat, ingen tydlig helhetsvinst.',[
        ('Johan Andersson','fiction_scope','cultural_background','två katter som ofta tar upp större delen av soffan'),
        ('Johan Andersson','fiction_scope','sports_persona','ungefär en gång i månaden'),
        ('Johan Andersson','fiction_scope','travel_persona','har också genomfört en semesterresa på minst en vecka'),
        ('Johan Andersson','fiction_scope','persona','Det finns en ärlighet i hans sätt att vara'),
        ('Johan Andersson','fiction_scope','culinary_persona','en enkel och balanserad kost')])
    add('Martin får mer sinnesintryck, men inte ett rikare samspel.',
        'Dammsugarljud och hyvelns rytm är tillåtna vardagsuppfinningar och ger lokalt mer liv. Helheten kretsar ändå kring metod, ordningssamhet, trygghet och återhämtning. Saras, Leo och Maya stannar mest vid familjeuppgifter. Kyrkomedlemskapet får en förklaring om trygghet och tillhörighet, utan att detta utvecklar en särskild situation eller relation. Inte heller denna kandidat visar en tydlig helhetsförbättring.',[
        ('Martin Eriksson','fiction_scope','persona','dammsugarens monotona surrande och doften av städvätska'),
        ('Martin Eriksson','fiction_scope','persona','hyvelns rytm'),
        ('Martin Eriksson','fiction_scope','career_goals_and_ambitions','den harmoniska balansen mellan familjeliv, arbete och sina ideella åtaganden')])
    add('Mat och kultur visar att tillståndet att hitta på inte räcker.',
        'Alla sex kulturfält inleds med ”Kulturen tar sig …”. Matfälten får inga jämförbara handlingar som Julias pannkakssmet eller Fredriks fisk i ugnen. Kött eller fisk i Claes kandidat är förenlig fiktion, inte ett källfel, men förblir en mycket allmän uppgift. En maträtt är inte obligatorisk; bristen gäller egenart och vad personerna faktiskt gör med varandra.',[
        ('Claes Gillberg','fiction_scope','culinary_persona','de äter regelbundet rätter med kött eller fisk'),
        ('Martin Eriksson','fiction_scope','culinary_persona','en liten ritual som markerar övergången från arbetsdag till kväll')])
    add('Språk och värderande berättarröst behöver fortsatt arbete.',
        'Kandidaten innehåller de tydliga felskrivningarna ”transportlöster” och ”fåt”. Återkommande beröm och psykologiska förklaringar är redaktionella problem, inte automatiskt statistiska fel. Värme, en känsla eller en metafor får finnas; här ger de inte den konkreta individ som de föredragna exemplen visar.',[
        ('Claes Gillberg','fiction_scope','cultural_background','transportlöster'),
        ('Claes Gillberg','fiction_scope','hobbies_and_interests','ett sätt att fåt tystnad i huvudet')])
    source_checks=[]
    for c in cases:
        name=c['source_profile']['base']['name'];a={x['id']:x for x in c['source_profile']['selected_components']}
        if name=='Claes Gillberg':
            assert a['som_film']['value']=='monthly_less_than_weekly'
            assert a['alcohol_use_and_screen']['value']=='weekly_below_screen'
            assert 'base:education_level' in [p['id'] for p in c['payload']['prioriterade_uppgifter']]
            body=' '.join(profiles['fiction_scope'][c['id']]['texts'].values()).lower()
            assert 'gymnasi' not in body and 'utbild' not in body
            source_checks.append({'id':c['id'],'paths':['source_profile.selected_components[id=som_film]',
                'source_profile.selected_components[id=alcohol_use_and_screen]',
                'payload.prioriterade_uppgifter[id=base:education_level]'],
                'finding':'Film frequency altered; screen overinterpreted; selected education absent.'})
        if name=='Johan Andersson':
            assert a['som_outdoors']['value']=='monthly_less_than_weekly' and a['ulf_F556']['value']=='yes'
            assert c['source_profile']['base']['age']==40 and c['source_profile']['life_record']['timeline'][-1]['age']==30
            source_checks.append({'id':c['id'],'paths':['source_profile.selected_components[id=som_outdoors]',
                'source_profile.selected_components[id=ulf_F556]','source_profile.life_record.timeline'],
                'finding':'Candidate nature/holiday statements closer to assigned measures; both marriage dates compatible.'})
    openings=[{'id':p['id'],'arm':a,'text':p['texts']['arts_persona'].split('.')[0]} for a in ARMS for p in profiles[a].values()]
    assert len(openings)==6 and all(o['text'].startswith('Kulturen tar sig ') for o in openings)
    reading={'title':'Tydligare utrymme för vardagsfiktion räcker inte',
        'subtitle':'Tre fiktiva personer · sex kompletta porträtt · samma fakta och tio personlighetsaspekter',
        'summary':'Ingen av de tre kandidaterna ger en tydlig helhetsförbättring. Utrymmet att skapa vardagsdetaljer förtydligas, men det ger ännu inte den rika personteckning som behövs. Varianten införs inte.',
        'decision':'do_not_advance','clear_whole_portrait_gains':0,
        'arm_titles':{'control':'Kontroll: föredragen svensk guide','fiction_scope':'Kandidat: uttryckligt vardagsutrymme'},
        'profile_hashes':{a:sha(RUN/'arms'/a/'profiles.jsonl') for a in ARMS},
        'method':['Kandidaten får ett tillägg i underlaget: den får själv skapa förenliga vardagliga handlingar, preferenser och gensvar även utan en tidigare livsanteckning. Källornas begränsningar skiljs från detta berättarutrymme. Alla statistiska rader, nej-svar, större omständigheter och tidigare detaljer finns kvar exakt.',
            'Detta är ett tillstånd att skapa en viss sorts fiktion, inte en lista över ämnen som varje person måste få. Samma enda slutskrivning används i båda villkoren; ingen kritiker eller omskrivningskedja läggs till.'],
        'findings':findings,'source_checks':source_checks,'culture_opening_screen':openings,
        'scope':'Codex har läst samtliga 66 fält och tolv listor, kontrollerat konkreta källuppgifter och jämfört med de föredragna Stig/Julia- och Fredrikreferenserna. Tre redan kända vuxna män är utvecklingsfall, inte ett representativt befolkningsurval. Läsningen är inte blind, oberoende mänsklig granskning eller ett automatiskt kvalitetspoäng. Ingen biografi har ändrats efter generation.',
        'pipeline':['Produktionsstandarderna ändras inte. Tillägget till skrivunderlaget är en forskningsvariant och klarar inte förhandskravet på två tydliga förbättringar utan försämring i det tredje porträttet.',
            'Behåll rätten till förenlig vardagsfiktion och den föredragna svenska guiden. Resultatet visar att ännu en generell instruktion om kreativitet inte löser problemet. Det motiverar varken strängare faktaförbud, ändrade personlighetskoefficienter eller ett extra modellomdöme efter varje text.',
            'Nästa steg är att granska den representation som faktiskt når skrivaren: skilj läsbar personinformation och exakta mätgränser från dubblerade kodvärden och teknisk proveniens. En kortare version får prövas först när varje källbetydelse, vald detalj och tyst begränsning kan följas till den. Minskad textmängd är inte i sig ett kvalitetsresultat.'],
        'inference':'Gemma: nvidia/google/gemma-4-31b-it. Temperatur 0,7; 8 192 utdatatoken per anrop. Sex nya svar, ett försök per anrop. Samtliga slutfördes. Ingen återspelning, ersättningsperson eller manuell textkorrigering.',
        'links':[['Fryst protokoll','manifest.json'],['Originalunderlag','cases.json'],['Bevarad information','coverage.json'],['Utfall och kostnader','summary.json'],['Läsning och källkontroller','editorial_reading.json'],['Förhandsplan','../../../research/rich_personas/methods/FICTION_SCOPE_PLAN_2026-11-29.md'],['Plan of Record','../../../docs/RICH_PERSONAS_POR.md']]}
    (RUN/'editorial_reading.json').write_text(json.dumps(reading,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'complete_fields_read':66,'lists_read':12,'quote_checks':sum(len(f['references']) for f in findings),'decision':reading['decision']}))


if __name__=='__main__':main()
