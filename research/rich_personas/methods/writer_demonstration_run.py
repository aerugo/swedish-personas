"""Paired fresh writer experiment: full v1 input, with or without demonstrations.

Prepare freezes all eight original people and their exact full user messages.
Both arms use 4,096 output tokens; the production default remains unchanged.
Only system text differs between the paired arms. No live inference occurs
without --infer. The longest demonstration request is a saved one-person
preflight, counted among the sixteen planned answers and reused on resume.
"""
import argparse
import copy
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from inference_client import GroundedClient
from rich_pipeline import (StageRunner, cohort_summary, digest, parse_json,
                           source_code_hashes, write_fixed_json, write_json)
from rich_styleguide import STYLE, system_prompt
from rich_writer_interface import normalize_prose, validate_writer_output
from writer_brief_run import (accepted_stage, copy_fixed, payload_for, read,
                              read_json, require, sha)

RECIPE = "rich-swedish-full-demonstrations-paired-writer-1.0"
MODEL = "nvidia/google/gemma-4-31b-it"
MAX_TOKENS = 4096
CONTEXT_LIMIT = 32768
ARMS = ("control", "demonstration")
DEFAULT_SOURCE = ROOT / "artifacts/rich/gemma_notes_work_v1_replay8"
DEFAULT_PROMPT = ROOT / "research/rich_personas/methods/writer_styleguide_full_examples_v1.txt"
HELPER = Path(__file__).with_name("writer_brief_run.py")

