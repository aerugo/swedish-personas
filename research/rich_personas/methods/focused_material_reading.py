"""Non-blind reading after all twelve frozen material responses completed."""
import json
import focused_material_run as run


def q(a,s):return {'arm':a,'quote':s}


def main():
    _,cs=run.frozen()
    notes=[
        {'judgment':'Mer innehåll om spelandet, men fortfarande ett allmänt mönster',
         'summary':'B utvecklar det sociala tillfället och nämner Monopol. C håller också ihop ämnet, men blir mindre specifikt. '
            'Båda betonar koncentration, stimulans och avslappnad samvaro. Det är en begränsad vinst jämfört med A:s allmänna sammanfattning.',
         'findings':[
            {'text':'B har en konkret spelreferens och låter Birgitta vara med. Formuleringen om att hon ser på eller deltar väljer däremot inte något särskilt samspel. '
                'C ersätter spelreferensen med generella strategispel.',
             'evidence':[q('focus_full','ett klassiskt Monopol eller något mer modernt'),q('focus_full','medan Birgitta ser på eller deltar i rundan'),q('focus_reduced','klassiska strategispel där turen kan vända på ett enda drag')]},
            {'text':'B innehåller språkfelet ”ett glimt”. Att växla mellan några gånger i månaden och en viktig punkt i veckan är också otydligt, '
                'men den senare formuleringen är inte ensam bevis för en motsägande spelfrekvens. A:s nya historiska biografi varje vecka är en precisering som inte följer av läsfrekvensmåttet.',
             'evidence':[q('focus_full','med ett glimt i ögat'),q('focus_full','en viktig punkt i veckan'),q('whole_person','Varje vecka fördjupar han sig i en ny historisk biografi')],
             'source_evidence':[{'component_id':'som_book_reading','quote':'Läst någon bok: minst varje vecka under de senaste tolv månaderna.'}]},
         ]},
        {'judgment':'Användbar fördjupning av ämnet, begränsad individuell särart',
         'summary':'B anger vad Saga letar efter: uppgifter om Vellinges bebyggelse. C kopplar fotografier och dokumentation till hantverket. '
            'Det ger mer användbart arkivmaterial än A, men båda återvänder till tystnad, metodiskt arbete och att koppla bort omvärlden.',
         'findings':[
            {'text':'Det finns konkreta förenliga tillskott. B ger henne ett sökämne och anteckningar; C låter henne dokumentera fynd med kameran. '
                'C är inte en tydlig ytterligare förbättring över B, och de gemensamma tolkningarna av lugn och avskärmning finns kvar.',
             'evidence':[q('focus_full','specifika detaljer om Vellinges bebyggelse'),q('focus_full','en motvikt till vardagens digitala brus'),
                         q('focus_reduced','dokumenterar sina fynd med kameran'),q('focus_reduced','ett sätt att koppla bort omvärlden')]},
         ]},
        {'judgment':'B ger den tydligaste lokala förbättringen; C tappar samspelet',
         'summary':'I B virkar Sara en särskild pläd, och Leo försöker lära sig. Det är en meningsfull konkretisering jämfört med A. '
            'I C blir Leo åter en åskådare. Återhämtning från arbetet är fortfarande den återkommande förklaringen i alla tre.',
         'findings':[
            {'text':'B innehåller ett projekt och en handling mellan två personer. Det behöver inte förkastas för att ordet tålmodigt finns med. '
                'C:s specificerade ullgarn tillför mindre när Leo bara tittar på.',
             'evidence':[q('focus_full','en stor, mönstrad pläd i dova gröna toner'),q('focus_full','Leo bredvid och försöker lära sig enkla maskor'),
                         q('focus_reduced','Ibland sitter Leo bredvid och tittar på när maskorna växer')]},
            {'text':'A beskriver lagning av kläder som ett val. Den specifika oförmågan att ersätta slitna kläder syns inte i texten. '
                'A förnekar inte uttryckligen bristen på pengar som ett tidigare försök gjorde; detta är en utplattning av begränsningen, inte samma direkta motsägelse. '
                'B och C låter begränsningen vara outtalad utan att förneka den. Den behöver inte redovisas i varje hantverksstycke.',
             'evidence':[q('whole_person','väljer hon att laga och sy om sina gamla kläder snarare än att köpa nytt')],
             'source_evidence':[{'component_id':'ulf_E218','quote':'Har inte råd att ersätta slitna kläder med nya: ja.'}]},
         ]},
        {'judgment':'Några vardagsdetaljer, men ingen tydlig skillnad i karaktär',
         'summary':'B låter Birgitta och Lennart spela var för sig bredvid varandra. C ger henne ett svårt pussel och låter Lennart betrakta henne. '
            'Båda beskriver spelen främst som mental träning och tillfredsställelse; fokus eller färre aktivitetsuppgifter löser inte det mönstret.',
         'findings':[
            {'text':'Parallellt spelande i B är en förenlig gemensam vardagsdetalj. C låter i stället Lennart le åt hennes koncentration. '
                'Andra personer tenderar därmed åter att bli uppskattande åskådare snarare än få egen handling.',
             'evidence':[q('focus_full','båda försjunkna i sina egna digitala världar'),q('focus_reduced','Lennart, som med ett leende betraktar hennes koncentration')]},
            {'text':'Att spel kan vara stimulerande är inget sakfel. Det återkommande språket om att hålla sinnet skarpt ger däremot svag individuell särart, '
                'särskilt när samma förklaring återkommer i de tidigare materialförsöken.',
             'evidence':[q('focus_full','spelen håller hennes sinne skarpt'),q('focus_reduced','ett sätt att hålla sinnet skarpt och koppla bort omvärlden')]},
         ]},
    ]
    result={'reviewer':'Codex, non-blind reading of all twelve received passages; no independent human panel',
        'decision_title':'Fokus hjälper delvis; inget villkor går vidare enligt förhandskriteriet.',
        'decision':'Det finns användbara lokala vinster, tydligast för Sara med hela underlaget. Ingen variant ger tydligt rikare valt material i minst tre av fyra fall. '
            'Det kortare underlaget sparar token men ger ingen konsekvent ytterligare kvalitetsvinst.',
        'summary':[
            'Alla tolv anrop slutfördes utan omkörning eller timeout. Samtliga texter visas oförändrade. B och C utvecklar det angivna ämnet mer än A, '
            'men att hålla sig till ämnet är inte samma sak som att måla en särskild människa.',
            'Det tydligaste tillskottet är Saras virkade pläd och Leo som försöker lära sig. Saga får också mer konkreta arkivsysslor. '
            'Dessa vinster ska bevaras i analysen även när försöket som helhet inte når kriteriet.',
            'Lugn, återhämtning, intellektuell stimulans och fasta rutiner är fortfarande vanliga förklaringar. Andra personer finns med men blir ofta åskådare. '
            'Det reducerade underlaget ger inte bättre samspel och kan ta bort ett användbart inslag, som Leos försök att lära sig.',
            'C behåller alla tio personlighetsaspekter och samtliga övriga sakuppgifter utanför de uttryckligen borttagna aktivitetsposterna. '
            'Ändå kvarstår samma berättartendens. Detta visar inte att personligheten saknar effekt; någon kontrollerad ändring av poängen gjordes inte.',
            'Färre aktiviteter minskar indatatoken med 25,4 procent jämfört med samma fokus och hela underlaget. Det är en verifierad kostnadsskillnad i detta försök, '
            'inte ett bevis för bättre svensk prosa, rätt populationsfördelning eller en färdig generator.',
        ],
        'cases':[dict(id=c['id'],name=c['source_profile']['base']['name'],**n) for c,n in zip(cs,notes)],
        'next_steps':[
            'Aktivera inte varianten som en färdig lösning och generera inte hela biografier enbart för att få fler exempel på samma problem. '
            'Fokuserad materialutveckling är en användbar partiell riktning, men behöver innehåll som ger människor egna sätt att välja, reagera och samspela.',
            'Undersök nu överföringen från de tio aspekterna till konkreta tendenser. En möjlig väg är att använda instrumentets frågenivå och empiriska samband '
            'för att sampla förenliga uttryck, i stället för att låta modellen själv översätta numeriska poäng till allmänna omdömen. '
            'Det kräver källgranskning och får inte göra tendenser till obligatoriska handlingar eller importerade data till svenska normer.',
            'Behåll den kompletta personposten, varierat berättarurval och möjligheten till ovanliga kombinationer. De elva biografifälten behöver senare prövas '
            'tillsammans mot de uppskattade Gemma-porträtten. Varken detta materialförsök eller en framtida personlighetsmodell ersätter den läsningen.',
        ],
        'execution_note':'Tolv förfrågningar gav tolv svar med stop och noll rapporterade reasoning-token. Känd användning: 183 168 indatatoken + 2 244 utdatatoken = 185 412 token. '
            'Ingen timeout, omskrivning, domarmodell eller ersättningsperson. Två tester och tolv offlineprov genom StageRunner passerade före körningen.'}
    run.pipeline.write_json(run.RUN/'editorial_assessment.json',result)
    print(json.dumps({'findings':sum(len(n['findings']) for n in notes),'reviewed_passages':12}))


if __name__=='__main__':main()
