"""Display every compact-material candidate and the frozen code selections."""
import html
import json
from pathlib import Path
import compact_material_run as run

LABELS={'direct':'A · Ett förslag','plain_set':'B · Tre förslag, lika vikt','weighted_set':'C · Tre förslag, modellvikter'}


def esc(x):return html.escape(str(x),quote=True)
def dump(x):return esc(json.dumps(x,ensure_ascii=False,indent=2))


def main():
    run.verify();manifest,cases=run.frozen()
    materials=run.read(run.RUN/'materials.json')
    bykey={(m['id'],m['arm']):m for m in materials}
    assessment=run.read(run.RUN/'editorial_assessment.json')
    notes={n['id']:n for n in assessment['cases']}
    verification=run.read(run.RUN/'verification.json')
    quotes=0
    for n in notes.values():
        for f in n['findings']:
            for x in f.get('evidence',[]):
                text=bykey[(n['id'],x['arm'])]['result']['alternativ'][x['index']]['text']
                assert x['quote'] in text,(n['id'],x)
                quotes+=1
    case_byid={c['id']:c for c in cases}
    for n in notes.values():
        for f in n['findings']:
            for x in f.get('source_evidence',[]):
                row=next(r for r in case_byid[n['id']]['payloads']['direct']['statistiska_ramar']['items'] if r['id']==x['component_id'])
                assert x['quote'] in row['sv'],(n['id'],x)
                quotes+=1
    for x in assessment['interpretation_ledger']:
        assert x['quote'] in bykey[(x['id'],x['arm'])]['result']['alternativ'][x['index']]['text']
        quotes+=1
    out=['''<!doctype html><html lang="sv"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Berättarstoff med olika urval · Swedish Personas</title><style>
:root{color-scheme:light;--ink:#20323b;--muted:#52666f;--line:#d4dfdf;--accent:#195e67}*{box-sizing:border-box}
body{margin:0;background:#f1f5f5;color:var(--ink);font:17px/1.6 system-ui,sans-serif}main{max-width:1420px;margin:auto;padding:36px 30px 70px}
h1{font-size:clamp(2rem,4vw,3.1rem);line-height:1.12;letter-spacing:-.035em;margin:14px 0 25px}h2{font-size:1.6rem;line-height:1.25}h3{font-size:1.1rem;line-height:1.4}p{margin:0 0 16px}
a{color:var(--accent);text-underline-offset:3px;overflow-wrap:anywhere}.eyebrow{font-size:.8rem;text-transform:uppercase;letter-spacing:.13em;color:var(--accent);font-weight:700}
.lead{max-width:1000px;font-size:1.16rem}.panel,.case{background:white;border:1px solid var(--line);border-radius:15px;padding:25px;margin:24px 0}.verdict{border-left:5px solid #9d733f;background:#faf6ee;padding:17px 22px;margin:22px 0}
.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px}.arm{min-width:0;background:#f3f7f7;border-top:4px solid #9fb8ba;border-radius:4px;padding:17px}.arm:last-child{border-color:var(--accent)}.arm h3{margin-top:0}
.material{white-space:pre-wrap;overflow-wrap:anywhere}.meta,.note{font-size:.86rem;color:var(--muted)}details{border:1px solid var(--line);border-radius:7px;padding:12px 15px;margin:15px 0;min-width:0}summary{font-weight:650;cursor:pointer}details[open]>summary{margin-bottom:15px}
.candidate{border-top:1px solid var(--line);padding:14px 0}.evidence{border-left:3px solid var(--line);padding-left:14px;margin:15px 0}.evidence p{font-size:.93rem}.record pre{max-height:550px;overflow-y:auto}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:.76rem}
.nav{display:flex;gap:12px;flex-wrap:wrap;margin:20px 0}.nav a{background:#e0ebeb;padding:8px 13px;border-radius:25px}.tablewrap{overflow-x:auto;max-width:100%}table{border-collapse:collapse;width:100%;font-size:.9rem}th,td{text-align:left;vertical-align:top;border-bottom:1px solid var(--line);padding:10px}th{background:#edf3f3}
@media(max-width:900px){.grid{grid-template-columns:1fr}main{padding:24px 18px 50px}.panel,.case{padding:20px}}
@media(max-width:450px){body{font-size:16px}main{padding:18px 12px 40px}.panel,.case{padding:16px}.arm{padding:14px}}
a:focus-visible,summary:focus-visible{outline:3px solid #b58218;outline-offset:3px}
</style><main><div class="eyebrow">Swedish Personas · Materialförsök · 30 november 2026</div>
<h1>Kan urvalet ge bättre berättarstoff?</h1>
<p class="lead">Fyra befintliga personer, samma statistiska uppgifter och livsramar. Gemma får antingen skriva ett kort förslag
eller tre möjliga förslag. Kodens sparade slumpdragning väljer ett av alternativen. Alla förslag visas här.</p>''']
    out.append('<div class="verdict"><strong>'+esc(assessment['decision_title'])+'</strong> '+esc(assessment['decision'])+'</div>')
    out.append('<p class="meta">Gemma 4 31B · 12 anrop som mest · Ett försök per villkor · Inga fullständiga biografier eller automatiska omskrivningar</p><nav class="nav"><a href="#method">Upplägg</a><a href="#findings">Resultat</a><a href="#next">Nästa steg</a>')
    for i,c in enumerate(cases):out.append(f'<a href="#case-{i}">{esc(c["source_profile"]["base"]["name"])}</a>')
    out.append('''</nav><section class="panel" id="method"><h2>Vad som varierar</h2><div class="tablewrap"><table><thead><tr><th>Villkor</th><th>Generering och urval</th><th>Utdatatak</th></tr></thead><tbody>
<tr><td>A · Ett förslag</td><td>Ett stycke på omkring 80–120 ord.</td><td>600 token</td></tr>
<tr><td>B · Tre förslag</td><td>Tre möjligheter. Kod väljer en med lika sannolikhet.</td><td>1 400 token</td></tr>
<tr><td>C · Tre förslag med vikter</td><td>Tre möjligheter med modellens relativa vikter. Kod väljer en efter normalisering.</td><td>1 400 token</td></tr>
</tbody></table></div><p>Vikterna är <strong>modellbedömningar av fiktion, inte svensk befolkningsstatistik</strong>.
Inga sällsynta eller extrema alternativ efterfrågas särskilt. Den vanliga delen av livet får finnas kvar.
B och C använder samma personspecifika slumpvärde. Inget alternativ väljs utifrån hur bra det ser ut i efterhand.</p>
<p>Alla villkor får samma grunddata, samtliga valda komponenter, tio personlighetsaspekter, familj, tidslinje och fast arbete.
De tidigare elva textfälten och de provisoriska detaljanteckningarna ingår inte i prompten. De bevaras i underlaget för granskning.
Alternativen är separata möjligheter och ska inte blandas till ett liv.</p>
<p class="note">Fyra tidigare granskade vuxna utvecklingsfall, ett svar per villkor. Inga barn eller nya acceptansfall.
Mer text och större ordvariation är inte i sig ett godkänt resultat. Granskningen är Codex genomläsning,
inte ett automatiskt kvalitetsbetyg eller en oberoende blind bedömning.</p></section><section class="panel" id="findings"><h2>Resultat av genomläsningen</h2>''')
    for p in assessment['summary']:out.append('<p>'+esc(p)+'</p>')
    out.append('</section>')
    for i,c in enumerate(cases):
        n=notes[c['id']];p=c['source_profile'];b=p['base']
        out.append(f'<section class="case" id="case-{i}"><h2>{esc(b["name"])}, {b["age"]}</h2><p class="meta">{esc(b["kommun"])} · {esc(c["id"])}</p><div class="grid">')
        for arm in run.task.ARMS:
            out.append('<article class="arm"><h3>'+LABELS[arm]+'</h3>')
            m=bykey.get((c['id'],arm))
            if m is None:
                out.append(f'<p>Inget svar mottogs. Klienten rapporterade timeout. Ingen omkörning gjordes.</p><p class="meta"><a href="{arm}/failures/{c["id"]}.json">Sparat fel</a> · Serverns slutstatus och tokenåtgång är okända.</p></article>');continue
            s=m['selection'];selected=s['selected_index'];alts=m['result']['alternativ']
            out.append(f'<p class="material selected" data-selected="{i}-{arm}" data-candidate="{i}-{arm}-{selected}">{esc(s["selected_text"])}</p>')
            if arm!='direct':
                out.append(f'<p class="meta">Valt alternativ {selected+1} av 3 · slumpvärde {s["draw"]:.6f} · normaliserad urvalsvikt {s["selection_probabilities"][selected]:.3f}</p>')
                out.append('<details><summary>De två övriga alternativen</summary>')
                for j,a in enumerate(alts):
                    if j==selected:continue
                    out.append(f'<div class="candidate"><h3>Alternativ {j+1}</h3><p class="meta">Normaliserad urvalsvikt {s["selection_probabilities"][j]:.3f}</p><p class="material" data-candidate="{i}-{arm}-{j}">{esc(a["text"])}</p></div>')
                out.append('</details>')
            out.append(f'<p class="meta"><a href="{arm}/materials/{c["id"]}.json">Råsvar och urvalskvitto</a></p></article>')
        out.append('</div><h3>'+esc(n['judgment'])+'</h3><p>'+esc(n['summary'])+'</p>')
        for f in n['findings']:
            out.append('<p>'+esc(f['text'])+'</p>')
            if f.get('evidence') or f.get('source_evidence'):
                out.append('<details><summary>Exakta textställen</summary>')
                for x in f['evidence']:
                    out.append('<div class="evidence"><p class="meta">'+LABELS[x['arm']]+f' · alternativ {x["index"]+1}</p><p>”'+esc(x['quote'])+'”</p></div>')
                for x in f.get('source_evidence',[]):
                    out.append('<div class="evidence"><p class="meta">Statistiskt underlag · '+esc(x['component_id'])+'</p><p>”'+esc(x['quote'])+'”</p></div>')
                out.append('</details>')
        out.append('<details class="record"><summary>Oförändrat underlag till modellen · alla fakta, aspekter, familj, tidslinje och arbete</summary><pre data-facts="'+str(i)+'">'+dump({k:v for k,v in c['payloads']['direct'].items() if k!='uppgift'})+'</pre></details>')
        out.append('<details class="record"><summary>Hela ursprungsposten · även tidigare biografi, detaljanteckningar, dragningar och proveniens</summary><pre data-profile="'+str(i)+'">'+dump(p)+'</pre></details></section>')
    out.append('<section class="panel" id="next"><h2>Beslut och fortsatt arbete</h2>')
    for p in assessment['next_steps']:out.append('<p>'+esc(p)+'</p>')
    out.append('</section><section class="panel"><h2>Körning och kontroller</h2><div class="tablewrap"><table><thead><tr><th>Villkor</th><th>Mottagna svar</th><th>Indatatoken</th><th>Utdatatoken</th><th>Totalt</th></tr></thead><tbody>')
    for arm,u in verification['usage'].items():
        out.append('<tr><td>'+LABELS[arm]+'</td>'+''.join('<td>'+str(u[k])+'</td>' for k in ('responses','prompt_tokens','completion_tokens','total_tokens'))+'</tr>')
    out.append('''</tbody></table></div><p>Två enhetstester och tolv offlineprov genom den riktiga StageRunner passerade före körningen.
Gemma kördes med temperatur 0,7 och thinking avstängt, högst två samtidiga anrop. Både HTTP- och stegbudgeten var ett försök.
Tekniska kontroller binder råsvar till sparad text och återskapar urvalet; de bedömer inte svensk litterär kvalitet.</p>
<p>Totalt skickades tolv förfrågningar. Elva svar mottogs; en förfrågan gav timeout utan svarskvitto.
Tabellens 185 564 token gäller endast de mottagna svaren. Tokenåtgång och slutresultat på servern för
förfrågan som gav timeout är okända. Den har inte räknats som ett kostnadsfritt anrop eller körts om.</p>'''.replace('\n',' '))
    out.append('<p><a href="editorial_assessment.json">Strukturerad granskning</a> · <a href="verification.json">Körningskontroller</a> · '
        '<a href="report_verification.json">Rapportkontroller</a> · <a href="cases.json">Alla exakta ingångsdata</a> · '
        '<a href="manifest.json">Fryst manifest</a> · <a href="../../../research/rich_personas/methods/COMPACT_MATERIAL_PLAN_2026-11-30.md">Plan före körning</a> · '
        '<a href="../../../research/rich_personas/methods/COMPACT_MATERIAL_SAMPLING_CANDIDATE_2026-11-30.md">Forskningsgrund och metodförslag</a> · '
        '<a href="../../../docs/RICH_PERSONAS_POR.md">PoR</a></p></section></main></html>')
    report=''.join(out);(run.RUN/'report.html').write_text(report)
    check={'candidate_count':verification['candidate_count'],'selected_count':len(materials),
        'validated_quotes':quotes,'manifest_sha256':run.sha(run.RUN/'manifest.json'),
        'report_sha256':run.sha(run.RUN/'report.html'),'builder_sha256':run.sha(Path(__file__)),
        'quality_verdict':'non-blind editorial reading; not an automated score'}
    run.pipeline.write_json(run.RUN/'report_verification.json',check);print(json.dumps(check))


if __name__=='__main__':main()