def source_cases(source):
    """Require the complete declared source cohort, never select by prose quality."""
    source = Path(source).resolve()
    manifest = read_json(source / "manifest.json")
    rows = read_json(source / "sampled.json")
    profiles = [json.loads(line) for line in read(source / "profiles.jsonl").splitlines() if line.strip()]
    registry = read_json(source / "registry.json")
    require(isinstance(rows, list) and bool(rows), "Source sample is empty")
    ids = [row["id"] for row in rows]
    require(len(set(ids)) == len(ids) and manifest["n"] == len(ids), "Source cohort identity mismatch")
    require([p["id"] for p in profiles] == ids, "Every source person must be complete and in sampled order")
    require(read_json(source / "failures.json") == [], "Source has unresolved failures")
    require(digest(rows) == manifest["sample_sha256"], "Source sample changed")
    require(digest(registry) == manifest["registry_sha256"], "Source registry changed")
    require(manifest["writer_style"] == STYLE, "Control requires the unchanged v1 style guide")
    work_mode = "work" in manifest["generation_contract"]
    material_mode = "entrypoint" in manifest["generation_contract"]
    require(work_mode and material_mode, "This control expects work and entrypoint-aware source lives")
    from rich_material import choose_entrypoint
    from rich_work import load_frozen_assets, work_context
    work_assets = load_frozen_assets(source, manifest["prelife_work"])
    hashes = {name: sha(source / name) for name in
              ("manifest.json", "sampled.json", "profiles.jsonl", "registry.json", "failures.json")}
    for folder in (source / "stages", source / "profiles", source / "prelife_work_inputs"):
        for path in sorted(folder.rglob("*")):
            if path.is_file():
                hashes[str(path.relative_to(source))] = sha(path)
    cases, checks = [], []
    for row, prior in zip(rows, profiles):
        ident = row["id"]
        folder = source / "stages" / ident
        require(read_json(source / "profiles" / (ident + ".json")) == prior, "Source profile rows differ: " + ident)
        require(prior["base"] == row["base"] and prior["initial_components"] == row["components"]["assignments"],
                "Source sampled inputs differ: " + ident)
        life, _ = accepted_stage(source, ident, "life")
        prose, receipt = accepted_stage(source, ident, "prose")
        require(life["result"] == prior["life_record"], "Source life differs: " + ident)
        require(normalize_prose(prose["result"]) == {k: prior[k] for k in
                ("texts", "skills_and_expertise_list", "hobbies_and_interests_list")},
                "Source prose differs: " + ident)
        anchors = read_json(folder / "narrative_anchors.json")
        passages = read_json(folder / "narrative_passages.json")
        entrypoint = read_json(folder / "narrative_entrypoint.json")
        require(prior["narrative_selection"] == {"anchors": anchors, "passages": passages},
                "Source narrative plans differ: " + ident)
        require(anchors["variant_seed"] == passages["variant_seed"] == manifest["narrative_seed"],
                "Source narrative seed differs: " + ident)
        require(entrypoint == prior["entrypoint_plan"] == choose_entrypoint(prior["life_record"], ident, manifest["narrative_seed"]),
                "Source entrypoint differs: " + ident)
        require(read_json(folder / "work_record.json") == prior["work_record"], "Source work record differs: " + ident)
        require(work_context(prior["work_record"], work_assets) == prior["established_work"],
                "Source work meaning differs: " + ident)
        request = receipt["request"]
        require(request["messages"][0]["content"] == system_prompt(STYLE), "Source writer prompt differs: " + ident)
        require(request["model"] == receipt["model"] == manifest["model"], "Source model differs: " + ident)
        require(prior["writer_contract"] == manifest["writer_contract"], "Source writer contract differs: " + ident)
        for key in ("max_tokens", "temperature"):
            require(request[key] == manifest["writer_contract"][key], "Source writer settings differ: " + ident)
        case = {"id": ident, "row": copy.deepcopy(row), "base": copy.deepcopy(prior["base"]),
                "life_record": copy.deepcopy(prior["life_record"]), "source_profile": copy.deepcopy(prior),
                "anchors": anchors, "passages": passages, "entrypoint": entrypoint,
                "established_work": copy.deepcopy(prior["established_work"]), "precise": True,
                "source_payload": json.loads(request["messages"][1]["content"])}
        require(payload_for(case, canonical=False) == case["source_payload"],
                "Current full projection changes archived source input: " + ident)
        case["payload"] = copy.deepcopy(case["source_payload"])
        case["source_user_content"] = request["messages"][1]["content"]
        case["source_prompt_tokens"] = receipt["usage"]["prompt_tokens"]
        require(type(case["source_prompt_tokens"]) is int and case["source_prompt_tokens"] > 0,
                "Source lacks exact prompt usage: " + ident)
        require(json.dumps(case["payload"], ensure_ascii=False) == case["source_user_content"],
                "Full payload serialization changes archived user-message bytes: " + ident)
        cases.append(case)
        checks.append({"id": ident, "base_unchanged": True, "life_unchanged": True,
                       "initial_and_selected_components_unchanged": True, "plans_unchanged": True,
                       "work_unchanged": True, "entrypoint_unchanged": True, "precise_context_retained": True,
                       "source_payload_reconstructed_exactly": True, "source_profile_sha256": digest(prior),
                       "source_payload_sha256": digest(case["source_payload"]), "new_payload_sha256": digest(case["payload"]),
                       "source_payload_characters": len(json.dumps(case["source_payload"], ensure_ascii=False)),
                       "new_payload_characters": len(json.dumps(case["payload"], ensure_ascii=False))})
    return manifest, registry, cases, checks, hashes


def prompt_contract(previous, prompt, arm):
    cfg = copy.deepcopy(previous["writer_contract"])
    cfg.update(style="experiment-full-v1-" + arm, version=RECIPE + "/" + arm,
               prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(),
               max_tokens=MAX_TOKENS, temperature=0.7)
    return cfg


