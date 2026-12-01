"""Run a different model and output budget against frozen character-writer inputs.

Development comparison only: no new person, life, selection or prompt generation.
Preparation verifies the baseline's raw requests before creating a frozen arm.
"""
import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from inference_client import GroundedClient
from rich_pipeline import StageRunner, cohort_summary, digest, source_code_hashes, write_fixed_json
from rich_writer_interface import VERSION, normalize_prose, validate_writer_output


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(output, baseline, model, max_tokens):
    baseline = baseline.resolve()
    source = read(baseline / "manifest.json")
    cases = read(baseline / "cases.json")
    prompt = read(baseline / "prompts.json")["writer"]
    rows = read(baseline / "sampled.json")
    if source["cases_sha256"] != digest(cases) or source["sample_sha256"] != digest(rows):
        raise ValueError("Baseline frozen inputs changed")
    if source["prompt_sha256"] != hashlib.sha256(prompt.encode()).hexdigest():
        raise ValueError("Baseline prompt changed")
    baseline_requests = {}
    for case in cases:
        path = baseline / "stages" / case["id"] / "prose.attempt1.json"
        receipt = read(path)["receipt"]
        expected = {"model": source["model"], "messages": [
            {"role": "system", "content": prompt},
            {"role": "user", "content": json.dumps(case["payload"], ensure_ascii=False)}],
            "temperature": 0.7, "max_tokens": 7000, "stream": False}
        if receipt["request"] != expected:
            raise ValueError("Baseline request does not match frozen case: " + case["id"])
        baseline_requests[str(path)] = sha(path)
    manifest = copy.deepcopy(source)
    manifest.update({"recipe": "writer-character-model-diagnostic-v1", "model": model,
        "comparison_kind": "model_only", "baseline_model": source["model"],
        "baseline_run": str(baseline), "baseline_profiles_sha256": sha(baseline / "profiles.jsonl"),
        "baseline_requests": baseline_requests, "source_code_hashes": source_code_hashes(),
        "experiment_code_sha256": sha(Path(__file__)), "temperature": 0.7, "max_tokens": max_tokens,
        "changed_request_keys": ["max_tokens", "model"], "reasoning_mode": "default",
        "prior_attempt_context": {"run": "artifacts/rich/character_writer_nemotron35",
            "failed_calls": 2, "usage_of_failed_calls": "unknown: old client discarded null-content response receipts",
            "instrumented_probe": "artifacts/rich/character_writer_nemotron35/transport_probe.json",
            "probe_calls": 1, "probe_input_tokens": 21489, "probe_output_tokens": 7000,
            "probe_finish_reason": "length", "probe_reasoning_tokens": 7000,
            "decision": "User requested increased output limit. Keep default reasoning and raise max_tokens to 32768."},
        "model_selection": {"catalog_checked": "2026-11-29",
            "endpoint": "https://inference-api.nvidia.com/v1/models",
            "basis": "User requested latest Nemotron Super. Non-preview Nemotron 3.5 Super VL is available.",
            "official_release": "https://research.nvidia.com/labs/nemotron/Nemotron-3.5-Super-and-Lightning/"},
        "limits": ["Two deliberately chosen development cases, not a population sample.",
            "Model ID and output budget change against archived Gemma requests; all messages and temperature remain identical. Default reasoning remains enabled.",
            "One generation per person, with format retries only; no production multi-candidate or style judge.",
            "No generated life-stage receipt; reconciled old life and selection are reused exactly.",
            "This diagnostic is not eligible for the production exporter."]})
    output.mkdir(parents=True, exist_ok=True)
    for relative, expected in manifest["source_code_hashes"].items():
        original = ROOT / relative
        target = output / "code_snapshot" / relative
        if sha(original) != expected or (target.exists() and sha(target) != expected):
            raise ValueError("Source changed before snapshot: " + relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(original.read_bytes())
    for name, value in (("manifest.json", manifest), ("cases.json", cases),
                        ("sampled.json", rows), ("prompts.json", {"writer": prompt}),
                        ("registry.json", read(baseline / "registry.json"))):
        write_fixed_json(output / name, value)
    print(json.dumps({"prepared": len(cases), "model": model, "changed_request_keys": ["max_tokens", "model"]}))


def infer(output, key_file):
    manifest = read(output / "manifest.json")
    cases = read(output / "cases.json")
    prompt = read(output / "prompts.json")["writer"]
    if source_code_hashes() != manifest["source_code_hashes"] or sha(Path(__file__)) != manifest["experiment_code_sha256"]:
        raise ValueError("Frozen code changed")
    if digest(cases) != manifest["cases_sha256"] or digest(read(output / "sampled.json")) != manifest["sample_sha256"]:
        raise ValueError("Frozen cases changed")
    if hashlib.sha256(prompt.encode()).hexdigest() != manifest["prompt_sha256"]:
        raise ValueError("Frozen prompt changed")
    for path, expected in manifest["baseline_requests"].items():
        if sha(Path(path)) != expected:
            raise ValueError("Baseline request changed")
    client = GroundedClient(manifest["model"], key_file=key_file, timeout=240)
    runner = StageRunner(output, client)
    profiles, failures, checks = [], [], []
    for case in cases:
        try:
            raw = runner.run(case["id"], "prose", prompt, case["payload"], validate_writer_output,
                             temperature=manifest["temperature"], max_tokens=manifest["max_tokens"])
            old = read(Path(manifest["baseline_run"]) / "stages" / case["id"] / "prose.attempt1.json")["receipt"]["request"]
            new = read(output / "stages" / case["id"] / "prose.attempt1.json")["receipt"]["request"]
            changed = sorted(k for k in old.keys() | new.keys() if old.get(k) != new.get(k))
            if changed != manifest["changed_request_keys"]:
                raise ValueError("Comparison has unexpected changed request keys: " + str(changed))
            checks.append({"id": case["id"], "changed_request_keys": changed})
            profile = {"id": case["id"], "recipe": manifest["recipe"], "base": case["base"],
                "initial_components": case["row"]["components"]["assignments"],
                "selected_components": case["row"]["components"]["assignments"],
                "life_record": case["life_record"],
                "editor": {"edits": [], "reason": "No component editing in this diagnostic"},
                "editor_invoked": False, "writer_interface_version": VERSION,
                "narrative_selection": {"anchors": case["anchors"], "passages": case["passages"]},
                "diagnostic_inputs": {"reconciliation": case["reconciliation"], "anchor_sha256": case["anchor_sha256"]},
                "assessment_status": "unreviewed", "population_certified": False, **normalize_prose(raw)}
            write_fixed_json(output / "profiles" / (case["id"] + ".json"), profile)
            profiles.append(profile)
            print(json.dumps({"name": case["base"]["name"], "status": "completed"}), flush=True)
        except Exception as error:
            failures.append({"id": case["id"], "error": str(error)})
            print(json.dumps({"name": case["base"]["name"], "status": "failed", "error": str(error)}), flush=True)
    (output / "profiles.jsonl").write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in profiles))
    write_fixed_json(output / "request_comparison.json", checks)
    write_fixed_json(output / "failures.json", failures)
    write_fixed_json(output / "summary.json", {**cohort_summary(profiles), "expected_n": manifest["n"],
        "completed_n": len(profiles), "fully_completed_n": len(profiles), "failures": failures})
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--model")
    parser.add_argument("--max-tokens", type=int, default=32768)
    parser.add_argument("--infer", action="store_true")
    parser.add_argument("--key-file")
    args = parser.parse_args()
    if args.infer:
        infer(args.output, args.key_file)
    elif args.baseline and args.model:
        prepare(args.output, args.baseline, args.model, args.max_tokens)
    else:
        parser.error("Preparation requires --baseline and --model")
