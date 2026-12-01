"""Render all paired material-position outputs without editing generated prose."""
import argparse
import hashlib
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ARMS = ("control", "material_last")
LABELS = {"control": "A · Livsdetaljer först", "material_last": "B · Livsdetaljer sist"}
FIELDS = {"persona": "Porträtt", "cultural_background": "Bakgrund och sammanhang",
          "professional_persona": "Arbetsliv och vardag", "skills_and_expertise": "Kunskaper och färdigheter",
          "hobbies_and_interests": "Intressen", "career_goals_and_ambitions": "Planer och ambitioner",
          "sports_persona": "Rörelse och idrott", "arts_persona": "Konst och kultur",
          "travel_persona": "Resor och utflykter", "culinary_persona": "Mat och måltider",
          "healthcare_persona": "Hälsa och omsorg"}
LISTS = {"skills_and_expertise_list": "Kunskapslista", "hobbies_and_interests_list": "Intresselista"}


def esc(value):
    return html.escape(str(value), quote=True)


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def render(run, *, arms=ARMS, labels=LABELS, title=None, heading=None, intro=None, pipeline_html=None, result_html=None):
    run = Path(run).resolve()
    title = title or "Livsdetaljernas placering · sex parade porträtt"
    heading = heading or "Samma livsdetaljer, en annan plats i underlaget"
    intro = intro or "Sex personer får två nya versioner med alla elva fält. A har livsdetaljerna först i skrivarens underlag. B har samma detaljer sist. Modell, stilguide, fakta, urval, detaljer och utdataformat är desamma."
    bound = {}

    def load(path):
        bound[str(path.relative_to(run))] = sha(path)
        return read(path)

    manifest = load(run / "manifest.json")
    cases = load(run / "cases.json")
    summary = load(run / "summary.json")
    review = load(run / "editorial_reading.json") if (run / "editorial_reading.json").exists() else {}
    by_id = {c["id"]: c for c in review.get("cases", [])}
    for rel, expected in review.get("source_sha256", {}).items():
        if sha(run / rel) != expected:
            raise ValueError("Editorial source changed: " + rel)
    out = ['<!doctype html><html lang="sv"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">',
           '<title>' + esc(title) + '</title><style>',
           'body{margin:0;background:#f4f1e9;color:#263d35;font:16px/1.55 system-ui,sans-serif}main{max-width:1360px;margin:auto;padding:32px}h1{font:44px/1.12 Georgia,serif;max-width:900px}h2{font:30px/1.2 Georgia,serif}h3{font:23px/1.3 Georgia,serif;margin:28px 0 12px}a{color:#24654c}article,section{background:#fffefa;border:1px solid #d8ded3;border-radius:12px;padding:28px;margin:24px 0}.pair{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:28px}.arm{min-width:0}.arm+.arm{border-left:1px solid #d8ded3;padding-left:28px}.label{font:600 13px/1.5 system-ui,sans-serif;color:#426453}.prose{font:19px/1.85 Georgia,serif;white-space:pre-wrap;overflow-wrap:anywhere}.meta{font-size:13px;color:#5c6c61}.finding{padding:14px;background:#f2f4ed;border-radius:8px;margin:12px 0}blockquote{margin:8px 0;padding-left:14px;border-left:3px solid #b9cabb;white-space:pre-wrap}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px}.controls{display:flex;flex-wrap:wrap;gap:16px;position:sticky;top:0;background:#f4f1e9f7;padding:12px 0;border-bottom:1px solid #d8ded3}label{display:grid;gap:4px;font-size:13px}select{padding:8px;max-width:100%;font:inherit}details{margin:16px 0}.notice{border-left:4px solid #bd8f42;padding:12px 18px;background:#fff1d8}[hidden]{display:none!important}@media(max-width:760px){main{padding:14px}article,section{padding:18px}h1{font-size:34px}.pair{grid-template-columns:1fr}.arm+.arm{border-left:0;border-top:1px solid #d8ded3;padding:16px 0 0}.controls{position:static}.prose{font-size:18px}}',
           '.arm:nth-child(odd){border-left:0;padding-left:0}article{scroll-margin-top:110px}@media(max-width:760px){article{scroll-margin-top:0}}',
           '</style><main><p class="meta">Svenska personas · utvecklingsförsök · 29 november 2026</p>',
           '<h1>' + esc(heading) + '</h1>',
           '<p>' + esc(intro) + '</p>',
           '<p class="notice">Detta är ett utvecklingsprov. Läsningen är gjord av Codex och dess agenter; den är inte ett extra modellsteg i produktionen eller en oberoende mänsklig kvalitetsbedömning.</p>',
           '<section id="evaluation"><h2>Resultat och beslut</h2>']
    if review:
        out += ['<p>' + esc(review.get("conclusion", "")) + '</p>']
        for text in review.get("limitations", []):
            out += ['<p class="meta">' + esc(text) + '</p>']
    else:
        out += ['<p>Fullständig redaktionell läsning återstår.</p>']
    if result_html:
        out += [result_html]
    out += ['<p><a href="editorial_reading.json">Läsprotokoll</a> · <a href="summary.json">Körningsresultat</a> · <a href="manifest.json">Fryst försökskontrakt</a> · <a href="input_receipt_usage_audit.json">Kontroll av faktiska begäranden och svar</a> · <a href="../gemma_styleguide_v1_8k/report.html">Den uppskattade v1-versionen</a></p></section>',
            *(pipeline_html if pipeline_html is not None else [
            '<section id="pipeline"><h2>Vad skulle ändras i produktionen?</h2>',
            '<p>Kandidaten flyttar det befintliga blocket med redigerbart berättelsematerial till slutet av användarmeddelandet. Alla statistiska uppgifter, deras betydelse och begränsningar ligger kvar, liksom hushåll, historia, arbete och berättelseurval. Ingen ny modellkörning tillkommer.</p>',
            '<p>Gemmas svenska stilguide v1, svarstaket på 8 192 tokens och temperaturen 0,7 är oförändrade. Alla elva fält och de två listorna behålls. Inget produktionsstandardläge har ändrats av detta försök.</p>',
            '<p>Den bredare produktionskedjan bygger först den statistiska personen och hushållet, samplar källbundna biografiska komponenter och använder en kort trovärdighetsklassificering. Endast lägsta betyget öppnar för dokumenterade modelländringar. Arbete och uppgifter förankras innan ett gemensamt livsunderlag utvecklas med förenlig vardagsfiktion. Ett separat, reproducerbart urval varierar berättelsens tyngdpunkter och ger ovanliga tilldelningar större chans att synas. Skribenten använder den svenska stilguiden för alla elva texter och två listor. Slutlig granskning måste kontrollera både levande prosa och vad som faktiskt blev kvar av fakta och relationer.</p>',
            '<p>En separat rättning är nu implementerad för nya PGSI-tilldelningar: etiketten beskriver screeningens riskklass och lämnar klinisk diagnosstatus oangiven. Den ändrar inte sannolikheter eller urval. De historiska underlagen i detta jämförelseprov är bevarade, så deras texter visar inte effekten av rättningen.</p>',
            '<p><a href="../../../docs/RICH_PERSONAS_POR.md">Hela planen med krav och kvarstående arbete</a> · <a href="../../../research/rich_personas/methods/PGSI_SCOPE_CORRECTION_2026-11-29.md">PGSI-rättningen och dess källstöd</a></p>',
            '<p>En fördel i ett litet utvecklingsprov behöver följas av ett nytt, bredare stickprov samt kontroller av statistisk fördelning, sällsynta egenskapers genomslag och sammanhanget mellan liv, arbete och export.</p>'
            ]),
            '<details><summary>Exakta körningsuppgifter</summary><pre>' + esc(json.dumps(summary, ensure_ascii=False, indent=2)) + '</pre></details></section>',
            '<div class="controls"><label>Person<select id="person-filter"><option value="all">Alla ' + str(len(cases)) + '</option>']
    profiles = {}
    for case in cases:
        ident = case["id"]
        for arm in arms:
            path = run / "arms" / arm / "profiles" / (ident + ".json")
            profiles[(ident, arm)] = load(path) if path.exists() else None
        profile = next((profiles[(ident, arm)] for arm in arms if profiles[(ident, arm)]), {})
        name = profile.get("base", {}).get("name", case.get("name", ident))
        out += ['<option value="' + esc(ident) + '">' + esc(name) + '</option>']
    out += ['</select></label><label>Avsnitt<select id="field-filter"><option value="all">Alla elva och listorna</option>']
    out += ['<option value="' + key + '">' + esc(label) + '</option>' for key, label in {**FIELDS, **LISTS}.items()]
    out += ['</select></label><p id="visible-count" class="meta"></p></div>']
    for case in cases:
        ident = case["id"]
        p = next((profiles[(ident, arm)] for arm in arms if profiles[(ident, arm)]), {})
        base = p.get("base", {})
        out += ['<article class="person" id="' + esc(ident) + '" data-person-id="' + esc(ident) + '"><h2>' + esc(base.get("name", case.get("name", ident))) + '</h2>',
                '<p class="meta">' + esc(base.get("age", "")) + ' år · ' + esc(ident) + '</p>']
        reading = by_id.get(ident)
        if reading:
            preference = {**labels, "tie": "Ingen tydlig vinnare"}.get(reading.get("preference"), "Ej bedömd")
            out += ['<details><summary>Redaktionell jämförelse · ' + esc(preference) + '</summary><p>' + esc(reading.get("summary", "")) + '</p>']
            for finding in reading.get("findings", []):
                field = finding.get("field", "")
                out += ['<div class="finding"><strong>' + esc({**FIELDS, **LISTS}.get(field, field)) + '</strong><p>' + esc(finding.get("comment", "")) + '</p>']
                quotes = finding.get("quotes", {arms[0]: finding.get("control_quote"), arms[1]: finding.get("candidate_quote")})
                for arm in arms:
                    if quotes.get(arm):
                        out += ['<span class="label">' + labels[arm] + '</span><blockquote>' + esc(quotes[arm]) + '</blockquote>']
                out += ['</div>']
            out += ['</details>']
        for key, label in {**FIELDS, **LISTS}.items():
            out += ['<div class="field" data-field="' + key + '"><h3>' + label + '</h3><div class="pair">']
            for arm in arms:
                profile = profiles[(ident, arm)]
                out += ['<div class="arm" data-arm="' + arm + '"><p class="label">' + labels[arm] + '</p>']
                if profile is None:
                    out += ['<p>Ingen godkänd sluttext; se körningsresultatet.</p>']
                elif key in FIELDS:
                    out += ['<div class="prose" data-text="' + key + '">' + esc(profile["texts"][key]) + '</div>']
                else:
                    out += ['<ul data-list="' + key + '">' + ''.join('<li>' + esc(v) + '</li>' for v in profile[key]) + '</ul>']
                out += ['</div>']
            out += ['</div></div>']
        out += ['<details><summary>Gemensamt underlag och exakta svar</summary><p><a href="source_snapshot/' + ident + '/profile.json">Tidigare personpost</a> · <a href="source_snapshot/' + ident + '/prose.attempt1.json">Tidigare skrivarunderlag</a></p>']
        for arm in arms:
            out += ['<p><a href="arms/' + arm + '/stages/' + ident + '/prose.attempt1.json">' + labels[arm] + ' · begäran och svar</a></p>']
        out += ['</details></article>']
    out += ['</main><script>const p=document.getElementById("person-filter"),f=document.getElementById("field-filter");function apply(){let n=0;document.querySelectorAll("article.person").forEach(x=>{x.hidden=p.value!=="all"&&p.value!==x.dataset.personId;if(!x.hidden)n++;x.querySelectorAll("[data-field]").forEach(y=>y.hidden=f.value!=="all"&&f.value!==y.dataset.field)});document.getElementById("visible-count").textContent=n+(n===1?" person":" personer")}p.onchange=apply;f.onchange=apply;apply();</script></html>']
    (run / "report.html").write_text("\n".join(out))
    (run / "report_sources.json").write_text(json.dumps({"sources": bound, "report_sha256": sha(run / "report.html")}, indent=2) + "\n")
    print(json.dumps({"report": str(run / "report.html"), "cases": len(cases), "bound_sources": len(bound)}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", required=True)
    render(parser.parse_args().run)
