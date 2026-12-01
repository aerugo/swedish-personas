"""Read-only final-text viewer for the two-person thinking-prefix diagnostic.

Never render provider responses, raw receipts or reasoning content. The only
biography source is the normalized final profile, checked against prose.json.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path

from broad_styleguide_report import (CSS, EXTRA_CSS, FIELDS, LISTS, SCRIPT,
                                    digest, esc, local_link, read, sha, versions)


def require(value, message):
    if not value:
        raise ValueError(message)


def render(run):
    run = Path(run).resolve()
    output = run / "report.html"
    manifest = read(run / "manifest.json")
    cases = read(run / "cases.json")
    request_checks = {c["id"]: c for c in read(run / "request_checks.json")}
    reading_path = run / "reading_thinking2.json"
    reading = read(reading_path) if reading_path.exists() else {}
    ids = [c["id"] for c in cases]
    checks, bindings, pairs, usage = [], {}, {}, []

    def check(value, label):
        require(value, label)
        checks.append(label)

    def bound(path):
        bindings[str(path.relative_to(run))] = sha(path)
        return read(path)

    check(ids == manifest["ids"] and len(set(ids)) == 2, "two declared people")
    check(digest(cases) == manifest["cases_sha256"], "frozen cases hash")
    check(read(run / "failures.json") == [], "no failed probe people")
    for name in ("manifest.json", "cases.json", "request_checks.json", "prompts.json",
                 "profiles.jsonl", "failures.json"):
        bindings[name] = sha(run / name)
    if reading:
        bindings[reading_path.name] = sha(reading_path)
    prompt = read(run / "prompts.json")["writer"]
    check(hashlib.sha256(prompt.encode()).hexdigest() == manifest["prompt_sha256"],
          "frozen system prompt hash")
    for case in cases:
        ident = case["id"]
        prior = bound(run / "source_snapshot/profiles" / (ident + ".json"))
        current = bound(run / "profiles" / (ident + ".json"))
        old = bound(run / "source_snapshot/stages" / ident / "prose.attempt1.json")["receipt"]
        receipt_path = run / "stages" / ident / "prose.attempt1.json"
        receipt = bound(receipt_path)["receipt"]
        final = bound(run / "stages" / ident / "prose.json")
        check(digest(prior) == digest(case["source_profile"]), ident + ": exact archived baseline")
        check(old["request"]["max_tokens"] == 8192, ident + ": historical 8192 budget")
        expected = copy.deepcopy(old["request"])
        expected["messages"][0]["content"] = "<|think|>\n" + expected["messages"][0]["content"]
        check(digest(receipt["request"]) == digest(expected), ident + ": prefix-only request change")
        check(receipt["request"]["messages"][0]["content"] == prompt, ident + ": system prompt")
        check(receipt["request"]["messages"][1]["content"] == case["source_user_content"],
              ident + ": unchanged user message bytes")
        check(json.loads(case["source_user_content"]) == case["payload"], ident + ": full payload")
        check(len(list(receipt_path.parent.glob("prose.attempt*.json"))) == 1,
              ident + ": one response attempt")
        check(sha(receipt_path) == request_checks[ident]["receipt_sha256"], ident + ": response receipt binding")
        for key in ("base", "selected_components", "life_record", "narrative_selection",
                    "work_record", "established_work", "entrypoint_plan"):
            check(digest(prior.get(key)) == digest(current.get(key)), ident + ": unchanged " + key)
        for kind, profile in (("prior", prior), ("new", current)):
            check(set(profile["texts"]) == set(FIELDS), ident + ": eleven fields " + kind)
            check(all(isinstance(profile[k], list) for k in LISTS), ident + ": two lists " + kind)
        result = final["result"]
        check(result["texter"] == {label: current["texts"][field] for field, label in FIELDS.items()},
              ident + ": final eleven fields verbatim")
        check(result["kunskaper"] == current["skills_and_expertise_list"] and
              result["intressen"] == current["hobbies_and_interests_list"], ident + ": final two lists verbatim")
        # Inspect only response metadata; never access or render message content.
        choice = receipt["response"]["choices"][0]
        separate = bool(choice.get("message", {}).get("reasoning_content"))
        tokens = receipt["usage"].get("completion_tokens_details", {}).get("reasoning_tokens")
        check(choice["finish_reason"] == "stop", ident + ": stop finish reason")
        check(tokens == 0 and not separate, ident + ": zero reported reasoning / no separate field")
        usage.append({"id": ident, "name": case["base"]["name"],
                      **{k: receipt["usage"][k] for k in ("prompt_tokens", "completion_tokens", "total_tokens")}})
        pairs[ident] = (prior, current)
    total = {k: sum(u[k] for u in usage) for k in ("prompt_tokens", "completion_tokens", "total_tokens")}
    check(total == {"prompt_tokens": 28829, "completion_tokens": 2422, "total_tokens": 31251},
          "new-only response usage")
    extra = ".reading-note{font-size:15px}.table-wrap{margin:20px 0}details .versions{margin-bottom:20px}.evidence-links{margin:18px 0}"
    parts = ['<!doctype html><html lang="sv"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
             '<title>Gemma · två prov med prefix</title><style>', CSS, EXTRA_CSS, extra,
             '</style></head><body data-view="compare"><main><header><p class="eyebrow">Swedish Personas · avgränsat skrivprov</p>',
             '<h1>Två prov med ett annat prefix</h1>',
             '<p>Martin och Asha visas med alla elva textfält och båda listorna. Till vänster står deras exakt arkiverade v1-texter från <code>gemma_notes_work_v1_replay8</code>; till höger finns de två nya skrivsvaren. Båda versionerna hade ett svarstak på 8 192 token.</p>',
             '<p class="notice">Det är inte fastställt att ett annat resonemangsläge aktiverades. Leverantörens metadata anger noll resonemangstoken och inget separat resonemangsfält. Försöket visar ingen fastställd förbättring av prosan och ändrar inte produktionspipelinen.</p>',
             '<p class="source-id">nvidia/google/gemma-4-31b-it · temperatur 0,7 · två personer · ett nytt svar per person</p></header>',
             '<section id="method"><h2>Vad som ändrades</h2>',
             '<p>Endast prefixet <code>&lt;|think|&gt;</code> följt av en radbrytning lades före den tidigare systeminstruktionen. Hela den svenska stilguiden v1, användarmeddelandets exakta text, personfakta, livsunderlag, urval, arbetsprofil, modell och övriga anropsinställningar behölls. Inga nya liv, omskrivningar efter svar eller bedömningsanrop gjordes.</p>',
             '<p>Jämförelsen använder de historiska svaren med 8 192-tokenstak, inte de färska 4 096-tokenversionerna i försöket med fullständiga exempel. Den har ingen ny kontroll utan prefix och omfattar bara ett slumpmässigt svar per person. Sluttexterna återges ordagrant; interna resonemang och råa leverantörskvitton visas inte.</p>',
             '<div class="evidence-links"><a href="manifest.json">Försöksmanifest</a><a href="request_checks.json">Kontroller och svarmetadata</a><a href="report.manifest.json">Visningskvitto med filhashar</a></div></section>',
             '<section id="reading"><h2>Läsbedömning</h2>']
    if reading:
        summary = reading.get("summary", "Se den separata läsbedömningen för iakttagelser och exakta textställen.")
        if not isinstance(summary, str):
            summary = json.dumps(summary, ensure_ascii=False)
        parts += ['<p>', esc(summary), '</p><p><a href="reading_thinking2.json">Fullständig läsbedömning och belagda exempel</a></p>']
    else:
        parts += ['<p>Läsbedömningen färdigställs separat. Rapporten gör inga anspråk på förbättrad prosa.</p>']
    parts += ['<p class="muted">Läsbedömningen görs av Codex i utvecklingsarbetet. Den är inte mänsklig redaktörsgranskning eller ett automatiskt godkännande i produktionspipelinen. Tekniska kontroller visar inte litterär kvalitet.</p></section>',
              '<div class="controls"><label>Vy<select id="view"><option value="compare">Jämför båda</option><option value="new">Nytt prefixprov</option><option value="prior">Arkiverad v1 · 8 192</option></select></label>',
              '<label>Person<select id="person-filter"><option value="all">Båda personerna</option>']
    for case in cases:
        parts += ['<option value="', esc(case['id']), '">', esc(case['base']['name']), '</option>']
    parts += ['</select></label><label>Textfält<select id="field-filter"><option value="all">Alla elva fält</option>']
    for field, label in FIELDS.items():
        parts += ['<option value="', field, '">', esc(label), '</option>']
    parts += ['</select></label><span id="visible-count" class="inline-count"></span></div>']
    for case in cases:
        ident = case['id']; base = case['base']; prior, current = pairs[ident]
        parts += ['<article class="person" id="', esc(ident), '" data-person-id="', esc(ident), '"><h2>', esc(base['name']),
                  ' <span class="inline-count">', str(base['age']), ' år · ', esc(base['kommun']), '</span></h2><div class="fields">']
        for field, label in FIELDS.items():
            parts += ['<section class="field" data-field="', field, '"><h3>', esc(label), '</h3>',
                      versions(prior, current, field=field, baseline_label='Arkiverad v1 · svarstak 8 192'), '</section>']
        parts += ['</div><details><summary>Kunskaper och intressen — båda listorna</summary>']
        for key, label in LISTS.items():
            parts += ['<h3>', esc(label), '</h3>', versions(prior, current, list_key=key, baseline_label='Arkiverad v1 · svarstak 8 192')]
        parts += ['</details><p class="source-id">', esc(ident), '</p></article>']
    parts += ['<section id="usage"><h2>De två nya svarens tokenåtgång</h2><div class="table-wrap"><table><thead><tr><th>Person</th><th>Indata</th><th>Utdata</th><th>Totalt</th></tr></thead><tbody>']
    for u in usage + [{'name': 'Totalt', **total}]:
        parts += ['<tr><td>', esc(u['name']), '</td>']
        for key in ('prompt_tokens', 'completion_tokens', 'total_tokens'):
            parts += ['<td>', format(u[key], ',').replace(',', ' '), '</td>']
        parts += ['</tr>']
    parts += ['</tbody></table></div><p>Båda svaren avslutades normalt (<code>stop</code>). Bara de två nya skrivsvaren räknas här; historiska baslinjesvar, arbete och livsgenerering ingår inte. Ett normalt avslut visar inte i sig att prosan är tillräckligt rik.</p></section>',
              '<footer><p>Fiktiva personer · utvecklingsdiagnostik · ingen produktionsändring eller populationsvalidering.</p></footer></main><script>', SCRIPT, '</script></body></html>']
    output.write_text(''.join(parts), encoding='utf-8')
    report_manifest = {'version': 'thinking-probe-report-0.1', 'baseline': 'exact historical source_snapshot; 8192 max_tokens',
                       'cohort_ids': ids, 'checks': checks, 'checks_passed': len(checks),
                       'source_hashes': bindings, 'renderer_sha256': sha(Path(__file__)),
                       'dependency_hashes': {name: sha(Path(__file__).with_name(name)) for name in
                                             ('broad_styleguide_report.py', 'gemma_styleguide_report.py', 'writer_structure_report.py')},
                       'report_sha256': sha(output), 'new_writer_usage': total,
                       'activation_established': False, 'quality_acceptance_claimed': False,
                       'reasoning_content_rendered': False, 'raw_receipt_rendered_or_linked': False}
    (run / 'report.manifest.json').write_text(json.dumps(report_manifest, ensure_ascii=False, indent=2) + '\n')
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    print(render(parser.parse_args().run))
