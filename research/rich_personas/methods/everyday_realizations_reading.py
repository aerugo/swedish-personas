"""Full nonblind reading and faithful report of the six realization outputs."""
import hashlib
import json
import sys
from html import escape
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'src'))
from rich_report import render_report

RUN=ROOT/'artifacts/rich/gemma_everyday_realizations_pair3'
cases=json.loads((RUN/'cases.json').read_text())
profiles=[json.loads((RUN/'arms'/arm/'profiles'/(c['id']+'.json')).read_text())
          for c in cases for arm in ('control','realizations')]
manifest=json.loads((RUN/'manifest.json').read_text())
summary=json.loads((RUN/'summary.json').read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def quote(name,arm,field,text):
    p=next(p for p in profiles if p['base']['name']==name and p['experiment_arm']==arm)
    assert text in p['texts'][field]
    return {'id':p['id'],'name':name,'arm':arm,'path':'texts.'+field,'quote':text}


findings=[
    {'title':'Fredrik: kontrollen behåller familjen tydligare.',
     'description':'Kontrollen återger två små barn hos den andra föräldern och regelbundna helgträffar. Kandidaten får dessutom ett bortglömt plagg att lägga undan, men varken den detaljen eller själva boende- och kontaktarrangemanget når sluttexten. Båda behåller abstrakta världar, expertis och stresshantering. Kandidaten lägger också till en onödig negativ semesteruppgift. Detta är en materiell förlust av familjesammanhang, inte en slutsats om effekten i hela befolkningen.',
     'kind':'relative_relationship_regression',
     'references':[quote('Fredrik Björn','control','career_goals_and_ambitions','sina två små barn, som bor hos sin andra förälder'),
                   quote('Fredrik Björn','control','career_goals_and_ambitions','deras regelbundna träffar under helgerna'),
                   quote('Fredrik Björn','realizations','career_goals_and_ambitions','värnar om den tid han får med sina barn'),
                   quote('Fredrik Björn','realizations','travel_persona','Han har inte gjort någon längre semesterresa det senaste året')]},
    {'title':'Maria: nya handlingar överlever, men mycket av dem blir åter allmänna omdömen.',
     'description':'Hundleksaken och Leos sista klick ger konkret samspel. GitHub finns redan i kontrollen; kandidaten tillför klicket men förklarar det med att känna ägandeskap över processen. Skämtet ur boken återges utan att läsaren får veta vad de skämtar om, precis som i den generiska nya noten. Återhämtning, trygghet och inre balans dominerar fortfarande helheten. Kandidaten tappar också kontrollens picknick och skolavslutningsfotografier. Blandat resultat med lokala vinster, ingen klar helhetsförbättring.',
     'kind':'mixed_editorial_result',
     'references':[quote('Maria Wallin','realizations','persona','flyttar hon den med foten utan att ta blicken från skärmen'),
                   quote('Maria Wallin','realizations','skills_and_expertise','låter honom själv utföra det sista klicket för att han ska känna ägandeskap över processen'),
                   quote('Maria Wallin','realizations','arts_persona','egna interna skämt baserade på specifika meningar'),
                   quote('Maria Wallin','control','skills_and_expertise','tålmodigt visar sonen Leo hur versionshantering fungerar')]},
    {'title':'Lucas: en mindre kandidatfördel med kvarvarande förluster och språkfel.',
     'description':'Kandidaten återger läsningen med Saga och Leo, det samplade skämtet och viljan att själv dra åt skosnöret. Den undviker kontrollens obelagda friskförklaring och listans sociala handledning av yngre barn. Samtidigt försvinner Majas soffplats och Sagas självständiga utflykter; ordningsrollen kvarstår och ”kvällsmålena” är ett nytt språkfel. Den blå legobiten kommer tillbaka från oförändrat material och är inte ett nytt bibliotekstillägg. Samlad mindre fördel, under gränsen för en klar helhetsvinst.',
     'kind':'modest_relative_preference_with_limits',
     'references':[quote('Lucas Eriksson','realizations','healthcare_persona','Lucas insisterar på att dra åt den sista öglan helt själv för att visa sin självständighet'),
                   quote('Lucas Eriksson','realizations','arts_persona','en fras som de fortsätter att använda även efter att boken stängts'),
                   quote('Lucas Eriksson','control','healthcare_persona','Lucas är en frisk sjuåring'),
                   quote('Lucas Eriksson','realizations','hobbies_and_interests','kvällsmålena')]},
    {'title':'Det lilla biblioteket skapar redan upprepning.',
     'description':'Maria och Lucas drog samma mening-ur-boken-variant före inferens, och båda sluttexterna återger den som ett internt skämt. Det var en bevarad slumpkollision, inte efterhandsurval. Sju kontexter och 21 formuleringar är för litet för att belägga variationsrikedom i 100 000 porträtt. En rikare kombinationsrymd i teorin bevisar inte varierad svensk prosa.',
     'kind':'library_diversity_limit',
     'references':[quote('Maria Wallin','realizations','arts_persona','egna interna skämt'),
                   quote('Lucas Eriksson','realizations','arts_persona','ett eget internt skämt')]},
    {'title':'Källfakta och redaktionell fiktion bedöms var för sig.',
     'description':'Alla ursprungliga komponenter, personlighetsmått, notord och prioriteringsbeslut är identiska mellan armarna. Fredriks utbildningskategori är minst tre år; kontrollen anger exakt tre och kandidaten mer än tre. Ingen av preciseringarna följer direkt av kategorin. Marias oro och stress är faktiskt tilldelade; problemet är hur mycket av livet som förklaras genom dem. Lucas har ingen tilldelad friskhetsobservation. En negativ semesteruppgift kan vara sann men ändå onödig i ett porträtt. Befintliga motiv och betydelseglidningar i livsnoterna ska inte felaktigt tillskrivas detta tillägg.',
     'kind':'source_fidelity_and_editorial_distinction',
     'references':[quote('Fredrik Björn','control','cultural_background','läst i tre år efter gymnasiet'),
                   quote('Fredrik Björn','realizations','cultural_background','över tre års eftergymnasial utbildning')]},
]

(RUN/'profiles.jsonl').write_text(''.join(json.dumps(p,ensure_ascii=False)+'\n' for p in profiles))
reading={'summary':'Inga klara helhetsvinster: en familjeförlust, en blandad jämförelse och en mindre kandidatfördel. Det lilla fiktionsbiblioteket förs inte vidare på detta resultat.',
         'scope':'Icke-blind Codex-läsning av alla 66 fält och tolv listor mot frysta underlag och de föredragna Stig/Julia- och Fredrik Sunell-referenserna. Tre kända utvecklingspersoner, en färsk dragning per villkor; ingen oberoende mänsklig utvärdering eller populationsskattning.',
         'findings':findings,
         'per_person':{'Fredrik Björn':'Kontroll föredras; kandidaten förlorar den konkreta barnkontakten.',
                       'Maria Wallin':'Blandat; konkreta tillägg men fortsatt abstrakt återhämtningsram.',
                       'Lucas Eriksson':'Mindre kandidatfördel med kvarvarande förluster och ett nytt språkfel.'},
         'next_steps':['Behåll biblioteket som ett inaktivt forskningsförsök. Utöka inte mallmängden eller tvinga in fler detaljer för att rädda denna jämförelse.',
                       'Behåll samplade fakta, alla tio tillämpliga aspekter och varierad narrativ inkludering. En sannolikhetsmodell ska inte förstärkas för att producera tydligare karaktärer i text.',
                       'Användarens nästa beställning avslutar detta experiment: generera tjugo nya personer med den nuvarande integrerade generatorn och redovisa alla elva fält i en rapport.',
                       'Behåll samtliga tjugo dragna personer och redovisa eventuella fel och återställningar. Läs hela porträtten utan handredigering; bredare kvalitets- och populationsacceptans återstår.'],
         'profiles_jsonl_sha256':sha(RUN/'profiles.jsonl'),
         'decision':{'advance_library':False,'production_active':False,'recipe_accepted':False,
                     'all_completed_portraits_read':True,'clear_whole_portrait_gains':0,
                     'reason':'Predeclared two-clear-gains/no-material-regression screen not met.'}}
(RUN/'editorial_reading.json').write_text(json.dumps(reading,ensure_ascii=False,indent=2)+'\n')
registry=json.loads((Path(cases[0]['source_run'])/'registry.json').read_text())
data={'profiles':profiles,'manifest':{**manifest,'n':6,'recipe':manifest['version'],'stage_scope':'writer_only'},
      'summary':summary,'registry':registry,'failures':[],'sampled':[],'editorial_reading':reading}
html=render_report(data)
for i,p in enumerate(profiles):
    label='kontroll' if p['experiment_arm']=='control' else 'fiktiva tillägg'
    marker='<span class="eyebrow">Fiktiv person '+str(i+1)+'</span>'
    assert html.count(marker)==1
    html=html.replace(marker,'<span class="eyebrow">'+escape(p['base']['name']+' · '+label)+'</span>')
    name=p['life_record'].get('preferred_name') or p['base']['name']
    nav='href="#person-'+str(i)+'"><strong>'+escape(name)+'</strong>'
    assert html.count(nav)==1
    html=html.replace(nav,'href="#person-'+str(i)+'"><strong>'+escape(name+' · '+label)+'</strong>')
html=html.replace('>6 av 6 personer</p>','>6 av 6 porträttversioner</p>')
html=html.replace("people.length + ' personer'", "people.length + ' porträttversioner'")
notice=('<div class="notice"><strong>Tre personer · färsk kontroll och kandidat.</strong> '
        'Sex slumpade tillägg från ett litet fiktionsbibliotek prövas utan nya fakta '
        'eller prioriteringar. Alla texter visas oförändrade. Förhandskravet uppfylls '
        'inte; biblioteket förblir inaktivt. <a href="#editorial-reading">Läs bedömningen</a> · '
        '<a href="#material-additions">Se alla tillägg</a>.</div>')
marker='<nav class="top-links" aria-label="Rapportavsnitt">'
assert html.count(marker)==1;html=html.replace(marker,notice+marker)
material='<section class="overview" id="material-additions"><h2>Alla sex fiktiva tillägg</h2><p>Den ursprungliga anteckningen bevaras ordagrant. Tillägget är redigerbart råmaterial; dess sannolikhet är ett redaktionellt antagande, inte svensk beteendestatistik.</p>'
for c in cases:
    ledger=json.loads((RUN/'derivations'/(c['id']+'.json')).read_text())
    material+='<h3>'+escape(c['name'])+'</h3>'
    for e in ledger['edits']:
        material+='<p class="small muted">'+escape(e['note_id']+' · '+e['bank']+' · '+('prioriterad' if e['prioriterad'] else 'ej prioriterad'))+'</p><p>'+escape(e['before'])+'</p><blockquote>'+escape(e['addition'])+'</blockquote>'
material+='</section>'
marker='<h2>Vad ändras i produktionsflödet?</h2>'
extra=('<h3>Beslut från försöket · PoR v1.77</h3><p>Ingen produktionsstandard ändras. '
       'Prototypen väljer förenliga vardagstillägg med reproducerbara slumptal och '
       'sparar exakt proveniens. Den lägger inte till något modellsteg och ändrar '
       'inte egenskaper eller personlighetsmått. Fyra fokuserade tester passerar. '
       'Alla sex svar avslutas vid första försöket; totalt 113 703 token.</p>'
       '<p>Det tidigare manuellt författade materialet gav ett begränsat positivt '
       'resultat. Denna smala automatiska metod reproducerar inte det resultatet: '
       'enstaka handlingar överlever, men helhetsvinster uteblir och en familjerelation '
       'blir mindre tydlig. Upprepning märks redan i det lilla biblioteket.</p>'
       '<ol>'+''.join('<li>'+escape(s)+'</li>' for s in reading['next_steps'])+'</ol>'
       '<p><a href="editorial_reading.json">Läsning och exakta citat</a> · '
       '<a href="summary.json">Körning och token</a> · '
       '<a href="../../../research/rich_personas/methods/EVERYDAY_REALIZATION_RESULTS_2026-11-29.md">Resultat och begränsningar</a> · '
       '<a href="../saved_edit_policy_v1/audit.json">Separat audit av verkliga klassificeringar</a></p>')
assert html.count(marker)==1;html=html.replace(marker,marker+extra+material)
(RUN/'report.html').write_text(html)
print(json.dumps({'portraits_read':6,'fields_read':66,'lists_read':12,
                  'quotes_checked':sum(len(f.get('references',[])) for f in findings),
                  'report_sha256':sha(RUN/'report.html')}))
