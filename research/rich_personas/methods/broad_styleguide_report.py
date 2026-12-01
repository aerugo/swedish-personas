"""Browse a frozen writer development cohort; no inference or quality grading.

CLI: --run RUN [--output HTML] [--baseline-run RUN]. Missing output rows remain
visible as pending/failed cases. Existing output rows must agree with their saved
writer result and raw receipt. This is lineage validation, not prose acceptance.
"""
import argparse
import json
import os
import re
from pathlib import Path
from urllib.parse import quote, urlsplit

from gemma_styleguide_report import CSS, FIELDS, digest, esc, read, sha

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_BASELINE = ROOT / "artifacts/rich/dev05_connected16"
LISTS = {"skills_and_expertise_list": "Kunskaper", "hobbies_and_interests_list": "Intressen"}
EXTRA_CSS = """
main{max-width:1280px}.controls{position:sticky;top:0;z-index:2;background:#f3f1e9f7;
 padding:14px 0;display:flex;gap:14px;flex-wrap:wrap;align-items:end;border-bottom:1px solid #d4dbd2;margin-bottom:24px}
.controls label{display:grid;gap:3px;font-size:13px;font-weight:650;min-width:0}
select{font:inherit;color:inherit;padding:7px;background:#fffefa;border:1px solid #bac8bd;border-radius:6px;max-width:100%}
.versions{min-width:0}.version{min-width:0}.version-label{font-size:12px;text-transform:uppercase;letter-spacing:.08em;color:#52685e;font-weight:700;margin-bottom:8px}
[data-view=new] .version.prior,[data-view=prior] .version.new{display:none}
[data-view=compare] .field{grid-column:1/-1}
[data-view=compare] .versions{display:grid;grid-template-columns:1fr 1fr;gap:28px}
[data-view=compare] .version.new{border-left:1px solid #d4dbd2;padding-left:28px}
.notice{background:#fbf1df;border-left:3px solid #b87b38;padding:12px 16px;font-size:14px}
.source-id{font:13px/1.5 ui-monospace,monospace;overflow-wrap:anywhere}.source-list{columns:2;column-gap:36px}.source-list li{break-inside:avoid}
.person{scroll-margin-top:110px}.person-footer{border-top:1px solid #d4dbd2;margin-top:24px;padding-top:12px}
.person-nav{max-height:180px;overflow:auto}.inline-count{font-size:13px;font-weight:500;color:#566960}
.evidence-links{display:flex;flex-wrap:wrap;gap:8px 18px}[hidden]{display:none!important}
@media(max-width:760px){.person{scroll-margin-top:12px}.controls{position:static}.controls label{width:100%}
 [data-view=compare] .versions{grid-template-columns:1fr;gap:18px}[data-view=compare] .version.new{border-left:0;border-top:1px solid #d4dbd2;padding:18px 0 0}.source-list{columns:1}}
@media print{.controls{display:none}.person[hidden],.field[hidden]{display:block!important}.person{break-before:page}.source-list{columns:1}}
"""
SCRIPT = """
(() => {
  const view = document.getElementById('view');
  const person = document.getElementById('person-filter');
  const field = document.getElementById('field-filter');
  const apply = () => {
    document.body.dataset.view = view.value;
    let people = 0, fields = 0;
    document.querySelectorAll('article.person').forEach(article => {
      article.hidden = person.value !== 'all' && article.dataset.personId !== person.value;
      if (!article.hidden) people++;
      article.querySelectorAll('.field').forEach(section => {
        section.hidden = field.value !== 'all' && section.dataset.field !== field.value;
        if (!article.hidden && !section.hidden) fields++;
      });
    });
    document.getElementById('visible-count').textContent = `${people} personer · ${fields} textfält`;
  };
  [view, person, field].forEach(control => control.addEventListener('change', apply));
  document.querySelectorAll('[data-jump-person]').forEach(link => link.addEventListener('click', () => {
    person.value = 'all'; apply();
  }));
  apply();
})();
"""


def json_text(value):
    return json.dumps(value, ensure_ascii=False, indent=2)


def load_profiles(path):
    values = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()] if path.exists() else []
    if any(not isinstance(p, dict) or not isinstance(p.get("id"), str) for p in values):
        raise ValueError("Invalid profile identity: " + str(path))
    result = {p["id"]: p for p in values}
    if len(result) != len(values):
        raise ValueError("Duplicate profile IDs: " + str(path))
    return result


def strict_result(text):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate result key: " + key)
            result[key] = value
        return result
    text = re.sub(r"^```(?:json)?\s*", "", text.strip(), flags=re.I)
    return json.loads(re.sub(r"\s*```$", "", text), object_pairs_hook=unique)