def prepare(output, baseline=DEFAULT_SOURCE, prompt_file=DEFAULT_PROMPT):
    output, baseline, prompt_file = map(lambda p: Path(p).resolve(), (output, baseline, prompt_file))
    require(output != baseline and baseline not in output.parents,
            "Experiment must have a separate parent run directory")
    source_code_hashes.cache_clear()
    previous, registry, cases, checks, hashes = source_cases(baseline)
    require(len(cases) == 8 and previous["model"] == MODEL, "Expected the complete eight-person Gemma source cohort")
    require(previous["writer_contract"]["max_tokens"] == 8192 and previous["writer_contract"]["temperature"] == 0.7,
            "Unexpected historical writer settings")
    control = system_prompt(STYLE)
    demonstration = prompt_file.read_bytes().decode("utf-8")
    require(demonstration.startswith(control + "\n\n") and len(demonstration) > len(control) + 100,
            "Demonstration must preserve the exact complete v1 system prefix")
    provenance_file = prompt_file.with_suffix(".provenance.json")
    require(provenance_file.exists(), "Demonstration provenance is required before freezing")
    preflight_id = max(cases, key=lambda c: c["source_prompt_tokens"])["id"]
    for case in cases:
        require(case["source_prompt_tokens"] + MAX_TOKENS <= CONTEXT_LIMIT,
                "Even control exceeds the known context limit: " + case["id"])
    parent = {"recipe": RECIPE, "stage_scope": "writer_only", "model": MODEL,
        "n": len(cases), "planned_response_n": 2 * len(cases), "arms": list(ARMS),
        "cohort_ids": [c["id"] for c in cases], "baseline_run": str(baseline),
        "max_tokens": MAX_TOKENS, "temperature": 0.7, "known_context_limit": CONTEXT_LIMIT,
        "preflight_person_id": preflight_id, "preflight_arm": "demonstration",
        "prompt_file": str(prompt_file), "prompt_file_sha256": sha(prompt_file),
        "prompt_provenance_sha256": sha(provenance_file), "runner_sha256": sha(Path(__file__)),
        "helper_sha256": sha(HELPER), "source_code_hashes": source_code_hashes(),
        "cases_sha256": digest(cases), "source_input_hashes": hashes,
        "scope": "Fresh paired writer-only development experiment. Historical 8192-token texts are source lineage, not the fresh control. Production defaults are unchanged.",
        "policy": "One response per person and arm; no JSON repair, life, classifier, editor or judge calls. Failed/truncated results remain visible. Preflight response counts in sixteen and is reused on resume."}
    output.mkdir(parents=True, exist_ok=True)
    write_fixed_json(output / "manifest.json", parent)
    write_fixed_json(output / "cases.json", cases)
    write_fixed_json(output / "input_audit.json", {"cases_sha256": sha(output / "cases.json"),
        "checks": checks, "source_profile_n": len(cases), "excluded_source_people": [],
        "scope": "Exact full payload and user-message identity; no prose quality claim."})
    copy_fixed(prompt_file, output / "writer_styleguide_full_examples_v1.txt", sha(prompt_file))
    copy_fixed(provenance_file, output / "writer_styleguide_full_examples_v1.provenance.json", sha(provenance_file))
    for arm, prompt in (("control", control), ("demonstration", demonstration)):
        run = output / "arms" / arm
        cfg = prompt_contract(previous, prompt, arm)
        generation = copy.deepcopy(previous["generation_contract"])
        generation.update(writer_style=cfg["style"], writer_contract=cfg,
                          experimental_writer_only=True)
        manifest = {**copy.deepcopy(previous), "recipe": RECIPE, "writer_style": cfg["style"],
            "writer_brief": "full", "writer_contract": cfg, "generation_contract": generation,
            "source_generation_contract": copy.deepcopy(previous["generation_contract"]),
            "source_prelife_work": copy.deepcopy(previous["prelife_work"]),
            "n": len(cases), "expected_n": len(cases), "seed": previous["seed"],
            "max_tokens": MAX_TOKENS, "temperature": 0.7, "stage_scope": "writer_only",
            "cohort_role": "development", "fresh_inference": True, "population_certified": False,
            "export_scope": "Experimental writer-only comparison, not a production mode or full-pipeline export acceptance.",
            "experiment_parent": str(output), "arm": arm,
            "paired_arm": str(output / "arms" / ("demonstration" if arm == "control" else "control")),
            "baseline_run": str(baseline), "baseline_label": "Historisk v1 · samma fullständiga underlag · 8192 svarstak",
            "baseline_profiles_sha256": hashes["profiles.jsonl"],
            "baseline_sampled_sha256": hashes["sampled.json"], "source_input_hashes": hashes,
            "life_source_recipe": previous["recipe"],
            "experiment_description": "Samma åtta hela skrivarunderlag i två nya armar med 4096 tokens svarstak. Endast systemmeddelandet skiljer armarna: oförändrad stilguide v1 respektive samma guide med två fullständiga exempel.",
            "fixed_inputs": ["Hela urvalet och alla liv, komponenter, arbetsuppgifter och urvalsplaner",
                "Det fullständiga användarmeddelandets exakta UTF-8-text", "Modell och temperatur",
                "4096 tokens svarstak i båda nya armarna"],
            "changed_inputs": ["Systemmeddelandets exempel i demonstrationsarmen", "Nytt stokastiskt skrivsvar i båda armarna"],
            "revision_policy": parent["policy"],
            "limits": ["Eight reused development people; no population or holdout validation.",
                "One stochastic answer per arm and person; no causal effect-size estimate.",
                "Known source-life errors remain unchanged.",
                "The historical 8192-token baseline is not the paired fresh control.",
                "Source snapshots and inherited upstream metadata describe historical execution, not new calls."],
            "cases_sha256": digest(cases), "sample_sha256": digest([c["row"] for c in cases]),
            "prompt_sha256": cfg["prompt_sha256"], "source_code_hashes": parent["source_code_hashes"],
            "runner_sha256": parent["runner_sha256"], "helper_sha256": parent["helper_sha256"],
            "registry_sha256": digest(registry), "parent_manifest_sha256": sha(output / "manifest.json")}
        # Avoid implying that inherited root-level stage prompts are new here.
        for key in ("prelife_work", "prompts", "replay", "reuse_run", "reused_from"):
            manifest.pop(key, None)
        for name, value in (("manifest.json", manifest), ("cases.json", cases), ("registry.json", registry),
                            ("sampled.json", [c["row"] for c in cases]), ("prompts.json", {"writer": prompt})):
            write_fixed_json(run / name, value)
        write_fixed_json(run / "input_audit.json", {"cases_sha256": sha(run / "cases.json"),
            "checks": checks, "source_profile_n": len(cases), "excluded_source_people": [],
            "scope": "All full payload values and serialized user-message bytes identical to historical source and paired arm; not a quality assessment.",
            "source_input_hashes": hashes})
    for relative, expected in parent["source_code_hashes"].items():
        copy_fixed(ROOT / relative, output / "code_snapshot" / relative, expected)
    for path in (Path(__file__), HELPER):
        copy_fixed(path, output / "code_snapshot" / path.relative_to(ROOT), sha(path))
    for relative, expected in hashes.items():
        copy_fixed(baseline / relative, output / "source_snapshot" / relative, expected)
    write_json(output / "context_budget.json", context_budget(output))
    print(json.dumps({"prepared": len(cases), "arms": list(ARMS), "planned_responses": 16,
        "preflight_person_id": preflight_id, "inference_calls": 0, "max_tokens_both_arms": MAX_TOKENS}))


