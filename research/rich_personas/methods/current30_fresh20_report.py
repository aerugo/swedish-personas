"""Render the current-generator delivery without changing any biography text."""
import hashlib
import json
import sys
from html import escape
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'src'))
from rich_report import load_run, render_report
RUN=ROOT/'artifacts/rich/gemma_current30_fresh20_verified'
read=lambda p:json.loads(p.read_text())
e=read(RUN/'execution_evidence.json')
reading=read(RUN/'editorial_reading.json')
notes=read(RUN/'reading_notes.json')
assert len(notes['people'])==20 and all(p['all_eleven_fields_and_two_lists_read'] for p in notes['people'])
data=load_run(RUN)
html=render_report(data)
html=html.replace('<title>Swedish Personas · Rika liv, förankrade i Sverige</title>', '<title>Swedish Personas · 20 nya porträtt · recept 0.30</title>')
html=html.replace('<h1>Rika liv, förankrade<br>i Sverige.</h1>', '<h1>20 nya porträtt.<br>Recept 0.30.</h1>')
for i,p in enumerate(data['profiles']):
    name=p['life_record'].get('preferred_name') or p['base']['name']
    full=p['base']['name']
    before='<span class="eyebrow">Fiktiv person '+str(i+1)+'</span><h2>'+escape(name)+'</h2>'
    assert html.count(before)==1
    html=html.replace(before,'<span class="eyebrow">Fiktiv person '+str(i+1)+'</span><h2>'+escape(full)+'</h2>')
    before='href="#person-'+str(i)+'"><strong>'+escape(name)+'</strong>'
    assert html.count(before)==1
    html=html.replace(before,'href="#person-'+str(i)+'"><strong>'+escape(full)+'</strong>')
notice=('<div class="notice"><strong>20 nya personer, utan handplockning eller handredigerad prosa.</strong> '
        'Alla 220 textfält och 40 listor visas i ursprungligt skick. '
        'Arbetsprofiler finns för '+str(e['export']['work_profile_count'])+' personer. '
        'Samtliga porträtt har lästs av Codex; bedömningen och kvarstående fel finns längre ned. '
        '<a href="#editorial-reading">Läs bedömningen</a> · '
        '<a href="profiles.jsonl">Fullständiga poster (JSONL)</a> · '
        '<a href="development_export/personas.parquet">Utvecklingsexport (Parquet)</a>.</div>')