def normalized(result):
    if "texter" in result:
        return {"texts": {field: result["texter"][label] for field, label in FIELDS.items()},
                "skills_and_expertise_list": result["kunskaper"], "hobbies_and_interests_list": result["intressen"]}
    return {key: result[key] for key in ("texts", *LISTS)}


def check_profile(profile, ident):
    if set(profile.get("texts", {})) != set(FIELDS):
        raise ValueError("Output must contain all eleven fields: " + ident)
    if any(not isinstance(v, str) or not v.strip() for v in profile["texts"].values()):
        raise ValueError("Invalid or empty text: " + ident)
    for key in LISTS:
        value = profile.get(key)
        if not isinstance(value, list) or not value or not all(isinstance(v, str) and v.strip() for v in value):
            raise ValueError("Invalid or empty list: " + ident + " / " + key)


def source_ids(value):
    found = set()
    if isinstance(value, dict):
        for key, item in value.items():
            if key == "source_id" and isinstance(item, str):
                found.add(item)
            elif key == "source_ids" and isinstance(item, list):
                found.update(v for v in item if isinstance(v, str))
            else:
                found.update(source_ids(item))
    elif isinstance(value, list):
        for item in value:
            found.update(source_ids(item))
    return found


def source_definitions(value, result):
    if isinstance(value, dict):
        sources = value.get("sources")
        if isinstance(sources, dict):
            for key, definition in sources.items():
                if isinstance(definition, dict):
                    result.setdefault(key, definition)
        elif isinstance(sources, list):
            for definition in sources:
                if isinstance(definition, dict):
                    key = definition.get("id", definition.get("source_id"))
                    if isinstance(key, str):
                        result.setdefault(key, definition)
        for item in value.values():
            source_definitions(item, result)
    elif isinstance(value, list):
        for item in value:
            source_definitions(item, result)


def source_urls(value):
    urls = set()
    if isinstance(value, str):
        parsed = urlsplit(value)
        if parsed.scheme in ("http", "https") and parsed.netloc and not any(ord(c) < 32 for c in value):
            urls.add(value)
    elif isinstance(value, dict):
        for key, item in value.items():
            if key in ("url", "urls", "source_url", "download_url", "landing_url", "api_url"):
                urls.update(source_urls(item))
    elif isinstance(value, list):
        for item in value:
            urls.update(source_urls(item))
    return urls


def local_link(path, output):
    return quote(os.path.relpath(Path(path).resolve(), output.parent), safe="/")


def evidence_document(run, name, hashes, warnings, binding_name, expected):
    path = run / name
    if not path.exists():
        return None
    value = read(path)
    hashes[name] = sha(path)
    if not isinstance(value, dict):
        raise ValueError(name + " must be an object")
    bound = value.get(binding_name)
    if bound is None:
        warnings.append(name + ": saknar kontrollsumma som binder dokumentet till visade indata.")
    elif bound not in expected:
        raise ValueError(name + " does not match the displayed inputs")
    for relative, expected_hash in value.get("input_hashes", {}).items():
        path = Path(relative)
        target = (run / path).resolve()
        if path.is_absolute() or ".." in path.parts or run not in target.parents or sha(target) != expected_hash:
            raise ValueError(name + ": evidence hash mismatch: " + relative)
    return value