def context_budget(output):
    """Provider counts are exact; other demonstration counts are marked projections."""
    output = Path(output)
    parent = read_json(output / "manifest.json")
    run = output / "arms" / "demonstration"
    cases = read_json(run / "cases.json")
    source = next(c for c in cases if c["id"] == parent["preflight_person_id"])
    receipt_path = run / "stages" / source["id"] / "prose.attempt1.json"
    result = {"known_context_limit": CONTEXT_LIMIT, "output_allowance": MAX_TOKENS,
        "preflight_person_id": source["id"], "preflight_completed": False,
        "estimate_policy": "Before preflight, added prompt tokens are unknown. After a successful first response, the observed system-prefix token delta is added to each archived exact input count. Other counts are projections, verified against actual usage as responses arrive.",
        "appended_system_characters": len(read_json(run / "prompts.json")["writer"]) - len(system_prompt(STYLE)),
        "cases": [{"id": c["id"], "source_prompt_tokens": c["source_prompt_tokens"],
                   "control_requested_total": c["source_prompt_tokens"] + MAX_TOKENS} for c in cases]}
    if not receipt_path.exists() or not (receipt_path.parent / "prose.json").exists():
        return result
    _, receipt = accepted_stage(run, source["id"], "prose")
    request = receipt["request"]
    require(request["messages"][1]["content"] == source["source_user_content"] and
            len(request["messages"]) == 2 and request["max_tokens"] == MAX_TOKENS,
            "Preflight was not the exact initial request")
    usage = receipt.get("usage", {})
    tokens = usage.get("prompt_tokens")
    finish = receipt.get("response", {}).get("choices", [{}])[0].get("finish_reason")
    require(finish == "stop" and type(tokens) is int and tokens > 0,
            "Preflight must have a completed stop response with exact provider input usage")
    delta = tokens - source["source_prompt_tokens"]
    require(delta >= 0 and tokens + MAX_TOKENS <= CONTEXT_LIMIT,
            "Preflight does not establish a safe demonstration budget")
    result.update(preflight_completed=True, receipt_path=str(receipt_path.resolve()),
                  receipt_sha256=sha(receipt_path), actual_preflight_prompt_tokens=tokens,
                  observed_added_prompt_tokens=delta)
    for row in result["cases"]:
        row["projected_demonstration_prompt_tokens"] = row["source_prompt_tokens"] + delta
        row["projected_requested_total"] = row["projected_demonstration_prompt_tokens"] + MAX_TOKENS
        require(row["projected_requested_total"] <= CONTEXT_LIMIT,
                "Projected context overflow: " + row["id"])
    return result