marker='<nav class="top-links" aria-label="Rapportavsnitt">'
assert html.count(marker)==1;html=html.replace(marker,notice+marker)
# Correct the generic renderer's old locked-history description for this explicit
# development option. This changes report explanation only, never generated text.
old='Historiken och dess bedrägeridelmängd låses i redigeringssteget där kopplingen tillämpas; ursprung och tidsfönster bevaras. '
assert old in html
html=html.replace(old,'Den här körningen använder den explicita omdragningsoptionen: om en tillåten modellredigering ändrar kopplad historik räknas de berörda personlighetsmåtten om med samma modell. Ursprungligt tillstånd, redigering, tidsfönster och ny dragning sparas. ')
usage=format(e['usage']['total_tokens'],',').replace(',',' ')
brief=', '.join(k+': '+str(v) for k,v in e['writer_briefs'].items())
extra=('<h3>Aktiv metod i detta tjugopersonersurval</h3>'
 '<p>Det här avslutar den aktuella försöksomgången och visar generatorn som den står. '
 'Frö 202611291178 drog tjugo personer innan texterna skrevs. Ingen person valdes bort, '
 'ersattes eller hämtades från ett äldre porträtt. Alla personer är fiktiva.</p>'
 '<ol class="steps">'
 '<li><strong>Statistisk grund och olika liv.</strong> Befintliga svenska demografi-, hushålls-, '
 'utbildnings- och yrkesunderlag kombineras med källmärkta biografiska komponenter. '
 'Värden från en källa, importerade samband och modellantaganden hålls isär i underlaget. '
 'Inget ämne, trauma eller brott är obligatoriskt i en biografi.</li>'
 '<li><strong>Fem domäner och tio aspekter.</strong> Svenska PIAAC-data förankrar de breda '
 'personlighetsdragen. Tio BFAS-aspekter samplas med en schweizisk kovariansstruktur och en '
 'uttryckligen antagen koppling mellan instrumenten. Yrkes- och historiksamband påverkar '
 'sannolikheter med kvarvarande individuell variation. Historiklänken bygger på importerad '
 'forskning och är inte ett fastställt svenskt samband. Under 16 år ges inga vuxenpoäng; '
 'över 65 används en märkt svensk 55–65-proxy. En separat kort temperamentstext ser bara '
 'personlighetsprofilen före livsbyggandet.</li>'
 '<li><strong>Kort rimlighetsklassificering.</strong> Modellen betygsätter de strukturerade '
 'grunduppgifterna före liv och prosa. Endast poäng 1 kan öppna redigering. Denna körning '
 'gav '+str(e['editor_calls'])+' redaktörsanrop. En senare språk- eller sakmiss kan inte '
 'upptäckas av det tidigare steget.</li>'
 '<li><strong>Arbete, relationer och konkret råmaterial.</strong> Arbetsprofilen fastställs '
 'före livsunderlaget för tillämpliga yrken. Gemma bygger sedan relationer, tidslinje och '
 'vardagsanteckningar. Vanlig förenlig fiktion är tillåten, men den blir inte uppmätt statistik.</li>'
 '<li><strong>Varierad betoning och svensk prosa.</strong> Separat slump väljer betoning '
 'och möjlig bakgrundsingång. Ovanliga tilldelade egenskaper får vanligen större chans '
 'att märkas; vardagliga detaljer kan utelämnas. Gemma skriver alla elva fält i ett anrop '
 'med den befintliga svenska guiden, temperatur 0,7 och 8 192 token i utmatningsutrymme. '
 'Vid behov väljs det redan implementerade kompakta underlaget utifrån kontextbudgeten. '
 'Något nytt fiktionsbibliotek eller automatisk stilomskrivning används inte.</li>'
 '<li><strong>Kontroll och läsning.</strong> Kod kontrollerar schema, kvitton, källfiler, '
 'komplett export och rapportens återgivning. Codex läser hela porträtten och jämför med '
 'de tidigare stilreferenserna. Det är ingen oberoende mänsklig granskning och ingen '
 'separat modellpoängsättning av slutprosan.</li></ol>'
 '<p><strong>Faktiskt genomförande:</strong> '+str(e['request_count'])+' modellanrop, '+usage+
 ' token, '+str(e['retry_request_count'])+' schemaomtag efter första försöket. '
 'Skrivarunderlag: '+escape(brief)+'. Alla tjugo personer exporteras; inga poster tappas. '
 'Eventuella schemaomtag hör till den befintliga generatorn, inte till en handskriven redigering.</p>'
 '<p><strong>Öppen redovisning av återupptagningen:</strong> första körningen gav '
 +str(e['recovery']['original_complete'])+' färdiga porträtt. '
 +str(len(e['recovery']['original_failures']))+' livssteg stoppades när deras rättningsanrop '
 'överskred kontextbudgeten. Samma personer, fakta och skrivinställningar behölls. '
 'Alla redan färdiga texter, listor, livsunderlag, fakta och arbetsprofiler är oförändrade. '
 'Två återupptagningar löste två av de fyra fallen. De sista två krävde avgränsade '
 'kodrättelser: en uttrycklig hänvisning till en exakt matchande positiv hälsouppgift '
 'återställdes, och två födelseåldrar härleddes från redan fastställda familjeåldrar. '
 'Råa svar, anteckningstexter och alla tidigare färdiga biografier är bevarade. '
 'Femton fokuserade tester passerade; 18 tidigare livsunderlag och rättningsloggar '
 'förblev identiska. Den sista omgången kunde återanvända livssvaren och bara skriva '
 'de två saknade biografierna. Därefter verifierades hela exportkedjan genom exakt återspelning utan nya modellanrop. Samtliga återupptagningar använde '+str(e['recovery']['new_recovery_calls'])+
 ' nya modellanrop. Originalförsöken finns kvar i '
 '<a href="../gemma_current30_fresh20/failures.json">den första körningens fellogg</a>. '
 'Tokenantalet ovan räknar faktiska anrop i båda körningarna, inte återspelade svar en gång till.</p>'
 '<p><strong>Avslutad experimentgren:</strong> det lilla biblioteket med valfria fiktiva '
 'vardagstillägg gav ingen tydlig helhetsförbättring i den föregående jämförelsen och '
 'förblir inaktivt. Det ingår inte i dessa tjugo personer. Recept 0.30 är fortsatt ett '
 'utvecklingsläge; denna leverans visar aktuell kvalitet utan att aktivera en ny produktionsstandard.</p>'
 '<p><a href="execution_evidence.json">Verifiering och modellanrop</a> · '
 '<a href="pilot_protocol.json">Fryst urval och omfattning</a> · '
 '<a href="lexical_diagnostics.json">Exakta ord- och stamräkningar</a> · '
 '<a href="../../../docs/RICH_PERSONAS_POR.md">Plan of record v1.77</a></p>')
marker='<h2>Vad ändras i produktionsflödet?</h2>'
assert html.count(marker)==1;html=html.replace(marker,marker+extra)
per_person='<h3>Läsning person för person</h3><p>Alla elva fält och båda listorna lästa. Observationerna avser just dessa texter.</p>'
for n in sorted(notes['people'],key=lambda n:n['index']):
 per_person+='<details><summary>'+escape(n['name'])+'</summary><p><strong>Det som fungerar:</strong> '+escape(n['strength'])+'</p><p><strong>Det som återstår:</strong> '+escape(n['concern'])+'</p><p><a href="#person-'+str(n['index'])+'">Till porträttet</a></p></details>'
marker='<h2>Vad försöket visar – och vad som återstår</h2>'
# Keep the aggregate reading before person-level details.
pos=html.index('<section class="overview" id="editorial-reading">')
end=html.index('</section>',pos)
html=html[:end]+per_person+html[end:]
(RUN/'report.html').write_text(html)
print(json.dumps({'profiles':len(data['profiles']),'report_sha256':hashlib.sha256((RUN/'report.html').read_bytes()).hexdigest(),'bytes':len(html.encode())}))
