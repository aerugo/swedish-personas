"""Prompt-only comparison over a complete prior frozen writer cohort.

No sampled facts, life material, priorities or writer payload are changed.
All cases, including any failures, remain in source order and in the report.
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
from rich_pipeline import (cohort_summary, digest, generation_contract, source_code_hashes,
                           write_fixed_json, write_json, write_person_prose)
from rich_styleguide import STYLES, STYLE_V3, build_payload, contract, system_prompt


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(output, baseline, style):
    baseline = baseline.resolve()
    previous = read(baseline / "manifest.json")
    cases = copy.deepcopy(read(baseline / "cases.json"))
    profiles = {p["id"]: p for p in map(json.loads, (baseline / "profiles.jsonl").read_text().splitlines())}
    assert len(profiles) == len(cases) and set(profiles) == {c["id"] for c in cases}
    checks = []
    for case in cases:
        prior = profiles[case["id"]]
        assert prior["life_record"] == case["life_record"]
        assert prior["base"] == case["base"]
        assert prior["narrative_selection"] == {"anchors": case["anchors"], "passages": case["passages"]}
        payload = build_payload(case["base"], prior["selected_components"], case["life_record"],
                                case["anchors"], case["passages"])
        assert payload == case["payload"], "Payload changed from the baseline"
        case["source_profile"] = prior
        checks.append({"id": case["id"], "base_unchanged": True, "life_unchanged": True,
                       "components_unchanged": True, "plans_unchanged": True, "payload_unchanged": True,
                       "payload_sha256": digest(payload)})
    cfg = contract(style)
    manifest = {"recipe": "rich-swedish-prompt-revision-v3", "writer_style": style,
        "writer_contract": cfg, "generation_contract": generation_contract(style),
        "model": previous["model"], "n": len(cases), "expected_n": len(cases),
        "max_tokens": cfg["max_tokens"], "temperature": cfg["temperature"],
        "narrative_seed": previous["narrative_seed"], "stage_scope": "writer_only",
        "cohort_role": "development", "fresh_inference": True, "population_certified": False,
        "baseline_run": str(baseline), "baseline_label": "Bredare v1-prov",
        "baseline_profiles_sha256": sha(baseline / "profiles.jsonl"),
        "baseline_cases_sha256": sha(baseline / "cases.json"),
        "original_cohort_n": previous["original_cohort_n"],
        "already_tuned_ids": previous["already_tuned_ids"],
        "inherited_failures": previous["inherited_failures"],
        "life_source_recipe": previous["life_source_recipe"],
        "experiment_description": "Samma tretton liv, samma underlag och samma prioriteringar som i det bredare v1-provet. Bara skrivinstruktionen har ändrats; varje person får ett nytt modellslumpat svar.",
        "fixed_inputs": ["Samtliga tretton personer och komponentvärden", "Hela livsunderlaget, även tidigare konflikter", "Berättelsematerial och urvalsplaner", "Modell, temperatur och svarbudget"],
        "changed_inputs": ["Två stycken i skrivinstruktionen: berättarröst och ingång till Bakgrund och sammanhang"],
        "revision_policy": "One writer stage per person, format retries only. No grading or content-revision loop.",
        "limits": ["Reused development people, not fresh validation.", "One stochastic answer per prompt/person; no causal effect size estimated.", "Original infant life failure and already tuned cases remain accounted for.", "Legacy life conflicts are not silently repaired in this writing comparison."],
        "cases_sha256": digest(cases), "sample_sha256": digest([c["row"] for c in cases]),
        "prompt_sha256": cfg["prompt_sha256"], "source_code_hashes": source_code_hashes(),
        "runner_sha256": sha(Path(__file__)), "registry_sha256": digest(read(baseline / "registry.json"))}
    output.mkdir(parents=True, exist_ok=True)
    for name, value in (("manifest.json", manifest), ("cases.json", cases),
                        ("sampled.json", [c["row"] for c in cases]),
                        ("prompts.json", {"writer": system_prompt(style)}),
                        ("registry.json", read(baseline / "registry.json"))):
        write_fixed_json(output / name, value)
    write_fixed_json(output / "input_audit.json", {"cases_sha256": sha(output / "cases.json"),
        "checks": checks, "inherited_input_review": "research/rich_personas/methods/BROAD_STYLEGUIDE_INPUT_REVIEW.md"})
    for rel, expected in manifest["source_code_hashes"].items():
        source, target = ROOT / rel, output / "code_snapshot" / rel
        assert sha(source) == expected
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            assert sha(target) == expected
        target.write_bytes(source.read_bytes())
    target = output / "code_snapshot/research/rich_personas/methods" / Path(__file__).name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(Path(__file__).read_bytes())
    print(json.dumps({"prepared": len(cases), "style": style, "prompt_sha256": cfg["prompt_sha256"]}))


def infer(output, key_file, workers):
    manifest, cases = read(output / "manifest.json"), read(output / "cases.json")
    assert source_code_hashes() == manifest["source_code_hashes"], "Frozen source changed"
    assert sha(Path(__file__)) == manifest["runner_sha256"]
    assert digest(cases) == manifest["cases_sha256"]
    style = manifest["writer_style"]
    assert contract(style) == manifest["writer_contract"]
    client = GroundedClient(manifest["model"], key_file=key_file, timeout=240)
    def one(case):
        prior = case["source_profile"]
        assert build_payload(case["base"], prior["selected_components"], case["life_record"],
                             case["anchors"], case["passages"]) == case["payload"]
        result = write_person_prose(case["row"], prior["selected_components"], case["life_record"], output,
            client, narrative_seed=manifest["narrative_seed"], writer_style=style,
            anchors=case["anchors"], passages=case["passages"])
        profile = {**copy.deepcopy(prior), **result, "recipe": manifest["recipe"],
            "assessment_status": "unreviewed", "population_certified": False,
            "stage_lineage": {"sample_and_life": prior["stage_lineage"]["sample_and_life"], "prose": str(output.resolve())},
            "diagnostic_inputs": {"life_unchanged": True, "new_classifier_or_editor": False, "payload_unchanged": True}}
        write_fixed_json(output / "profiles" / (case["id"] + ".json"), profile)
        return profile
    completed, failures = {}, []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        pending = {pool.submit(one, c): c for c in cases}
        for future in as_completed(pending):
            case = pending[future]
            try:
                completed[case["id"]] = future.result()
                print(json.dumps({"completed": len(completed), "name": case["base"]["name"]}), flush=True)
            except Exception as error:
                failure = {"id": case["id"], "error": str(error)}
                failures.append(failure)
                with (output / "failure_events.jsonl").open("a") as log:
                    log.write(json.dumps(failure, ensure_ascii=False) + "\n")
                print(json.dumps(failure), flush=True)
            write_json(output / "failures.json", failures)
    profiles = [completed[c["id"]] for c in cases if c["id"] in completed]
    (output / "profiles.jsonl").write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in profiles))
    write_json(output / "summary.json", {**cohort_summary(profiles), "expected_n": len(cases),
               "fully_completed_n": len(profiles), "failures": failures})
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--baseline", type=Path, default=ROOT / "artifacts/rich/gemma_styleguide_broad13")
    ap.add_argument("--writer-style", choices=STYLES, default=STYLE_V3)
    ap.add_argument("--infer", action="store_true")
    ap.add_argument("--key-file")
    ap.add_argument("--workers", type=int, default=2)
    args = ap.parse_args()
    if args.workers < 1:
        ap.error("workers must be positive")
    if args.infer:
        infer(args.output, args.key_file, args.workers)
    else:
        prepare(args.output, args.baseline, args.writer_style)
