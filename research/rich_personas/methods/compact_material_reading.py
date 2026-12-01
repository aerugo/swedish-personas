"""Preserved non-blind editorial reading of all 25 received material passages."""
import json
import compact_material_run as run


def q(arm,index,quote):return {'arm':arm,'index':index,'quote':quote}
def source(ident,quote):return {'component_id':ident,'quote':quote}


def main():
    _,cases=run.frozen()
    notes=[
        {'judgment':'B ger lite mer konkret innehåll; C ger ingen tydlig vinst',
         'summary':'Fotografiet i B har ett motiv och en plats, men texten förklarar framför allt hur hobbyn lugnar honom. '
            'C återgår till en uppräkning av läsning, vänner, motion och religion. Ingen tydlig förändring mot ett mer individuellt berättarstoff.',
         'findings':[
            {'text':'B:s ljus över skärgården är en förenlig konkretisering. Den övergår snabbt i ett allmänt resonemang om tålamod, lugn och fysisk aktivitet.',
             'evidence':[q('plain_set',1,'försöker fånga det speciella ljuset över Stockholms skärgård'),q('plain_set',1,'en hobby som kräver tålamod, något han finner lugnande')]},
            {'text':'A gör återigen läsning varje vecka till minst en bok i veckan. C använder en frekvensformulering närmare källan, men den förbättringen ger inte i sig rikare stoff. '
                'Bokmängden kan vara förenlig fiktion; den är inte den samplade mätningen.',
             'evidence':[q('direct',0,'han läser minst en bok i veckan'),q('weighted_set',0,'Varje vecka avsätter han tid för läsning')],
             'source_evidence':[source('som_book_reading','Läst någon bok: minst varje vecka under de senaste tolv månaderna.')]},
         ]},
        {'judgment':'Ingen tydlig vinst av C; B saknas efter timeout',
         'summary':'C byter ämne till fornminnen och skogspromenader men behåller berättelsen om stillhet, digitalt brus och en stabil vardagsrytm. '
            'Även de två övriga viktade möjligheterna använder lugn, bearbetning eller trygghet som huvudförklaring.',
         'findings':[
            {'text':'Alternativen skiljer sig i aktivitet, men utvecklar få särskilda händelser eller val. Det valda förslaget gör utflykterna till en välbehövlig paus och rutinerna till stöd för stabilitet.',
             'evidence':[q('weighted_set',2,'en välbehövlig paus från vardagens digitala brus'),q('weighted_set',2,'upprätthålla en stabil vardagsrytm')]},
            {'text':'A säger att hon inte längre tror på Gud. Underlaget anger hennes nuvarande svar, inte en tidigare tro eller en förändring. '
                'Det är en ny historisk tolkning, inte ett statistiskt belagt förlopp.',
             'evidence':[q('direct',0,'Trots att hon inte längre känner en personlig tro på Gud')],
             'source_evidence':[source('belief_in_god','Tror på Gud: nej (nu).')]},
         ]},
        {'judgment':'C har ett användbart litet samspel, men samma återhämtningsberättelse',
         'summary':'Kottarna och promenaden med Leo ger C mer konkret samspel än B. Vinsten är begränsad: utflykten förklaras fortfarande genom balans, återhämtning och barnets glädje. '
            'Ett annat, inte valt C-alternativ förnekar dessutom en ekonomisk begränsning som finns i källan.',
         'findings':[
            {'text':'Leo gör mer än att bara finnas i hushållet. Att de samlar kottar är förenlig vardagsfiktion och ett lokalt tillskott. '
                'Men resten av stycket följer samma mall om att naturen väger upp ett krävande arbete.',
             'evidence':[q('weighted_set',1,'De samlar kottar och pratar om allt och inget'),q('weighted_set',1,'lika viktiga för hennes egen återhämtning som för Leos glädje')]},
            {'text':'Det tredje viktade alternativet är en klar betydelsekonflikt: hennes oförmåga att ersätta slitna kläder blir ett frivilligt hållbarhetsprojekt, '
                'och texten säger uttryckligen att det inte handlar om brist på medel. Att hushållsekonomin i stort går ihop utesluter inte den specifika begränsningen.',
             'evidence':[q('weighted_set',2,'ett slags personligt projekt i hållbarhet'),q('weighted_set',2,'För Sara handlar det inte om brist på medel')],
             'source_evidence':[source('ulf_E218','Har inte råd att ersätta slitna kläder med nya: ja.')]},
            {'text':'Det politiska alternativet i B ger ett språkproblem: hon läser dokumentärer. Det tilldelar också saklighet och nyans utan att visa hur hon resonerar.',
             'evidence':[q('plain_set',2,'Hon läser regelbundet dokumentärer och böcker'),q('plain_set',2,'hon håller sina åsikter sakliga och nyanserade')]},
         ]},
        {'judgment':'Nästan samma berättelse i B och C',
         'summary':'Båda kodvalda setförslagen börjar med exakt samma mening om surfplattan. De utvecklar spelandet som hjärngymnastik och en kontrast till läsning eller akademiska studier. '
            'Lennart finns med i C, men relationen får liten egen handling.',
         'findings':[
            {'text':'Samma inledning uppstår i två separata anrop. Att olika aktiviteter väljs i resten av uppsättningen räcker inte när förklaringarna återkommer.',
             'evidence':[q('plain_set',0,'Birgitta har hittat en oväntad glädje i surfplattans värld.'),q('weighted_set',0,'Birgitta har hittat en oväntad glädje i surfplattans värld.')]},
            {'text':'Spel och tidigare akademiska studier beskrivs som en skarp kontrast utan ett särskilt skäl i hennes liv. Det är en redaktionell svaghet, '
                'inte en bevisad omöjlighet. En ovanlig kombination behöver inte rättas till.',
             'evidence':[q('weighted_set',0,'Det är en skarp kontrast till hennes tidigare liv med akademiska studier och yrkesarbete')]},
         ]},
    ]
    # One checked example per received passage. This is a qualitative trace, not a quality classifier.
    phrases=[
        [('direct',0,'för att hålla tankarna pigga'),('plain_set',0,'en välbehövlig social stimulans'),
         ('plain_set',1,'något han finner lugnande'),('plain_set',2,'för att bevara traditionen'),
         ('weighted_set',0,'en känsla av balans'),('weighted_set',1,'ett sätt att koppla bort omvärlden'),
         ('weighted_set',2,'För att hålla sig pigg')],
        [('direct',0,'Hon uppskattar lugnet i att skapa något med händerna'),
         ('weighted_set',0,'ett lugn som kontrasterar mot den inre oro'),
         ('weighted_set',1,'som mest närvarande och trygg'),('weighted_set',2,'upprätthålla en stabil vardagsrytm')],
        [('direct',0,'den mentala paus hon behöver'),('plain_set',0,'en helt annan sorts ro'),
         ('plain_set',1,'den balans hon behöver'),('plain_set',2,'i ett större sammanhang'),
         ('weighted_set',0,'ett sätt att koppla bort de långa ronderna'),
         ('weighted_set',1,'hennes egen återhämtning'),('weighted_set',2,'för att kunna ge barnen en trygg uppväxt')],
        [('direct',0,'för att finna ett lugn i gemenskapen'),('plain_set',0,'strategier och pussel håller tanken skärpt'),
         ('plain_set',1,'en trygghet som kompletterar hennes vardag'),('plain_set',2,'kombination av aktivitet och återhämtning'),
         ('weighted_set',0,'hur spelen håller tanken alert'),('weighted_set',1,'som mest levande och engagerad'),
         ('weighted_set',2,'ett välbehövligt lugn')],
    ]
    ledger=[dict(id=c['id'],**q(arm,index,quote)) for c,group in zip(cases,phrases) for arm,index,quote in group]
    result={'reviewer':'Codex, non-blind, all 25 received passages read; no model judge',
        'decision_title':'Ingen av metoderna går vidare till fulla biografier.',
        'decision':'Det kompletta viktade villkoret ger inte tydligt bättre valt material i tre av fyra fall. '
            'Det oviktade villkoret är ofullständigt och visar ingen tydlig sådan förbättring i de tre mottagna fallen. '
            'Några små användbara detaljer finns, men de återkommande berättelsemönstren består.',
        'summary':[
            'Elva av tolv anrop returnerade giltig JSON: 25 textförslag, varav elva valdes av kod. '
            'Saga saknar det oviktade villkoret efter timeout. Inget förslag eller urval har ändrats efter läsningen.',
            'Alternativen byter ofta aktivitet men återgår till samma förklaringar: läsning ger lugn, hantverk ger återhämtning, '
            'motion ger balans och tro ger trygghet. Även de inte valda möjligheterna återanvänder dessa motiv. '
            'En sådan tolkning kan passa en enskild person; koncentrationen gör materialet mindre individuellt.',
            'Ett litet positivt tillskott är Sara och Leo som samlar kottar. Håkans fotografi av ljuset i skärgården är också mer konkret. '
            'Det räcker inte för att visa att denna konfiguration ger konsekvent rikare berättarstoff.',
            'Saras inte valda viktade förslag gör en faktisk begränsning i klädekonomin till ett frivilligt hållbarhetsval. '
            'Problemet finns alltså redan i det nya livsmaterialet, före den slutliga elvafältsförfattaren.',
            'Alla tidigare detaljanteckningar och biografitexter var borttagna ur prompten. Upprepningen kan därför inte enbart '
            'förklaras av att slutskrivaren kopierar de gamla formuleringarna. Försöket isolerar däremot inte vilken del av '
            'det återstående sammanhanget eller den nya instruktionen som orsakar mönstret.',
        ],
        'cases':[dict(id=c['id'],name=c['source_profile']['base']['name'],**n) for c,n in zip(cases,notes)],
        'interpretation_ledger':ledger,
        'next_steps':[
            'Behåll metoden som ett dokumenterat försök, utan produktionsaktivering eller ytterligare skrivaranrop. '
            'Resultatet gäller denna Gemma-konfiguration; det motbevisar inte Verbalized Sampling i allmänhet.',
            'Nästa mekanism att undersöka är vilket underlag som behövs för en konkret bit livsmaterial. '
            'Här får modellen hela den statistiska personposten för ett kort stycke, och resultatet blir ofta en minibiografi. '
            'En prövning med ett avgränsat, redan etablerat ämne måste behålla relevant familj, personlighet och sakbegränsningar '
            'samt redovisa vad som inte visas. Att korta bort nödvändiga begränsningar är ingen lösning.',
            'Rikt, sammanhängande berättande på naturlig svenska är fortfarande huvudkravet. Befolkningsmodell, fullständiga '
            'porträtt och återanvändning mot flera gemensamma källor behöver fortsatt prövas var för sig. Inget av dessa krav '
            'ersätts av fler ord, fler alternativ eller en större uppsättning ämnen.',
        ]}
    run.pipeline.write_json(run.RUN/'editorial_assessment.json',result)
    print(json.dumps({'findings':sum(len(n['findings']) for n in notes),'interpretation_examples':len(ledger)}))


if __name__=='__main__':main()
