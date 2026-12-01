"""Frozen writer control over every completed life in a full pipeline run.

Builds report-compatible cases from sampled.json, profiles.jsonl and saved stages;
no pre-existing cases.json or stage_lineage is required. The entire source cohort
must be available: incomplete inputs fail preparation instead of selecting the
successful people. Preparation makes no inference calls. --infer runs only the
real production writer, with the exact archived plans and source writer payload.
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
from rich_styleguide import STYLE, STYLES, build_payload, contract, system_prompt
from rich_writer_interface import normalize_prose


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def strict_result(text):
    import re
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, "Duplicate result key: " + key)
            result[key] = value
        return result
    text = re.sub(r"^```(?:json)?\s*", "", text.strip(), flags=re.I)
    return json.loads(re.sub(r"\s*```$", "", text), object_pairs_hook=unique)


def source_cases(baseline):
    """Validate all saved inputs and collect them without any new selection."""
    baseline = Path(baseline).resolve()
    manifest = read(baseline / "manifest.json")
    rows = read(baseline / "sampled.json")
    values = [json.loads(line) for line in (baseline / "profiles.jsonl").read_text().splitlines() if line.strip()]
    require(isinstance(rows, list) and rows, "Source cohort must be a nonempty list")
    ids = [row["id"] for row in rows]
    require(len(set(ids)) == len(ids), "Duplicate sampled IDs")
    require(manifest.get("n", len(rows)) == len(rows), "Source manifest count mismatch")
    require(manifest.get("sample_sha256", digest(rows)) == digest(rows), "Source sample digest mismatch")
    require([p["id"] for p in values] == ids,
            "The complete source cohort must be finished and in sampled order; no filtering is allowed")
    hashes = {name: sha(baseline / name) for name in ("manifest.json", "sampled.json", "profiles.jsonl", "registry.json")}
    registry = read(baseline / "registry.json")
    require(digest(registry) == manifest["registry_sha256"], "Source registry mismatch")
    cases, checks = [], []
    for row, prior in zip(rows, values):
        ident = row["id"]
        require(prior["base"] == row["base"], "Source profile/base mismatch: " + ident)
        directory = baseline / "stages" / ident
        saved = {name: read(directory / name) for name in
                 ("life.json", "prose.json", "narrative_anchors.json", "narrative_passages.json")}
        require(saved["life.json"]["result"] == prior["life_record"], "Source life mismatch: " + ident)
        anchors, passages = saved["narrative_anchors.json"], saved["narrative_passages.json"]
        require(prior["narrative_selection"] == {"anchors": anchors, "passages": passages},
                "Source plan mismatch: " + ident)
        require(anchors["variant_seed"] == passages["variant_seed"] == manifest["narrative_seed"],
                "Source narrative seed mismatch: " + ident)
        stage = saved["prose.json"]
        validations = stage.get("validation_attempts", [])
        require(bool(validations) and validations[-1].get("errors") == [], "Source prose is not complete: " + ident)
        attempt_name = "prose.attempt" + str(validations[-1]["attempt"]) + ".json"
        envelope = read(directory / attempt_name)
        receipt = envelope["receipt"]
        request = receipt["request"]
        require(receipt["request_sha256"] == hashlib.sha256(json.dumps(request, ensure_ascii=False).encode()).hexdigest(),
                "Source request hash mismatch: " + ident)
        require(strict_result(receipt["text"]) == stage["result"], "Source raw output mismatch: " + ident)
        expected_text = {k: prior[k] for k in ("texts", "skills_and_expertise_list", "hobbies_and_interests_list")}
        require(normalize_prose(stage["result"]) == expected_text, "Source final text mismatch: " + ident)
        require(request["model"] == receipt["model"] == stage["model"] == manifest["model"],
                "Source model mismatch: " + ident)
        require(request["messages"][1]["role"] == "user", "Missing source writer input: " + ident)
        archived_payload = json.loads(request["messages"][1]["content"])
        payload = build_payload(row["base"], prior["selected_components"], prior["life_record"], anchors, passages)
        require(payload == archived_payload, "Current projection changes the source writer payload: " + ident)
        cases.append({"id": ident, "row": copy.deepcopy(row), "base": copy.deepcopy(prior["base"]),
                      "life_record": copy.deepcopy(prior["life_record"]), "anchors": copy.deepcopy(anchors),
                      "passages": copy.deepcopy(passages), "payload": payload, "source_profile": copy.deepcopy(prior)})
        checks.append({"id": ident, "source_profile_sha256": digest(prior),
                       "base_unchanged": True, "life_unchanged": True, "selected_components_unchanged": True,
                       "plans_unchanged": True, "payload_unchanged": True, "payload_sha256": digest(payload),
                       "source_request_max_tokens": request["max_tokens"],
                       "source_request_temperature": request["temperature"],
                       "source_initial_and_selected_components_equal": row["components"]["assignments"] == prior["selected_components"]})
        for name in (*saved, attempt_name):
            relative = str((directory / name).relative_to(baseline))
            hashes[relative] = sha(baseline / relative)
    return manifest, cases, registry, hashes, checks


def copy_fixed(source, target, expected):
    require(sha(source) == expected, "Source changed while freezing: " + str(source))
    if target.exists():
        require(sha(target) == expected, "Snapshot already differs: " + str(target))
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source.read_bytes())


def prepare(output, baseline, style=STYLE):
    output, baseline = Path(output).resolve(), Path(baseline).resolve()
    require(output != baseline, "Control output must differ from source run")
    previous, cases, registry, source_hashes, checks = source_cases(baseline)
    cfg = contract(style)
    require(all(c["source_request_max_tokens"] == cfg["max_tokens"] and
                c["source_request_temperature"] == cfg["temperature"] for c in checks),
            "Control must preserve source inference budget and temperature")
    manifest = {"recipe": "rich-swedish-fixed-life-writer-control-1.0", "writer_style": style,
        "writer_contract": cfg, "generation_contract": generation_contract(style),
        "source_generation_contract": previous.get("generation_contract"),
        "model": previous["model"], "n": len(cases), "expected_n": len(cases),
        "max_tokens": cfg["max_tokens"], "temperature": cfg["temperature"],
        "narrative_seed": previous["narrative_seed"], "stage_scope": "writer_only",
        "cohort_role": "development", "fresh_inference": True, "population_certified": False,
        "baseline_run": str(baseline), "baseline_label": "Föregående hela körning · " + previous.get("writer_style", "skrivversion"),
        "baseline_profiles_sha256": source_hashes["profiles.jsonl"],
        "baseline_sampled_sha256": source_hashes["sampled.json"], "source_input_hashes": source_hashes,
        "life_source_recipe": previous["recipe"],
        "experiment_description": "Alla personer från den föregående hela körningen skrivs om med exakt samma liv, komponenter, urvalsplaner och skrivarindata. Skrivinstruktionen byts; modell, temperatur och svarbudget behålls. Inga personer har valts bort efter textkvalitet.",
        "fixed_inputs": ["Hela det ursprungliga urvalet i sparad ordning", "Grunduppgifter och samtliga valda komponentvärden", "Hela livsunderlaget, även tidigare konflikter", "Exakt de arkiverade urvalsplanerna och skrivarens JSON-indata", "Modell, temperatur och svarbudget"],
        "changed_inputs": ["Skrivinstruktionen: " + previous.get("writer_style", "tidigare version") + " till " + style, "Ett nytt slumpmässigt modellsvar per person"],
        "revision_policy": "Writer stage only; format retries allowed. No new life, classifier, editor or judge calls.",
        "limits": ["Reused complete development cohort, not holdout or population validation.", "One stochastic answer per person; no causal effect-size claim.", "Source-life conflicts remain unchanged and must be attributed separately.", "Writer-control output does not establish end-to-end export readiness."],
        "cases_sha256": digest(cases), "sample_sha256": digest([c["row"] for c in cases]),
        "prompt_sha256": cfg["prompt_sha256"], "source_code_hashes": source_code_hashes(),
        "runner_sha256": sha(Path(__file__)), "registry_sha256": digest(registry)}
    output.mkdir(parents=True, exist_ok=True)
    for name, value in (("manifest.json", manifest), ("cases.json", cases), ("registry.json", registry),
                        ("sampled.json", [c["row"] for c in cases]), ("prompts.json", {"writer": system_prompt(style)})):
        write_fixed_json(output / name, value)
    write_fixed_json(output / "input_audit.json", {"cases_sha256": sha(output / "cases.json"),
        "checks": checks, "source_profile_n": len(cases), "excluded_source_people": [],
        "source_input_hashes": source_hashes})
    for rel, expected in manifest["source_code_hashes"].items():
        copy_fixed(ROOT / rel, output / "code_snapshot" / rel, expected)
    runner_target = output / "code_snapshot/research/rich_personas/methods" / Path(__file__).name
    copy_fixed(Path(__file__), runner_target, manifest["runner_sha256"])
    for rel, expected in source_hashes.items():
        copy_fixed(baseline / rel, output / "source_snapshot" / rel, expected)
    print(json.dumps({"prepared": len(cases), "style": style, "source": str(baseline),
                      "prompt_sha256": cfg["prompt_sha256"], "payloads_unchanged": True}))


def infer(output, key_file, workers):
    output = Path(output).resolve()
    manifest, cases = read(output / "manifest.json"), read(output / "cases.json")
    require(source_code_hashes() == manifest["source_code_hashes"], "Frozen source changed")
    require(sha(Path(__file__)) == manifest["runner_sha256"], "Frozen runner changed")
    require(digest(cases) == manifest["cases_sha256"], "Frozen cases changed")
    style = manifest["writer_style"]
    require(contract(style) == manifest["writer_contract"], "Frozen writer contract changed")
    require(read(output / "prompts.json") == {"writer": system_prompt(style)}, "Frozen prompt changed")
    for relative, expected in manifest["source_input_hashes"].items():
        require(sha(output / "source_snapshot" / relative) == expected, "Source evidence snapshot changed")
    client = GroundedClient(manifest["model"], key_file=key_file, timeout=240)
    def one(case):
        prior = case["source_profile"]
        require(build_payload(case["base"], prior["selected_components"], case["life_record"],
                              case["anchors"], case["passages"]) == case["payload"], "Frozen payload changed")
        result = write_person_prose(case["row"], prior["selected_components"], case["life_record"], output,
            client, narrative_seed=manifest["narrative_seed"], writer_style=style,
            anchors=case["anchors"], passages=case["passages"])
        prior_lineage = prior.get("stage_lineage") or {}
        profile = {**copy.deepcopy(prior), **result, "recipe": manifest["recipe"],
            "assessment_status": "unreviewed", "population_certified": False,
            "stage_lineage": {"sample_and_life": prior_lineage.get("sample_and_life", manifest["baseline_run"]),
                              "source_profile_run": manifest["baseline_run"], "prose": str(output)},
            "diagnostic_inputs": {"life_unchanged": True, "selected_components_unchanged": True,
                                  "plans_unchanged": True, "payload_unchanged": True, "new_classifier_or_editor": False}}
        write_fixed_json(output / "profiles" / (case["id"] + ".json"), profile)
        return profile
    completed, failures = {}, []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        pending = {pool.submit(one, case): case for case in cases}
        for future in as_completed(pending):
            case = pending[future]
            try:
                completed[case["id"]] = future.result()
                print(json.dumps({"completed": len(completed), "name": case["base"]["name"]}), flush=True)
            except Exception as error:
                failure = {"id": case["id"], "name": case["base"]["name"], "error": str(error)}
                failures.append(failure)
                with (output / "failure_events.jsonl").open("a") as log:
                    log.write(json.dumps(failure, ensure_ascii=False) + "\n")
                print(json.dumps(failure), flush=True)
            write_json(output / "failures.json", failures)
            ordered = [completed[c["id"]] for c in cases if c["id"] in completed]
            (output / "profiles.jsonl").write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in ordered))
    profiles = [completed[c["id"]] for c in cases if c["id"] in completed]
    write_json(output / "summary.json", {**cohort_summary(profiles), "expected_n": len(cases),
               "fully_completed_n": len(profiles), "failures": failures})
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, default=ROOT / "artifacts/rich/gemma_styleguide_v3_fresh8")
    parser.add_argument("--writer-style", choices=STYLES, default=STYLE)
    parser.add_argument("--infer", action="store_true")
    parser.add_argument("--key-file")
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("workers must be positive")
    if args.infer:
        infer(args.output, args.key_file, args.workers)
    else:
        prepare(args.output, args.baseline, args.writer_style)
