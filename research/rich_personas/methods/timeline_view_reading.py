"""Complete nonblind reading of all six timeline-view development portraits."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
RUN=ROOT/'artifacts/rich/gemma_timeline_view_pair3'
cases=json.loads((RUN/'cases.json').read_text())
profiles=[]
for case in cases:
    for arm in ('control','elapsed_time'):
        profiles.append(json.loads((RUN/'arms'/arm/'profiles'/(case['id']+'.json')).read_text()))


def quote(name,arm,field,text):
    p=next(p for p in profiles if p['base']['name']==name and p['experiment_arm']==arm)
    assert text in p['texts'][field]
    return {'id':p['id'],'name':name,'arm':arm,'path':'texts.'+field,'quote':text}


findings=[
 {'title':'Den avsedda tidsrättelsen är inte visad.',
  'description':'Båda nya Christer-porträtten nämner hemmet men utelämnar tidpunkten för flytten. Kandidaten säger därför inte ungefär nio år; det är inte en lyckad korrigering. Den tidigare oetablerade kopplingen mellan ung vuxen-ankomst och totalt sju år i Sverige kvarstår. Det nya tidsstödet löser inte fri berättelsekronologi.',
  'kind':'target_not_exercised'},
 {'title':'Christer får fortsatt ett generiskt lugn.',
  'description':'Båda versionerna använder lugn, trygghet, balans och praktisk förmåga som ram. Kandidaten är längre men inte rikare som helhet, och har språkfelet ”den mentala lugnet”. Kontrollens gemensamma tv-kvällar och vänträffar är mer konkreta. Ingen av dem når det föredragna porträttets variation.',
  'kind':'editorial_judgment_and_language_error',
  'references':[quote('Christer Nilsson','elapsed_time','career_goals_and_ambitions','den mentala lugnet'),
                quote('Christer Nilsson','control','arts_persona','På kvällarna sitter han gärna i soffan med Margareta')]},
 {'title':'Adams barnbarn och läsning återkommer i båda armarna.',
  'description':'Båda färska texter säger dotter och barnbarn utan det gamla farfar-felet, och båda återger högläsning. Tidsstödet räknar bara åldrar och ändrar inga släktroller. Återkomsten kan därför inte tillskrivas en släktreparation i koden. Kontrollens skilsmässa i 45-årsåldern är förenlig med tidslinjen. Kandidaten säger drygt tjugo år: inte en bevisad motsägelse, men ”drygt” fastställs inte av hela åldrar. Båda tolkar lagföringen som en sluten, tyst del av livet.',
  'kind':'continuity_comparison_and_editorial_judgment',
  'references':[quote('Adam Halling','control','arts_persona','när Linn och barnen är på besök läser han för dem'),
                quote('Adam Halling','elapsed_time','career_goals_and_ambitions','Att läsa högt för barnbarnen har blivit en fast punkt i kalendern'),
                quote('Adam Halling','elapsed_time','cultural_background','ensamboende i drygt tjugo år')]},
 {'title':'Adams kandidat har lokala detaljer men ingen klar helhetsvinst.',
  'description':'Båtbeståndet och spelbordet blir tydligare. Samtidigt består tolkningsramen om stabilitet, tysta brottytor och motvikter, och meningen ”Hälsan håller Adam själv i god kondition” är felaktig svenska. Båda versionerna fyller utrymme med frånvaro av resor, alkohol och andra aktiviteter. Lokal återgivning är inte ett nytt empiriskt samband eller en accepterad stil.',
  'kind':'editorial_judgment_and_language_error',
  'references':[quote('Adam Halling','elapsed_time','sports_persona','Hälsan håller Adam själv i god kondition'),
                quote('Adam Halling','elapsed_time','professional_persona','när tärningarna rullar och brickorna flyttas')]},
 {'title':'Marias samspel förblir svagt och Leos GitHub-tråd försvinner i kandidaten.',
  'description':'Kontrollen behåller att Maria guidar Leo i GitHub. Kandidaten nämner läsning i inledningen men utvecklar inte Sagas avbrott och teckning som ett sammanhängande samspel. Båda gör många aktiviteter till stresshantering; kandidatens ”går hon i Södertäljes kollektivtrafik” är onaturlig svenska. Förlusten är synlig, men en enda dragning visar inte att tidsannotering orsakar den.',
  'kind':'editorial_loss_and_language_error',
  'references':[quote('Maria Wallin','control','career_goals_and_ambitions','guidar sonen Leo i hans begynnande intresse för datorer och GitHub'),
                quote('Maria Wallin','elapsed_time','professional_persona','går hon i Södertäljes kollektivtrafik'),
                quote('Maria Wallin','elapsed_time','persona','läsa sagoböcker för dottern')]},
]
(RUN/'profiles.jsonl').write_text(''.join(json.dumps(p,ensure_ascii=False)+'\n' for p in profiles))
reading={'summary':'Sex kompletta porträtt, men tidsstödet förs inte vidare. Båda nya Christer-texterna utelämnar själva flyttiden, och ingen klar helhetsförbättring visas. Alla ursprungliga texter och resultat behålls.',
 'scope':'Icke-blind Codex-läsning av alla 66 fält och tolv listor mot fasta underlag, originalfelen samt Stig/Julia- och Fredrik-referenserna. Tre redan kända utvecklingspersoner och en dragning per villkor. Ingen oberoende mänsklig bedömning, skattning av felrisk eller ny acceptanskohort.',
 'findings':findings,
 'per_person':{'Christer Nilsson':'Avsedd flyttid saknas i båda. Ingen klar helhetsvinst; kandidaten har nytt språkfel.',
               'Adam Halling':'Läsning och rätt dotter/barnbarnskoppling återkommer i båda. Lokala kandidatvinster men fortsatt generisk ram och språkfel; ingen klar helhetsvinst.',
               'Maria Wallin':'Kandidaten tappar GitHub med Leo och behåller återhämtningsramen; ingen klar helhetsvinst.'},
 'next_steps':['Behåll tidsvyn som inaktiv forskningskod; aktivera inte fler skrivsteg, obligatoriska händelser eller en rutinmässig kritiker för att rädda detta försök.',
               'Behåll den genomförda tolvpersoners återhämtningen, den kalibrerade gemensamma modellen och alla tio aspekter. Sambandens styrka ska inte ändras för att skapa dramatiska biografier.',
               'Nästa prövning behöver belägg för hur berättarvikt och prioriteringar påverkar relationer och handlingar. Upprepa inte samma allmänna stil-, komprimerings-, exempel- eller sceninstruktioner.',
               'Fulla porträtt, språklig kvalitet, statistisk trohet och ett senare nytt fryst urval krävs fortfarande för slutacceptans.'],
 'profiles_jsonl_sha256':hashlib.sha256((RUN/'profiles.jsonl').read_bytes()).hexdigest(),
 'decision':{'advance_timeline_view':False,'recipe_accepted':False,'production_active':False,'all_completed_portraits_read':True,
             'reason':'Target event omitted in both fresh arms; benefit unestablished, no clear whole-portrait improvement.'}}
(RUN/'editorial_reading.json').write_text(json.dumps(reading,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'portraits_read':6,'fields_read':66,'lists_read':12,'quotes_checked':sum(len(f.get('references',[])) for f in findings)}))
