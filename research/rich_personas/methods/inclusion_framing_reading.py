"""Record a complete Codex reading; verify quotes and unchanged factual inputs."""
import hashlib
import json
from pathlib import Path
from inclusion_framing_run import ROOT, ARMS, frozen, read

RUN=ROOT/'artifacts/rich/gemma_inclusion_framing_pair3'


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    _,cases=frozen(RUN)
    profiles={a:{p['id']:p for p in map(json.loads,(RUN/'arms'/a/'profiles.jsonl').read_text().splitlines())} for a in ARMS}
    names={c['source_profile']['base']['name']:c['id'] for c in cases}
    findings=[]
    def add(title,description,quotes=()):
        refs=[]
        for name,arm,field,text in quotes:
            ident=names[name];assert text in profiles[arm][ident]['texts'][field],(name,arm,field,text)
            refs.append({'id':ident,'arm':arm,'field':field,'quote':text})
        findings.append({'title':title,'description':description,'references':refs})

    add('Samma innehåll och samma valda fakta i sex färska skrivningar.',
        'Samtliga 69 livsanteckningar och 64 prioriterade ankare bevaras mellan armarna, liksom alla statistiska ramar, tio aspekter och fasta familje-/arbetsuppgifter. Endast de deklarerade redaktionella signalerna tas bort. Den inversa projektionen återskapar exakt kontrollens indata. Ingen person eller skrivning ersätts.')
    add('Claes: viss lättnad, ingen tydlig helhetsvinst.',
        'Kandidaten behåller den öppna orienteringen och beskriver spelrisken utan kontrollens ospecificerade ekonomiska spänning. Men ett konkret arbetsintro ersätts av att finna ro i det metodiska. Bakgrunden börjar åter med en allmänt stabil uppväxt. Mat, ambitioner och tolkningar av återhämtning förblir generiska.',[
        ('Claes Gillberg','control','persona','hur taklyften ska manövreras'),
        ('Claes Gillberg','control','cultural_background','en ekonomisk spänning som inte alltid syns på ytan'),
        ('Claes Gillberg','inclusion','persona','finner ro i det metodiska'),
        ('Claes Gillberg','inclusion','persona','en lågmäld osäkerhet kring sin sexuella läggning'),
        ('Claes Gillberg','inclusion','cultural_background','Uppväxten i Sverige präglades av en stabil hemmiljö'),
        ('Claes Gillberg','inclusion','healthcare_persona','vilket visar på en förmåga till återhämtning')])
    add('Johan: brädspelen kommer tillbaka, men annat tappas.',
        'Kandidaten tar med brädspel med Maria och vänner i ett textfält; kontrollen har dem bara i listan. Båda behåller den rapporterade utsattheten utan den tidigare arkiverade textens påstådda psykiska påverkan. Kandidaten utelämnar däremot den valda gudstron och börjar bakgrunden med födelse/uppväxt. Ingen tydlig helhetsvinst.',[
        ('Johan Andersson','inclusion','hobbies_and_interests','brädspel med Maria och vänner några gånger per kvartal'),
        ('Johan Andersson','control','cultural_background','bär han på en personlig tro på Gud'),
        ('Johan Andersson','inclusion','cultural_background','Johan är född och uppvuxen i Sverige'),
        ('Johan Andersson','inclusion','healthcare_persona','en händelse som han själv har rapporterat')])
    add('Martin: familjen blir synlig tidigt, utbildningen försvinner.',
        'Kandidaten namnger Sara och hennes två barn redan i porträttet och behåller politiska samtal. Men den eftergymnasiala utbildningen, som finns i kontrollen, saknas i kandidatens elva fält. Stabilitet, ro och uppskattad rutin styr båda versionerna. Mindre redaktionell märkning ger inte ett tydligare individuellt liv.',[
        ('Martin Eriksson','inclusion','persona','hennes två barn, Leo och Maya'),
        ('Martin Eriksson','control','skills_and_expertise','Martin har en eftergymnasial utbildning'),
        ('Martin Eriksson','inclusion','persona','finner trygghet i det förutsägbara och det påtagliga'),
        ('Martin Eriksson','inclusion','arts_persona','samtalen ofta landar i diskussioner om politik')])
    add('Matfälten förblir tunna i alla tre par.',
        'Att flytta betoning skapar inte nya meningsfulla vardagsdetaljer. Matfälten kretsar kring måltidernas funktion, högtidsdekorationer och alkohol. Ingen av de sex texterna utvecklar en maträtt eller hur någon lagar eller äter den. Det är en konkret skillnad mot Fredrik och Julia, inte ett krav att varje person måste laga en namngiven rätt.',[
        ('Claes Gillberg','inclusion','culinary_persona','Måltiderna i hemmet är en del av den stabila vardagen'),
        ('Johan Andersson','inclusion','culinary_persona','halloween genom att dekorera tillsammans'),
        ('Martin Eriksson','inclusion','culinary_persona','för att fira något speciellt')])
    add('Berättarens beröm och förklaringar finns kvar.',
        'Kandidaten gör Johans högläsning till bevis för en mjuk sida, Claes hantverk till meditativt lugn och Martins allmänhälsa till ett bredare påstående om att inga större besvär finns. Vanlig värme eller en förenlig motivation är inte i sig ett fel; den återkommande mallen ersätter här personlig konkretion och ibland måttens gränser.',[
        ('Johan Andersson','inclusion','arts_persona','har en mjuk sida som visar sig'),
        ('Claes Gillberg','inclusion','arts_persona','ett meditativt lugn'),
        ('Martin Eriksson','inclusion','healthcare_persona','han upplever inga större besvär i vardagen')])
    add('Bakgrundsingången blir mindre styrd men inte säkert mer varierad.',
        'Claes och Johan återgår i kandidaten till födelse/uppväxt som inledning. Martin börjar åter med migration. Det visar att det inte räcker att ta bort den valda ingången. Försöket ändrar fyra närliggande signaler tillsammans och kan inte avgöra vilken som påverkar en enskild mening.')
    add('En tydlig begränsning i underlaget kvarstår.',
        'Flera fraser om att koppla av, få lugn och ro eller skapa en stabil vardag finns redan i livsanteckningarna. Kandidaten behåller dem avsiktligt. Samtidigt uppstår standardiserade personbeskrivningar även utan de borttagna etiketterna. Resultatet stöder ingen slutsats att ett visst sällsynt drag eller personlighetsvärde måste tas bort.')
    add('Beslut: inte avancera denna projektion.',
        'Ingen av tre kandidater visar en tydlig helhetsförbättring. Kravet på minst två klara vinster uppfylls inte. Behåll den föredragna guiden och produktionsbeteendet; lägg inte till denna variant eller ännu en rutinmässig redigeringsrunda. Ordantal, fullständiga fält och förbättringar i enstaka meningar är otillräckliga.')

    # Check negative findings against all fields, not only the excerpts.
    j=names['Johan Andersson'];m=names['Martin Eriksson']
    assert any(a['id']=='belief_in_god' for a in cases[1]['payloads']['control']['prioriterade_uppgifter'])
    assert 'gud' not in ' '.join(profiles['inclusion'][j]['texts'].values()).casefold()
    assert 'eftergymnasial' in cases[2]['source_profile']['base']['education_level']
    assert 'utbild' not in ' '.join(profiles['inclusion'][m]['texts'].values()).casefold()
    for arm in ARMS:
        assert set(profiles[arm])==set(names.values())
        for c in cases:
            p=profiles[arm][c['id']]
            assert len(p['texts'])==11 and all(p['texts'].values())
            for k in ('base','initial_components','selected_components','life_record','established_work','narrative_selection'):
                assert p[k]==c['source_profile'][k],(arm,c['id'],k)
    motifs={arm:sum('en man som' in p['texts']['persona'].casefold() for p in profiles[arm].values()) for arm in ARMS}
    reading={'profile_hashes':{a:sha(RUN/'arms'/a/'profiles.jsonl') for a in ARMS},
        'summary':'Alla sex porträtt blev färdiga. Färre redaktionella signaler ger lokala förbättringar men ingen tydlig helhetsvinst i något av de tre paren. Varianten avanceras inte.',
        'scope':'Codex har läst samtliga 66 fält och tolv listor mot de frysta indata och de föredragna Stig/Julia- samt Fredrikreferenserna. Detta är en modellbaserad redaktionell läsning, inte oberoende mänsklig bedömning eller ett statistiskt kvalitetspoäng. Tre riktade utvecklingsfall; inga texter ändrade efter läsningen.',
        'findings':findings,'fields_read_per_portrait':11,'lists_read_per_portrait':2,
        'decision':{'clear_pair_improvements':0,'required':2,'advanced':False,'production_defaults_changed':False},
        'motif_screen':{'phrase':'en man som','portrait_field_counts':motifs,'interpretation':'Small-panel repetition diagnostic, not a quality score or population estimate.'},
        'references':{name:sha(ROOT/name) for name in ('artifacts/rich/gemma_styleguide_v1_8k/profiles.jsonl','research/rich_personas/methods/user_style_target_fredrik.json')}}
    (RUN/'editorial_reading.json').write_text(json.dumps(reading,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'read_fields':66,'read_lists':12,'verified_quotes':sum(len(f['references']) for f in findings),'decision':reading['decision'],'motifs':motifs}))


if __name__=='__main__':main()