def freeze_checks(output, arm):
    output = Path(output).resolve()
    parent = read_json(output / "manifest.json")
    run = output / "arms" / arm
    manifest, cases = read_json(run / "manifest.json"), read_json(run / "cases.json")
    source_code_hashes.cache_clear()
    require(sha(Path(__file__)) == parent["runner_sha256"] == manifest["runner_sha256"], "Frozen runner changed")
    require(sha(HELPER) == parent["helper_sha256"] == manifest["helper_sha256"], "Frozen helper changed")
    require(source_code_hashes() == parent["source_code_hashes"] == manifest["source_code_hashes"], "Frozen source changed")
    for relative, expected_hash in parent["source_code_hashes"].items():
        require(sha(output / "code_snapshot" / relative) == expected_hash,
                "Frozen source snapshot changed: " + relative)
    for path, key in ((Path(__file__), "runner_sha256"), (HELPER, "helper_sha256")):
        require(sha(output / "code_snapshot" / path.relative_to(ROOT)) == parent[key],
                "Frozen method snapshot changed: " + str(path))
    require(sha(output / "manifest.json") == manifest["parent_manifest_sha256"], "Parent manifest changed")
    require(digest(cases) == manifest["cases_sha256"], "Frozen cases changed")
    require(read_json(output / "cases.json") == cases and digest(cases) == parent["cases_sha256"],
            "Parent and arm cases differ")
    require([c["id"] for c in cases] == parent["cohort_ids"], "Cohort order changed")
    require(digest(read_json(run / "sampled.json")) == manifest["sample_sha256"], "Frozen sample changed")
    require(digest(read_json(run / "registry.json")) == manifest["registry_sha256"], "Frozen registry changed")
    prompt = read_json(run / "prompts.json")["writer"]
    require(hashlib.sha256(prompt.encode()).hexdigest() == manifest["prompt_sha256"], "Frozen system changed")
    require(sha(output / "writer_styleguide_full_examples_v1.txt") == parent["prompt_file_sha256"], "Frozen demonstration changed")
    require(sha(output / "writer_styleguide_full_examples_v1.provenance.json") == parent["prompt_provenance_sha256"], "Frozen provenance changed")
    expected = system_prompt(STYLE) if arm == "control" else (output / "writer_styleguide_full_examples_v1.txt").read_bytes().decode("utf-8")
    require(prompt == expected, "Wrong paired-arm prompt")
    previous = read_json(output / "source_snapshot" / "manifest.json")
    require(prompt_contract(previous, prompt, arm) == manifest["writer_contract"], "Frozen writer contract changed")
    for relative, expected_hash in manifest["source_input_hashes"].items():
        require(sha(output / "source_snapshot" / relative) == expected_hash, "Historical snapshot changed: " + relative)
    for case in cases:
        require(payload_for(case, canonical=False) == case["payload"] == case["source_payload"],
                "Full payload changed: " + case["id"])
        require(json.dumps(case["payload"], ensure_ascii=False) == case["source_user_content"],
                "Full user-message bytes changed: " + case["id"])
    return run, manifest, cases, prompt