def load(run, baseline_run=None):
    run = Path(run).resolve()
    manifest, cases, prompts = [read(run / name) for name in ("manifest.json", "cases.json", "prompts.json")]
    if not isinstance(cases, list) or not isinstance(prompts.get("writer"), str):
        raise ValueError("Expected frozen case list and writer prompt")
    ids = [case.get("id") for case in cases]
    if any(not isinstance(i, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", i) for i in ids) or len(set(ids)) != len(ids):
        raise ValueError("Invalid or duplicate case IDs")
    if manifest.get("expected_n", len(cases)) != len(cases):
        raise ValueError("Manifest cohort count differs from cases")
    hashes = {name: sha(run / name) for name in ("manifest.json", "cases.json", "prompts.json")}
    warnings = []
    import hashlib
    for key, actual in (("cases_sha256", digest(cases)), ("prompt_sha256", hashlib.sha256(prompts["writer"].encode()).hexdigest())):
        if key not in manifest:
            warnings.append("Manifestet saknar " + key + ".")
        elif manifest[key] != actual:
            raise ValueError("Frozen manifest mismatch: " + key)
    profiles_path = run / "profiles.jsonl"
    profiles = load_profiles(profiles_path)
    if profiles_path.exists():
        hashes["profiles.jsonl"] = sha(profiles_path)
    if set(profiles) - set(ids):
        raise ValueError("Output contains unplanned IDs")
    declared = manifest.get("baseline_run", manifest.get("source_run"))
    baseline = Path(baseline_run or declared or DEFAULT_BASELINE).resolve()
    if baseline_run and declared and baseline != Path(declared).resolve():
        raise ValueError("Baseline override differs from the manifest")
    prior = load_profiles(baseline / "profiles.jsonl")
    if (baseline / "profiles.jsonl").exists():
        hashes["baseline_profiles_jsonl"] = sha(baseline / "profiles.jsonl")
        expected = manifest.get("baseline_profiles_sha256", manifest.get("source_profiles_sha256"))
        if expected and expected != hashes["baseline_profiles_jsonl"]:
            raise ValueError("Baseline profiles differ from manifest")
    failures_path = run / "failures.json"
    failures = read(failures_path) if failures_path.exists() else []
    if failures_path.exists():
        hashes["failures.json"] = sha(failures_path)
    if not isinstance(failures, list) or any(not isinstance(f, dict) or f.get("id") not in ids for f in failures):
        raise ValueError("Failure entries must belong to the frozen cohort")
    by_failure = {}
    for item in failures:
        by_failure.setdefault(item["id"], []).append(item)
    if set(by_failure) & set(profiles):
        warnings.append("En eller flera personer har både färdig text och sparade fel; båda visas.")
    usage, definitions = [], {}
    for directory in (run, baseline):
        registry = directory / "registry.json"
        if registry.exists():
            source_definitions(read(registry), definitions)
            hashes[("baseline_" if directory == baseline else "") + "registry.json"] = sha(registry)
    for case in cases:
        ident = case["id"]
        old = case.get("source_profile")
        if isinstance(old, dict):
            if old.get("id") != ident or (ident in prior and prior[ident] != old):
                raise ValueError("Archived source profile differs from baseline: " + ident)
            prior[ident] = old
        elif old is not None and old != ident:
            raise ValueError("source_profile must be a complete profile or its ID")
        if ident in prior:
            check_profile(prior[ident], ident)
        source_definitions(case.get("base", {}), definitions)
        if ident in profiles:
            check_profile(profiles[ident], ident)
            if profiles[ident].get("base") != case.get("base"):
                raise ValueError("Output base changed: " + ident)
        totals = {"prompt_tokens": 0, "completion_tokens": 0, "reasoning_tokens": 0}
        unknown = dict.fromkeys(totals, 0)
        attempts = []
        for path in sorted((run / "stages" / ident).glob("prose.attempt*.json")):
            envelope = read(path)
            receipt = envelope.get("receipt", {})
            request = receipt.get("request", {})
            messages = request.get("messages", [])
            if (request.get("model") != manifest.get("model") or receipt.get("model") != manifest.get("model") or
                    len(messages) < 2 or messages[0] != {"role": "system", "content": prompts["writer"]} or
                    messages[1].get("role") != "user" or json.loads(messages[1].get("content", "null")) != case["payload"] or
                    request.get("max_tokens") != manifest.get("max_tokens") or request.get("temperature") != manifest.get("temperature")):
                raise ValueError("Saved receipt differs from frozen model/prompt/input/settings: " + ident)
            if receipt.get("request_sha256") != hashlib.sha256(json.dumps(request, ensure_ascii=False).encode()).hexdigest():
                raise ValueError("Request hash mismatch: " + ident)
            hashes[str(path.relative_to(run))] = sha(path)
            attempts.append(envelope)
            reported = receipt.get("usage") or {}
            nested = reported.get("completion_tokens_details") or {}
            values = {"prompt_tokens": reported.get("prompt_tokens"), "completion_tokens": reported.get("completion_tokens"),
                      "reasoning_tokens": nested.get("reasoning_tokens")}
            for key, value in values.items():
                if type(value) is int and value >= 0:
                    totals[key] += value
                else:
                    unknown[key] += 1
        if ident in profiles:
            final_path = run / "stages" / ident / "prose.json"
            if not final_path.exists() or not attempts:
                raise ValueError("Completed profile lacks its saved stage or raw receipt: " + ident)
            final = read(final_path)
            validations = final.get("validation_attempts", [])
            if not validations or validations[-1].get("errors") != []:
                raise ValueError("Completed stage lacks successful shape validation: " + ident)
            last_path = run / "stages" / ident / ("prose.attempt" + str(validations[-1]["attempt"]) + ".json")
            envelope = read(last_path)
            if (final.get("model") != manifest.get("model") or final.get("input_sha256") != envelope.get("input_sha256") or
                    strict_result(envelope["receipt"]["text"]) != final.get("result") or
                    normalized(final["result"]) != {key: profiles[ident][key] for key in ("texts", *LISTS)}):
                raise ValueError("Output differs from the archived raw writer result: " + ident)
            hashes[str(final_path.relative_to(run))] = sha(final_path)
        usage.append({"id": ident, "attempts": len(attempts), "totals": totals, "unknown_attempts": unknown})
    reading = evidence_document(run, "editorial_reading.json", hashes, warnings, "profiles_jsonl_sha256",
                                {hashes.get("profiles.jsonl")})
    audit = evidence_document(run, "input_audit.json", hashes, warnings, "cases_sha256",
                              {hashes["cases.json"], digest(cases)})
    diagnostics = None
    diagnostics_path = run / 'corpus_diagnostics.json'
    if diagnostics_path.exists():
        diagnostics = read(diagnostics_path)
        hashes['corpus_diagnostics.json'] = sha(diagnostics_path)
        if isinstance(diagnostics, dict):
            for key in ('profiles_jsonl_sha256', 'profile_file_sha256'):
                if key in diagnostics and diagnostics[key] != hashes.get('profiles.jsonl'):
                    raise ValueError('Corpus diagnostics do not match displayed profiles')
    input_review = None
    review_path = ROOT / 'research/rich_personas/methods/BROAD_STYLEGUIDE_INPUT_REVIEW.md'
    if baseline == DEFAULT_BASELINE and review_path.exists():
        text = review_path.read_text(encoding='utf-8')
        marker = '## Explicit inherited issues\n'
        if marker in text:
            input_review = text.split(marker, 1)[1].split('\n## ', 1)[0].strip()
        hashes['linked_input_review'] = sha(review_path)
    return {"run": run, "manifest": manifest, "cases": cases, "prompts": prompts, "profiles": profiles,
            "baseline": baseline, "prior": prior, "failures": by_failure, "reading": reading, "audit": audit,
            "usage": usage, "hashes": hashes, "warnings": warnings, "sources": definitions,
            "diagnostics": diagnostics, "input_review": input_review}


def conflict_entries(value):
    """Expose explicit conflict records, never infer a pass from a checklist."""
    found = []
    if isinstance(value, dict):
        for key, item in value.items():
            if key in ("conflicts", "input_conflicts", "prior_input_conflicts", "inherited_conflicts", "source_conflicts") and item:
                found.append({key: item})
            elif isinstance(item, (dict, list)):
                found.extend(conflict_entries(item))
    elif isinstance(value, list):
        for item in value:
            found.extend(conflict_entries(item))
    return found


def versions(prior, current, field=None, list_key=None, baseline_label="Tidigare text"):
    parts = ['<div class="versions">']
    for version, label, profile in (("prior", baseline_label, prior), ("new", "Nytt skrivprov", current)):
        parts += ['<div class="version ', version, '"><p class="version-label">', esc(label), '</p>']
        if profile is None:
            parts += ['<p class="muted">Ingen text finns i denna version.</p>']
        elif field:
            parts += ['<p class="text" data-version="', version, '" data-text-field="', field, '">', esc(profile["texts"][field]), '</p>']
        else:
            parts += ['<ul data-version="', version, '" data-list="', list_key, '">']
            parts += ['<li>' + esc(item) + '</li>' for item in profile[list_key]]
            parts += ['</ul>']
        parts += ['</div>']
    return ''.join(parts + ['</div>'])


def component_index(components):
    """Compact viewing index; the linked frozen cases retain every source field."""
    keys = ('id', 'label_sv', 'value', 'value_sv', 'origin', 'unit', 'reference_period',
            'reference_year', 'source_ids', 'source_assigned_value')
    return [{key: item[key] for key in keys if key in item} for item in components]


def plan_index(plan):
    if not isinstance(plan, dict):
        return plan
    keys = ('id', 'anchor_ids', 'detail_ids', 'content', 'inclusion_probability', 'reasons')
    return {'version': plan.get('version'), 'kind': plan.get('kind'),
            'candidate_count': len(plan.get('candidates', [])), 'selected_count': len(plan.get('selected', [])),
            'selected': [{key: item[key] for key in keys if key in item} for item in plan.get('selected', [])]}


def experiment_metadata(manifest):
    """Optional display metadata; it describes the experiment, not its success."""
    # Earlier manifests already use stage_scope as a machine-readable tag.
    # Preserve their narrative unless they opt into the descriptive metadata.
    if not any(key in manifest for key in ('baseline_label', 'experiment_description', 'fixed_inputs', 'changed_inputs')):
        return {}
    result = {}
    for key in ('baseline_label', 'experiment_description', 'stage_scope'):
        value = manifest.get(key)
        if value is not None:
            if not isinstance(value, str) or not value.strip():
                raise ValueError('Experiment metadata must be nonempty text: ' + key)
            result[key] = value
    for key in ('fixed_inputs', 'changed_inputs'):
        value = manifest.get(key)
        if value is not None:
            value = [value] if isinstance(value, str) else value
            if not isinstance(value, list) or any(not isinstance(v, str) or not v.strip() for v in value):
                raise ValueError('Experiment metadata must contain text entries: ' + key)
            result[key] = value
    return result


def render(run, baseline_run=None, output=None):
    data = load(run, baseline_run)
    run, manifest, cases, profiles = data["run"], data["manifest"], data["cases"], data["profiles"]
    output = Path(output).resolve() if output else run / "report.html"
    experiment = experiment_metadata(manifest)
    baseline_label = experiment.get('baseline_label', 'Tidigare text')
    link = lambda path: esc(local_link(path, output))
    failed = sum(case["id"] not in profiles and case["id"] in data["failures"] for case in cases)
    pending = len(cases) - len(profiles) - failed
    p = ['<!doctype html><html lang="sv"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
         '<title>Bredare skrivprov · Swedish Personas</title><style>', CSS, EXTRA_CSS,
         '</style></head><body data-view="new"><main><header class="card"><p class="eyebrow">Swedish Personas · svenska och fylliga personporträtt</p>',
         '<h1>Fler liv med den svenska stilguiden</h1><p>Läs hela biografierna först. Välj sedan tidigare text eller jämförelse för att följa vad som har förändrats. Alla elva textfält och båda listorna finns med.</p>',
         '<p class="status">Utvecklingsprov. Texterna är inte en godkänd utgåva eller ett representativt befolkningsurval.</p>',
         '<div class="facts"><span class="pill">', str(len(profiles)), ' av ', str(len(cases)), ' färdiga</span><span class="pill">', str(failed), ' med sparat fel</span><span class="pill">', str(pending), ' utan slutresultat</span><span class="pill">', esc(manifest.get('model', 'Modell ej angiven')), '</span></div>',
         '<p class="muted">Tidigare utvecklingspersoner och livsunderlag återanvänds. Fler fall prövar bredden, men gör inte detta till ett oberoende test. Saknade resultat visas också.</p></header>',
         '<nav class="nav person-nav" aria-label="Personer">']
    for case in cases:
        p += ['<a data-jump-person href="#person-', esc(case['id']), '">', esc(case['base'].get('name', case['id'])), '</a>']
    p += ['<a href="#evidence">Läsning, arbetssätt och källor</a></nav><div class="controls">',
          '<label for="view">Version<select id="view"><option value="new">Nytt skrivprov</option><option value="prior">', esc(baseline_label), '</option><option value="compare">Jämför sida vid sida</option></select></label>',
          '<label for="person-filter">Person<select id="person-filter"><option value="all">Alla personer</option>']
    p += ['<option value="' + esc(c['id']) + '">' + esc(c['base'].get('name', c['id'])) + '</option>' for c in cases]
    p += ['</select></label><label for="field-filter">Textfält<select id="field-filter"><option value="all">Alla elva fält</option>']
    p += ['<option value="' + field + '">' + esc(label) + '</option>' for field, label in FIELDS.items()]
    p += ['</select></label><span class="muted" id="visible-count" aria-live="polite"></span></div>']
    for case in cases:
        ident, base = case['id'], case['base']
        profile, prior = profiles.get(ident), data['prior'].get(ident)
        p += ['<article class="person" id="person-', esc(ident), '" data-person-id="', esc(ident), '"><h2>', esc(base.get('name', ident)), '</h2>',
              '<p class="muted">', esc(base.get('age', 'Ålder saknas')), ' år · ', esc(base.get('kommun', '')), '</p>']
        counts = [('Nytt', profile), (baseline_label if 'baseline_label' in experiment else 'Tidigare', prior)]
        p += ['<p class="inline-count">', ' · '.join(esc(label) + ': ' + str(sum(len(v.split()) for v in row['texts'].values())) + ' ord' for label, row in counts if row), '</p>']
        if profile is None:
            p += ['<p class="notice">', 'Sparat fel; ingen färdig ny biografi.' if ident in data['failures'] else 'Inget nytt slutresultat finns ännu.', ' Personen ligger kvar i redovisningen.</p>']
        if ident in data['failures']:
            p += ['<details><summary>Sparade fel för denna person</summary><pre>', esc(json_text(data['failures'][ident])), '</pre></details>']
        p += ['<div class="fields">']
        for field, label in FIELDS.items():
            p += ['<section class="field" data-field="', field, '"><h3>', esc(label), '</h3>', versions(prior, profile, field=field, baseline_label=baseline_label), '</section>']
        p += ['</div><div class="lists">']
        for key, label in LISTS.items():
            p += ['<section><h3>', label, '</h3>', versions(prior, profile, list_key=key, baseline_label=baseline_label), '</section>']
        p += ['</div><div class="person-footer"><details><summary>Person-ID, ursprung och fasta uppgifter</summary><p class="source-id">', esc(ident), '</p>']
        row = case.get('row', {})
        components = row.get('components', {}).get('assignments', []) if isinstance(row, dict) else []
        if not components and prior:
            components = prior.get('selected_components', [])
        used = sorted(source_ids({'base': base, 'components': components}))
        p += ['<p>Alla käll-ID i personens underlag: <span class="source-id">', esc(', '.join(used) or 'Inga käll-ID finns angivna.'), '</span></p>',
              '<p class="muted">Källorna förankrar tilldelade egenskaper. De belägger inte varje påhittad handling eller känsla. Urvalsprioritet är ett redaktionellt beslut, inte en befolkningsandel.</p>',
              '<details><summary>Samtliga komponenter, värden och ursprung</summary><p class="muted">Detta register visar värde, ursprung, enhet, tidsperiod och käll-ID. Fullständiga måttdefinitioner, fördelningar och begränsningar finns kvar i den länkade filen med frysta indata.</p><pre>', esc(json_text(component_index(components))), '</pre></details>',
              '<details><summary>Urval och större fiktiva tillägg</summary><pre>', esc(json_text({
                  'anchors': plan_index(case.get('anchors')), 'passages': plan_index(case.get('passages')),
                  'major_attributes': case.get('life_record', {}).get('major_attributes', []),
                  'reconciliation': case.get('reconciliation'), 'current_reconciliation': case.get('current_reconciliation')})), '</pre></details>',
              '<p><a href="', link(run / 'cases.json'), '">Fullständiga frysta indata</a></p></details></div></article>']
    p += ['<section class="card" id="evidence"><h2>Redaktionell läsning och kvarstående frågor</h2>']
    reading = data['reading']
    if reading:
        p += ['<p>', esc(reading.get('summary', 'En sparad redaktionell läsning finns.')), '</p>']
        for finding in reading.get('findings', []):
            if isinstance(finding, dict):
                p += ['<p><strong>', esc(finding.get('title', 'Iakttagelse')), '</strong> ', esc(finding.get('description', finding.get('detail', ''))), '</p>']
        p += ['<p class="muted">', esc(reading.get('scope', 'Läsningens avgränsning framgår av dokumentet.')), '</p>',
              '<details><summary>Hela läsningen, status och kontrollpunkter</summary><pre>', esc(json_text(reading)), '</pre></details>']
        detail = reading.get('detailed_reading', {})
        if isinstance(detail, dict):
            relative = detail.get('repository_path', detail.get('path'))
            if isinstance(relative, str) and not Path(relative).is_absolute() and '..' not in Path(relative).parts:
                target = (ROOT / relative) if 'repository_path' in detail else (run / relative)
                if target.is_file():
                    if detail.get('sha256') and detail['sha256'] != sha(target):
                        raise ValueError('Detailed reading hash differs from its index')
                    p += ['<p><a href="', link(target), '">Detaljerad läsning person för person</a></p>']
    else:
        p += ['<p class="status">Ingen sparad redaktionell slutläsning finns ännu. Färdiga textfält betyder inte godkänd prosa.</p>']
    p += ['<p class="muted">Planerade kontroller är frågor att undersöka, inte godkända testresultat. En läsning kan skilja mellan språkfel, stilavvägningar, förlorad betydelse och motsägelser som redan fanns i underlaget.</p></section>',
          '<section class="card"><h2>Tidigare fel och konflikter i underlaget</h2>']
    conflicts = conflict_entries(data['audit']) + conflict_entries(manifest)
    for case in cases:
        entries = conflict_entries(case)
        if entries:
            conflicts.append({'person_id': case['id'], 'records': entries})
    if conflicts:
        p += ['<p>Följande konflikter är uttryckligen registrerade i de sparade indata. De ska hållas isär från eventuella nya skrivfel.</p><pre>', esc(json_text(conflicts)), '</pre>']
    elif not data['input_review']:
        p += ['<p>Inga särskilda konfliktposter hittades i de lästa registren. Det visar inte att underlaget saknar motsägelser. Tidigare modellpåhitt och osäkra kombinationer kan följa med till den nya texten.</p>']
    if data['input_review']:
        p += ['<p>Den separata underlagsgranskningen skiljer mellan äldre motsägelser, förenliga avvikelser och luckor i familjehistorien. Dessa ska hållas isär från nya skrivfel. Avsnittet nedan återges från den granskningen; dess kontrollfrågor är inte godkända resultat för de nya texterna.</p>',
              '<details><summary>Dokumenterade problem och avgränsningar i tidigare livsunderlag</summary><pre>',
              esc(data['input_review']), '</pre></details>']
    if data['audit']:
        p += ['<details><summary>Hela den sparade indatakontrollen</summary><pre>', esc(json_text(data['audit'])), '</pre></details>']
    if manifest.get('original_cohort_n') is not None:
        tuned = manifest.get('already_tuned_ids', [])
        inherited = manifest.get('inherited_failures', [])
        p += ['<h3>Vilka personer ingår?</h3><p>Det tidigare utvecklingsurvalet omfattade ', esc(manifest['original_cohort_n']),
              ' personer. Här skrivs ', str(len(cases)), ' tidigare färdiga liv om. ', str(len(tuned)),
              ' redan bearbetade personer ingår inte i detta nya skrivprov. ', str(len(inherited)),
              ' tidigare misslyckade livsunderlag följer med i redovisningen men har inte ersatts med nya personer.</p>',
              '<details><summary>Utelämnade utvecklingsfall och tidigare misslyckanden</summary><pre>',
              esc(json_text({'already_tuned': [{'id': i, 'name': data['prior'].get(i, {}).get('base', {}).get('name')} for i in tuned],
                             'inherited_failures': inherited})), '</pre></details>']
    p += ['</section><section class="card"><h2>Vad skrivprovet prövar</h2>',
          '<p>Den svenska skrivvägledningen söker fyllighet genom handlingar, relationer och sammanhang, med vanliga ord och en rytm som följer innehållet. En text behöver inte få en konflikt, en lärdom eller ett lyckligt slut. Enstaka stilval ska kunna bedömas i sitt sammanhang.</p>']
    if experiment:
        if 'experiment_description' in experiment:
            p += ['<p>', esc(experiment['experiment_description']), '</p>']
        if 'stage_scope' in experiment:
            p += ['<p><strong>Körningens omfattning.</strong> ', esc(experiment['stage_scope']), '</p>']
        for key, label in (('fixed_inputs', 'Oförändrat mellan jämförelserna'), ('changed_inputs', 'Ändrat i detta skrivprov')):
            if key in experiment:
                p += ['<h3>', label, '</h3><ul>']
                p += ['<li>' + esc(item) + '</li>' for item in experiment[key]]
                p += ['</ul>']
        p += ['<p>Jämförelseversion: <strong>', esc(baseline_label), '</strong>. Den tidigare texten är jämförelsematerial, inte facit. Deklarerade konstanter och ändringar beskriver försöket; de visar inte i sig att en ny instruktion förbättrar prosan.</p>']
    else:
        p += ['<p>Detta är ett nytt skrivsteg över sparade personer. Den tidigare texten är jämförelsematerial, inte facit. Urval, livsunderlag och skrivinstruktioner kan ha ändrats samtidigt; jämförelsen bevisar därför inte vilken enskild ändring som orsakar en skillnad.</p>']
    p += [
          '<p>Alla tilldelade uppgifter finns kvar som begränsningar även när de inte nämns. En prioriterad uppgift i indata är inte bevis för att dess betydelse överlevt i biografin. Den kontrollen kräver läsning av de färdiga texterna.</p>',
          '<p class="muted">Ett orört testurval, validering av befolkningens gemensamma fördelningar och exportvalidering för den nya stilguiden återstår. Rapportens kontroller av textfält och kvitton avgör inte dessa frågor.</p>',
          '<details><summary>Körningens deklarerade ändringar, urval och begränsningar</summary><pre>', esc(json_text({k: v for k, v in manifest.items() if k not in ('source_code_hashes',)})), '</pre></details>',
          '<details><summary>Hela den frysta skrivinstruktionen</summary><pre id="writer-prompt">', esc(data['prompts']['writer']), '</pre></details></section>',
          '<section class="card"><h2>Källor bakom stil och statistik</h2><p>Stilråden är skrivvägledning; de mäter inte hur väl modellen lyckas. Statistikens källor beskriver avgränsade grupper och mått, inte ett validerat gemensamt livsförlopp.</p>']
    writing_reference = ROOT / 'artifacts/rich/gemma_styleguide_v1_8k/report.html'
    if writing_reference.exists():
        p += ['<p><a href="', link(writing_reference), '">Det tidigare v1_8k-provet med Stig och Julia</a> är den skrivmässiga utgångspunkt vars prosa och detaljrikedom användaren vill bevara. ']
        if experiment:
            p += ['Jämförelsen bredvid personerna ovan använder <strong>', esc(baseline_label), '</strong>.</p>']
        else:
            p += ['Det är en annan jämförelse än de äldre dev05-texter som visas bredvid personerna ovan.</p>']
    research = ROOT / 'research/rich_personas/methods/SWEDISH_STYLE_GUIDE_RESEARCH.md'
    if research.exists():
        p += ['<p><a href="', link(research), '">Skrivvägledningens källor och tillämpningsgränser</a></p>']
    for name, label in [('BROAD_STYLEGUIDE_EXPERIMENT.md', 'Försökets upplägg och avgränsning'),
                        ('BROAD_STYLEGUIDE_INPUT_REVIEW.md', 'Separat granskning av de återanvända livsunderlagen')]:
        target = ROOT / 'research/rich_personas/methods' / name
        if target.is_file():
            if experiment and name == 'BROAD_STYLEGUIDE_EXPERIMENT.md':
                label = 'Det föregående breda skrivprovets upplägg och avgränsning'
            p += ['<p><a href="', link(target), '">', label, '</a></p>']
    all_sources = sorted(set().union(*(source_ids({'base': c.get('base'), 'row': c.get('row'), 'source_profile': c.get('source_profile')}) for c in cases)))
    p += ['<details><summary>Alla ', str(len(all_sources)), ' käll-ID som förekommer i de frysta personunderlagen</summary><ul class="source-list">']
    for ident in all_sources:
        definition = data['sources'].get(ident, {})
        p += ['<li><span class="source-id">', esc(ident), '</span>']
        urls = sorted(source_urls(definition))
        for index, url in enumerate(urls):
            p += [' · <a href="', esc(url), '" rel="noreferrer">Källa', (' ' + str(index + 1)) if len(urls) > 1 else '', '</a>']
        if not urls:
            p += [' <span class="muted">— se det frysta källunderlaget</span>']
        p += ['</li>']
    p += ['</ul></details></section><section class="card"><h2>Modell, anrop och faktisk användning</h2>',
          '<p>Modell: <strong>', esc(manifest.get('model')), '</strong>. Svarbudget: ', esc(manifest.get('max_tokens', 'okänd')), '. Temperatur: ', esc(manifest.get('temperature', 'okänd')), '.</p>',
          '<p class="muted">Summerat från sparade kvitton, inklusive eventuella omtag och misslyckade slutförda svar. Saknad användning är okänd. Ett saknat kvitto bevisar inte att inget anrop gjordes. Svarbudgeten är ett tak, inte tokenförbrukning eller pris.</p>',
          '<div class="table-wrap"><table><thead><tr><th>Person</th><th>Kvitton</th><th>Indatatoken</th><th>Utdatatoken</th><th>Varav resonemang</th></tr></thead><tbody>']
    names = {c['id']: c['base'].get('name', c['id']) for c in cases}
    for usage in data['usage']:
        p += ['<tr><td>', esc(names[usage['id']]), '</td><td>', str(usage['attempts']), '</td>']
        for key in ('prompt_tokens', 'completion_tokens', 'reasoning_tokens'):
            value = 'Okänd' if not usage['attempts'] or usage['unknown_attempts'][key] == usage['attempts'] else str(usage['totals'][key])
            if 0 < usage['unknown_attempts'][key] < usage['attempts']:
                value += ' + okänd'
            p += ['<td>', esc(value), '</td>']
        p += ['</tr>']
    p += ['</tbody></table></div><p class="muted">Rapporten jämför visade nya texter och listor med sparade skrivresultat och råa sluttexter, samt modell, prompt, indata och inställningar med kvittona. Det är en kontroll av spårbarhet, inte ett kvalitetsgodkännande eller en fullständig exportvalidering.</p>']
    if data['warnings']:
        p += ['<div class="notice"><strong>Begränsningar i underlaget</strong><ul>']
        p += ['<li>' + esc(warning) + '</li>' for warning in data['warnings']]
        p += ['</ul></div>']
    if data['diagnostics'] is not None:
        p += ['<h3>Beskrivande mått för hela skrivprovet</h3><p>Den separata diagnostiken kan visa längd, inledningar, avslutningar och återkommande fraser. Måtten är inte kvalitetsbetyg: en upprepning kan vara motiverad, och en varierad text kan ändå vara felaktig.</p>',
              '<p><a href="', link(run / 'corpus_diagnostics.json'), '">Hela korpusdiagnostiken</a></p>',
              '<details><summary>Visa sparade diagnostiska mått</summary><pre>', esc(json_text(data['diagnostics'])), '</pre></details>']
    p += ['<div class="evidence-links">']
    for name, label in [('manifest.json', 'Manifest'), ('cases.json', 'Frysta personer'), ('profiles.jsonl', 'Nya personposter'),
                        ('prompts.json', 'Skrivinstruktion'), ('failures.json', 'Sparade fel'),
                        ('editorial_reading.json', 'Redaktionell läsning'), ('input_audit.json', 'Indatakontroll')]:
        if (run / name).exists():
            p += ['<a href="', link(run / name), '">', label, '</a>']
    if (data['baseline'] / 'profiles.jsonl').exists():
        p += ['<a href="', link(data['baseline'] / 'profiles.jsonl'), '">', esc(baseline_label + ' · personposter' if experiment else 'Tidigare personposter'), '</a>']
    p += ['</div><details><summary>SHA-256 för underlaget som lästes till rapporten</summary><pre>', esc(json_text(data['hashes'])),
          '</pre></details></section></main><script>', SCRIPT, '</script></body></html>']
    return ''.join(p)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--baseline-run', type=Path)
    args = parser.parse_args()
    output = args.output or args.run / 'report.html'
    result = render(args.run, args.baseline_run, output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(result, encoding='utf-8')
    print(output.resolve())
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
