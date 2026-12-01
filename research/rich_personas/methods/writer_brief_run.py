"""Frozen writer-only comparison of canonical and full briefs over a whole cohort.

Preparation performs no inference. It validates and freezes every source person,
including work, entrypoint and both narrative plans. Only the production writer
runs with --infer; prior life/classifier/work receipts stay in source_snapshot,
so they cannot be mistaken for new inference in this experiment.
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
from rich_pipeline import (cohort_summary, digest, generation_contract, parse_json,
                           source_code_hashes, write_fixed_json, write_json,
                           write_person_prose, writer_contract)
from rich_styleguide import STYLE, build_payload, system_prompt
from rich_writer_interface import normalize_prose

BRIEF = "canonical"
RECIPE = "rich-swedish-canonical-brief-writer-control-1.0"


def read(path):
    return Path(path).read_text(encoding="utf-8")


def read_json(path):
    return json.loads(read(path))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def copy_fixed(source, target, expected):
    require(sha(source) == expected, "Source changed while freezing: " + str(source))
    if target.exists():
        require(sha(target) == expected, "Snapshot differs: " + str(target))
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(source.read_bytes())


def payload_for(case, *, canonical):
    kwargs = {"established_work": case["established_work"],
              "entrypoint": case["entrypoint"], "precise": case["precise"]}
    payload = build_payload(case["base"], case["source_profile"]["selected_components"],
                            case["life_record"], case["anchors"], case["passages"], **kwargs)
    if canonical:
        from rich_writer_brief import build_brief
        return build_brief(payload)
    return payload


def accepted_stage(source, ident, stage):
    folder = source / "stages" / ident
    saved = read_json(folder / (stage + ".json"))
    attempts = saved.get("validation_attempts", [])
    require(bool(attempts) and attempts[-1].get("errors") == [],
            "Incomplete source stage: " + ident + " / " + stage)
    raw = read_json(folder / (stage + ".attempt" + str(attempts[-1]["attempt"]) + ".json"))
    receipt = raw["receipt"]
    require(receipt["request_sha256"] == hashlib.sha256(
        json.dumps(receipt["request"], ensure_ascii=False).encode()).hexdigest(),
        "Source request hash mismatch: " + ident + " / " + stage)
    require(parse_json(receipt["text"]) == saved["result"],
            "Source raw result mismatch: " + ident + " / " + stage)
    return saved, receipt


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
        case["payload"] = payload_for(case, canonical=True)
        cases.append(case)
        checks.append({"id": ident, "base_unchanged": True, "life_unchanged": True,
                       "initial_and_selected_components_unchanged": True, "plans_unchanged": True,
                       "work_unchanged": True, "entrypoint_unchanged": True, "precise_context_retained": True,
                       "source_payload_reconstructed_exactly": True, "source_profile_sha256": digest(prior),
                       "source_payload_sha256": digest(case["source_payload"]), "new_payload_sha256": digest(case["payload"]),
                       "source_payload_characters": len(json.dumps(case["source_payload"], ensure_ascii=False)),
                       "new_payload_characters": len(json.dumps(case["payload"], ensure_ascii=False))})
    return manifest, registry, cases, checks, hashes


def prepare(output, baseline):
    output, baseline = Path(output).resolve(), Path(baseline).resolve()
    require(output != baseline, "Control must have its own run directory")
    previous, registry, cases, checks, source_hashes = source_cases(baseline)
    cfg = writer_contract(STYLE, integrated=True, brief=BRIEF)
    require(all(cfg[k] == previous["writer_contract"][k] for k in
                ("prompt_sha256", "max_tokens", "temperature")), "Only writer input projection may change")
    manifest = {"recipe": RECIPE, "writer_style": STYLE, "writer_brief": BRIEF, "writer_contract": cfg,
        "generation_contract": generation_contract(STYLE, work_before_life=True,
            editorial_material=True, writer_brief=BRIEF),
        "source_generation_contract": copy.deepcopy(previous["generation_contract"]),
        "model": previous["model"], "n": len(cases), "expected_n": len(cases), "seed": previous["seed"],
        "max_tokens": cfg["max_tokens"], "temperature": cfg["temperature"],
        "narrative_seed": previous["narrative_seed"], "stage_scope": "writer_only",
        "cohort_role": "development", "fresh_inference": True, "population_certified": False,
        "export_scope": "Writer-only development comparison; not a newly generated full pipeline or export acceptance.",
        "baseline_run": str(baseline), "baseline_label": "Fullständigt underlag · samma åtta liv och stilguide v1",
        "baseline_profiles_sha256": source_hashes["profiles.jsonl"],
        "baseline_sampled_sha256": source_hashes["sampled.json"], "source_input_hashes": source_hashes,
        "life_source_recipe": previous["recipe"], "life_material_mode": previous["life_material_mode"],
        "source_prelife_work": copy.deepcopy(previous["prelife_work"]),
        "experiment_description": "Alla åtta personer skrivs om med samma liv, komponenter, arbetsunderlag, ingångar och urvalsplaner. Bara skrivarens JSON-underlag får en kanonisk projektion. Den svenska stilguiden v1, modellen och svarbudgeten är oförändrade.",
        "fixed_inputs": ["Hela urvalet med åtta personer i ursprunglig ordning", "Grunduppgifter och alla komponentvärden",
            "Hela livsunderlaget, även kvarstående fel", "Arbetsprofil och uppgifternas betydelser",
            "Båda urvalsplanerna, bakgrundsingång och precisa måttförklaringar", "Stilguide v1, modell, temperatur och svarbudget"],
        "changed_inputs": ["JSON-underlagets projektion till en kanonisk skrivarbrief", "Ett nytt stokastiskt skrivsvar per person"],
        "revision_policy": "Production writer stage only; format retries remain visible. No new sampling, classifier, editor, work, life or judge calls.",
        "limits": ["Complete reused development cohort, not holdout or population validation.",
            "One stochastic writer result per person; no isolated effect-size estimate.",
            "Known source-life errors are preserved and must be distinguished from new writer errors.",
            "Source receipts are archived under source_snapshot, not counted as new execution.",
            "The inherited upstream metadata describes the source run, not new upstream calls here."],
        "cases_sha256": digest(cases), "sample_sha256": digest([c["row"] for c in cases]),
        "prompt_sha256": cfg["prompt_sha256"], "source_code_hashes": source_code_hashes(),
        "runner_sha256": sha(Path(__file__)), "registry_sha256": digest(registry)}
    output.mkdir(parents=True, exist_ok=True)
    for name, value in (("manifest.json", manifest), ("cases.json", cases), ("registry.json", registry),
                        ("sampled.json", [c["row"] for c in cases]), ("prompts.json", {"writer": system_prompt(STYLE)})):
        write_fixed_json(output / name, value)
    write_fixed_json(output / "input_audit.json", {"cases_sha256": sha(output / "cases.json"),
        "checks": checks, "source_profile_n": len(cases), "excluded_source_people": [],
        "scope": "Input identity and projection audit, not a prose-quality assessment.",
        "source_input_hashes": source_hashes})
    for relative, expected in manifest["source_code_hashes"].items():
        copy_fixed(ROOT / relative, output / "code_snapshot" / relative, expected)
    copy_fixed(Path(__file__), output / "code_snapshot" / Path(__file__).relative_to(ROOT), manifest["runner_sha256"])
    for relative, expected in source_hashes.items():
        copy_fixed(baseline / relative, output / "source_snapshot" / relative, expected)
    print(json.dumps({"prepared": len(cases), "source": str(baseline), "writer_brief": BRIEF,
                      "prompt_sha256": cfg["prompt_sha256"], "inference_calls": 0}))


def infer(output, key_file, workers):
    output = Path(output).resolve()
    manifest, cases = read_json(output / "manifest.json"), read_json(output / "cases.json")
    require(source_code_hashes() == manifest["source_code_hashes"], "Frozen source changed")
    require(sha(Path(__file__)) == manifest["runner_sha256"], "Frozen runner changed")
    require(digest(cases) == manifest["cases_sha256"], "Frozen cases changed")
    require(writer_contract(STYLE, integrated=True, brief=BRIEF) == manifest["writer_contract"], "Frozen writer contract changed")
    require(read_json(output / "prompts.json") == {"writer": system_prompt(STYLE)}, "Frozen prompt changed")
    for relative, expected in manifest["source_input_hashes"].items():
        require(sha(output / "source_snapshot" / relative) == expected, "Source snapshot changed: " + relative)
    for case in cases:
        require(payload_for(case, canonical=True) == case["payload"], "Frozen canonical payload changed: " + case["id"])
        require(payload_for(case, canonical=False) == case["source_payload"], "Frozen full payload changed: " + case["id"])
    # No replay source is supplied. Existing successful local writer receipts may
    # resume a transport-interrupted execution without rerunning upstream stages.
    client = GroundedClient(manifest["model"], key_file=key_file, timeout=240)

    def one(case):
        prior = case["source_profile"]
        result = write_person_prose(case["row"], prior["selected_components"], case["life_record"], output,
            client, narrative_seed=manifest["narrative_seed"], writer_style=STYLE, writer_brief=BRIEF,
            reuse_run=None, anchors=case["anchors"], passages=case["passages"],
            established_work=case["established_work"], entrypoint=case["entrypoint"], precise=case["precise"])
        profile = {**copy.deepcopy(prior), **result, "recipe": RECIPE,
            "writer_brief": BRIEF, "stage_scope": "writer_only", "assessment_status": "unreviewed",
            "population_certified": False, "export_scope": manifest["export_scope"],
            "stage_lineage": {"sample_components_classifier_editor_work_life": manifest["baseline_run"],
                "source_profile_sha256": digest(prior), "prose": str(output)},
            "diagnostic_inputs": {"life_unchanged": True, "initial_and_selected_components_unchanged": True,
                "plans_unchanged": True, "work_unchanged": True, "entrypoint_unchanged": True,
                "writer_prompt_unchanged": True, "only_writer_projection_changes": True,
                "new_upstream_or_judge_calls": False}}
        require(profile["generation_contract"] == manifest["generation_contract"], "Generated writer contract differs")
        write_fixed_json(output / "profiles" / (case["id"] + ".json"), profile)
        return profile

    completed, failures = {}, {}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        pending = {pool.submit(one, case): case for case in cases}
        for future in as_completed(pending):
            case = pending[future]
            try:
                completed[case["id"]] = future.result()
                print(json.dumps({"completed": len(completed), "name": case["base"]["name"]}), flush=True)
            except Exception as error:
                failure = {"id": case["id"], "name": case["base"]["name"], "error": str(error)}
                failures[case["id"]] = failure
                with (output / "failure_events.jsonl").open("a", encoding="utf-8") as log:
                    log.write(json.dumps(failure, ensure_ascii=False) + "\n")
                print(json.dumps(failure), flush=True)
            ordered = [completed[c["id"]] for c in cases if c["id"] in completed]
            ordered_failures = [failures[c["id"]] for c in cases if c["id"] in failures]
            write_json(output / "failures.json", ordered_failures)
            (output / "profiles.jsonl").write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in ordered), encoding="utf-8")
    profiles = [completed[c["id"]] for c in cases if c["id"] in completed]
    write_json(output / "summary.json", {**cohort_summary(profiles), "expected_n": len(cases),
        "fully_completed_n": len(profiles), "failures": ordered_failures, "stage_scope": "writer_only"})
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, default=ROOT / "artifacts/rich/gemma_notes_work_v1_replay8")
    parser.add_argument("--infer", action="store_true")
    parser.add_argument("--key-file")
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("workers must be positive")
    if args.infer:
        infer(args.output, args.key_file, args.workers)
    else:
        prepare(args.output, args.baseline)