def profile_for(case, raw, run, manifest):
    prior = case["source_profile"]
    return {**copy.deepcopy(prior), **normalize_prose(raw), "recipe": RECIPE,
        "writer_style": manifest["writer_style"], "writer_brief": "full",
        "writer_contract": manifest["writer_contract"], "generation_contract": manifest["generation_contract"],
        "stage_scope": "writer_only", "experiment_arm": manifest["arm"],
        "assessment_status": "unreviewed", "population_certified": False,
        "export_scope": manifest["export_scope"],
        "stage_lineage": {"sample_components_classifier_editor_work_life": manifest["baseline_run"],
            "source_profile_sha256": digest(prior), "prose": str(run)},
        "diagnostic_inputs": {"life_unchanged": True, "initial_and_selected_components_unchanged": True,
            "plans_unchanged": True, "work_unchanged": True, "entrypoint_unchanged": True,
            "user_payload_values_and_bytes_unchanged": True, "writer_system_changed": manifest["arm"] == "demonstration",
            "max_output_lowered_from_historical_source": True, "paired_max_output_unchanged": True,
            "new_upstream_or_judge_calls": False}}


def verify_receipt(case, run, manifest, prompt):
    saved, receipt = accepted_stage(run, case["id"], "prose")
    request = receipt["request"]
    require(request == {"model": manifest["model"], "messages": [{"role": "system", "content": prompt},
            {"role": "user", "content": case["source_user_content"]}], "temperature": 0.7, "max_tokens": MAX_TOKENS,
            "stream": False},
            "Actual writer request differs from frozen paired experiment: " + case["id"])
    require(receipt["model"] == manifest["model"], "Receipt model differs")
    require(receipt.get("response", {}).get("choices", [{}])[0].get("finish_reason") == "stop",
            "Expected a complete stop response: " + case["id"])
    tokens = (receipt.get("usage") or {}).get("prompt_tokens")
    require(type(tokens) is int and 0 < tokens <= CONTEXT_LIMIT - MAX_TOKENS,
            "Actual input usage missing or context budget exceeded: " + case["id"])
    return saved["result"]


def write_outputs(run, cases, completed, failures, manifest):
    profiles = [completed[c["id"]] for c in cases if c["id"] in completed]
    ordered_failures = [failures[c["id"]] for c in cases if c["id"] in failures]
    write_json(run / "failures.json", ordered_failures)
    (run / "profiles.jsonl").write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in profiles), encoding="utf-8")
    usage = {"responses": 0, "prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0,
             "responses_without_complete_usage": 0}
    for path in sorted((run / "stages").glob("*/prose.attempt*.json")):
        receipt = read_json(path)["receipt"]
        usage["responses"] += 1
        values = receipt.get("usage") or {}
        if not all(type(values.get(k)) is int for k in ("prompt_tokens", "completion_tokens", "total_tokens")):
            usage["responses_without_complete_usage"] += 1
        for k in ("prompt_tokens", "completion_tokens", "total_tokens"):
            if type(values.get(k)) is int:
                usage[k] += values[k]
    pending = [c["id"] for c in cases if c["id"] not in completed and c["id"] not in failures]
    write_json(run / "summary.json", {**cohort_summary(profiles), "expected_n": len(cases),
        "fully_completed_n": len(profiles), "failures": ordered_failures, "pending_ids": pending,
        "stage_scope": "writer_only", "arm": manifest["arm"], "new_writer_usage": usage})


