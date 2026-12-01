"""Complete local report for the focused-material comparison."""
import html
import json
from pathlib import Path
import focused_material_run as run

LABELS={'whole_person':'A · Hela personen','focus_full':'B · Fokus, hela underlaget','focus_reduced':'C · Fokus, färre aktivitetsuppgifter'}
CSS_SOURCE=run.ROOT/'artifacts/rich/gemma_compact_material4_v1/report.html'


def e(x):return html.escape(str(x),quote=True)
def dump(x):return e(json.dumps(x,ensure_ascii=False,indent=2))


def main():
    run.verify();_,cases=run.frozen()
    materials=run.read(run.RUN/'materials.json');bykey={(m['id'],m['arm']):m for m in materials}
    review=run.read(run.RUN/'editorial_assessment.json');notes={n['id']:n for n in review['cases']}
    verification=run.read(run.RUN/'verification.json');quotes=0
    for c in cases:
        for finding in notes[c['id']]['findings']:
            for x in finding.get('evidence',[]):
                assert x['quote'] in bykey[(c['id'],x['arm'])]['result']['alternativ'][0]['text']
                quotes+=1
            for x in finding.get('source_evidence',[]):
                row=next(r for r in c['payloads']['whole_person']['statistiska_ramar']['items'] if r['id']==x['component_id'])
                assert x['quote'] in row['sv'];quotes+=1
    old=CSS_SOURCE.read_text();css=old.split('<style>',1)[1].split('</style>',1)[0]
    out=['<!doctype html><html lang="sv"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
         '<title>Ett tydligare fokus för berättarstoff · Swedish Personas</title><style>'+css+'</style><main>'
         '<div class="eyebrow">Swedish Personas · Fokuserat livsmaterial · 30 november 2026</div>'
         '<h1>Ett ämne, mer av personen?</h1><p class="lead">Tolv försök jämför ett kort stycke om hela personen med ett stycke '
         'om en bestämd, redan samplad aktivitet. Två villkor har exakt samma fakta. Det tredje tar bort andra aktivitetsuppgifter '
         'men behåller alla övriga begränsningar och tio personlighetsaspekter.</p>']
    out.append('<div class="verdict"><strong>'+e(review['decision_title'])+'</strong> '+e(review['decision'])+'</div>')
    out.append('<nav class="nav"><a href="#method">Upplägg</a><a href="#results">Resultat</a><a href="#next">Fortsatt arbete</a>')
    for i,c in enumerate(cases):out.append(f'<a href="#case-{i}">{e(c["source_profile"]["base"]["name"])}</a>')
    out.append('''</nav><section class="panel" id="method"><h2>Vad som prövas</h2><div class="tablewrap"><table><thead><tr><th>Villkor</th><th>Förfrågan</th><th>Statistiska uppgifter</th></tr></thead><tbody>
<tr><td>A · Hela personen</td><td>Välj själv vad i livet som ska utvecklas.</td><td>Alla 116–127 uppgifter.</td></tr>
<tr><td>B · Fokus, hela underlaget</td><td>Ett angivet ämne: sällskapsspel, arkivbesök, hantverk eller digitala spel.</td><td>Exakt samma uppgifter som A.</td></tr>
<tr><td>C · Fokus, färre aktiviteter</td><td>Exakt samma fokus och instruktion som B.</td><td>60–74 uppgifter; endast andra aktivitetsposter tas bort.</td></tr>
</tbody></table></div><p>Hälsa, ekonomi, identitet, religion, juridisk historia, familj och båda personlighetsmåtten finns kvar i C.
Grunddata, den etablerade livsramen, tidslinjen och arbetsuppgifterna ändras inte. Samtliga behållna rader och gemensamma måttförklaringar är oförändrade.
De borttagna aktiviteterna är fortfarande en del av den fullständiga, auktoritativa personposten.</p>
<p>Fokusen är valda diagnostiska fall, inte en regel för vad alla biografier ska innehålla. Varken scener, konflikter, känslor, spel,
maträtter eller sensmoraler är förutbestämda. Tidigare provisoriska detaljanteckningar och sluttexter ingår inte i någon prompt.</p>
<p class="note">Fyra kända vuxna utvecklingsfall; ett svar per villkor. Gemma 4 31B, temperatur 0,7, thinking avstängt, högst 600 utdatatoken.
Samma grundinstruktion som i det föregående materialförsöket. Högst ett HTTP- och stegförsök per svar; ingen omskrivning eller automatisk kvalitetsdomare.</p></section>
<section class="panel" id="results"><h2>Genomläsningens resultat</h2>''')
    for p in review['summary']:out.append('<p>'+e(p)+'</p>')
    out.append('</section>')
    for i,c in enumerate(cases):
        n=notes[c['id']];b=c['source_profile']['base']
        out.append(f'<section class="case" id="case-{i}"><h2>{e(b["name"])}, {b["age"]}</h2><p class="meta">{e(b["kommun"])} · {e(c["focus"])} · {e(c["id"])}</p><div class="grid">')
        for arm in run.task.ARMS:
            out.append('<article class="arm"><h3>'+LABELS[arm]+'</h3>');m=bykey.get((c['id'],arm))
            if m:
                text=m['result']['alternativ'][0]['text']
                out.append(f'<p class="material" data-material="{i}-{arm}">{e(text)}</p><p class="meta">{len(text.split())} ord · <a href="{arm}/materials/{c["id"]}.json">Sparat svar</a></p>')
            else:
                out.append(f'<p>Inget giltigt svar finns. <a href="{arm}/failures/{c["id"]}.json">Bevarat fel</a>.</p>')
            out.append('</article>')
        out.append('</div><h3>'+e(n['judgment'])+'</h3><p>'+e(n['summary'])+'</p>')
        for f in n['findings']:
            out.append('<p>'+e(f['text'])+'</p><details><summary>Exakta textställen</summary>')
            for x in f.get('evidence',[]):out.append('<div class="evidence"><p class="meta">'+LABELS[x['arm']]+'</p><p>”'+e(x['quote'])+'”</p></div>')
            for x in f.get('source_evidence',[]):out.append('<div class="evidence"><p class="meta">Källunderlag · '+e(x['component_id'])+'</p><p>”'+e(x['quote'])+'”</p></div>')
            out.append('</details>')
        out.append('<details class="record"><summary>Exakt lista över behållna och utelämnade uppgifter</summary><pre data-scope="'+str(i)+'">'+dump(c['scope']['focus_reduced'])+'</pre></details>')
        for arm in run.task.ARMS:out.append('<details class="record"><summary>Exakt modellunderlag · '+LABELS[arm]+'</summary><pre data-input="'+str(i)+'-'+arm+'">'+dump(c['payloads'][arm])+'</pre></details>')
        out.append('<details class="record"><summary>Hela ursprungsposten · samtliga egenskaper, dragningar, livsanteckningar och biografitexter</summary><pre data-profile="'+str(i)+'">'+dump(c['source_profile'])+'</pre></details></section>')
    out.append('<section class="panel" id="next"><h2>Beslut och fortsatt arbete</h2>')
    for p in review['next_steps']:out.append('<p>'+e(p)+'</p>')
    out.append('</section><section class="panel"><h2>Kostnad och spårbarhet</h2><div class="tablewrap"><table><thead><tr><th>Villkor</th><th>Mottagna svar</th><th>Indatatoken</th><th>Utdatatoken</th><th>Totalt</th></tr></thead><tbody>')
    for arm,u in verification['usage'].items():out.append('<tr><td>'+LABELS[arm]+'</td>'+''.join('<td>'+str(u[k])+'</td>' for k in ('responses','prompt_tokens','completion_tokens','total_tokens'))+'</tr>')
    out.append('</tbody></table></div><p>'+e(review['execution_note'])+'</p><p class="note">Granskningen är en icke-blind genomläsning av Codex. '
        'Kontroller av exakta indata, bevarade egenskaper, råsvar, citat och visning är automatiska; de är inte ett kvalitetsbetyg. '
        'Färre token eller fler fakta är inte bevis för bättre porträtt.</p><p><a href="editorial_assessment.json">Strukturerad granskning</a> · '
        '<a href="verification.json">Körningskontroller</a> · <a href="scope_audit.json">Kontroll av faktaunderlag</a> · '
        '<a href="report_verification.json">Rapportkontroller</a> · <a href="cases.json">Alla indata</a> · '
        '<a href="../../../research/rich_personas/methods/FOCUSED_MATERIAL_PLAN_2026-11-30.md">Plan före körning</a> · '
        '<a href="../../../docs/RICH_PERSONAS_POR.md">PoR</a></p></section></main></html>')
    (run.RUN/'report.html').write_text(''.join(out))
    check={'displayed_passages':len(materials),'validated_quotes':quotes,'exact_original_records':4,'exact_inputs':12,
        'stylesheet_source_sha256':run.sha(CSS_SOURCE),'builder_sha256':run.sha(Path(__file__)),
        'report_sha256':run.sha(run.RUN/'report.html'),'manifest_sha256':run.sha(run.RUN/'manifest.json'),
        'literary_verdict':'non-blind editorial assessment, not an automated score'}
    run.pipeline.write_json(run.RUN/'report_verification.json',check);print(json.dumps(check))


if __name__=='__main__':main()