def infer(output, arm, key_file=None, workers=2, person_ids=None):
    require(arm in ARMS and type(workers) is int and 1 <= workers <= 2, "Use a declared arm and one or two workers")
    output = Path(output).resolve()
    run, manifest, cases, prompt = freeze_checks(output, arm)
    selected = set(person_ids) if person_ids else {c["id"] for c in cases}
    require(selected and selected <= {c["id"] for c in cases}, "Unknown or empty person subset")
    budget = context_budget(output)
    if arm == "demonstration" and not budget["preflight_completed"]:
        require(selected == {budget["preflight_person_id"]},
                "Run the largest demonstration request first with --person-id " + budget["preflight_person_id"])
    completed = {}
    failures = {f["id"]: f for f in read_json(run / "failures.json")} if (run / "failures.json").exists() else {}
    for case in cases:
        path = run / "profiles" / (case["id"] + ".json")
        if path.exists():
            raw = verify_receipt(case, run, manifest, prompt)
            profile = profile_for(case, raw, run, manifest)
            require(read_json(path) == profile, "Existing profile differs from its exact receipt: " + case["id"])
            completed[case["id"]] = profile
    client = GroundedClient(manifest["model"], key_file=key_file, timeout=240)

    def one(case):
        folder = run / "stages" / case["id"]
        write_fixed_json(folder / "writer_contract.json", manifest["writer_contract"])
        for name, value in (("narrative_anchors", case["anchors"]), ("narrative_passages", case["passages"]),
                            ("narrative_entrypoint", case["entrypoint"])):
            write_fixed_json(folder / (name + ".json"), value)
        raw = StageRunner(run, client, reuse_run=None).run(case["id"], "prose", prompt, case["payload"],
            validate_writer_output, temperature=0.7, max_tokens=MAX_TOKENS, max_attempts=1)
        require(verify_receipt(case, run, manifest, prompt) == raw, "Stored output differs from raw response")
        profile = profile_for(case, raw, run, manifest)
        write_fixed_json(run / "profiles" / (case["id"] + ".json"), profile)
        return profile

    with ThreadPoolExecutor(max_workers=workers) as pool:
        pending = {pool.submit(one, c): c for c in cases if c["id"] in selected and c["id"] not in completed}
        for future in as_completed(pending):
            case = pending[future]
            try:
                completed[case["id"]] = future.result()
                failures.pop(case["id"], None)
                print(json.dumps({"arm": arm, "completed": len(completed), "name": case["base"]["name"]}), flush=True)
            except Exception as error:
                failure = {"id": case["id"], "name": case["base"]["name"], "error": str(error)}
                failures[case["id"]] = failure
                with (run / "failure_events.jsonl").open("a", encoding="utf-8") as log:
                    log.write(json.dumps(failure, ensure_ascii=False) + "\n")
                print(json.dumps({"arm": arm, **failure}), flush=True)
            write_outputs(run, cases, completed, failures, manifest)
    write_outputs(run, cases, completed, failures, manifest)
    write_json(output / "context_budget.json", context_budget(output))
    if any(ident in failures for ident in selected):
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--prompt-file", type=Path, default=DEFAULT_PROMPT)
    parser.add_argument("--infer", action="store_true")
    parser.add_argument("--arm", choices=ARMS)
    parser.add_argument("--person-id", action="append", dest="person_ids")
    parser.add_argument("--key-file")
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    if args.workers not in (1, 2):
        parser.error("workers must be one or two")
    if args.infer:
        if not args.arm:
            parser.error("--infer requires --arm")
        infer(args.output, args.arm, args.key_file, args.workers, args.person_ids)
    else:
        if args.person_ids or args.arm:
            parser.error("Preparation always declares both arms and every source person")
        prepare(args.output, args.baseline, args.prompt_file)
