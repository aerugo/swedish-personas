"""Four fixed development inputs, one alternate writer, no judge or auto-selection."""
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
from rich_pipeline import StageRunner, digest, source_code_hashes, validate_prose, write_json


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--key-file", required=True)
    args = ap.parse_args()
    sampled = json.loads((args.run / "sampled.json").read_text())[:4]
    cases = []
    for row in sampled:
        profile = json.loads((args.run / "profiles" / (row["id"] + ".json")).read_text())
        folder = args.run / "stages" / row["id"]
        final = json.loads((folder / "prose.json").read_text())
        attempt = final["validation_attempts"][-1]["attempt"]
        request = json.loads((folder / f"prose.attempt{attempt}.json").read_text())["receipt"]["request"]
        cases.append({"id": row["id"], "profile": profile, "system": request["messages"][0]["content"],
                      "payload": json.loads(request["messages"][1]["content"]),
                      "temperature": request["temperature"], "max_tokens": request["max_tokens"]})
    manifest = {"experiment": "writer-model-ablation", "declared_before_inference": True,
                "source_run": str(args.run.resolve()), "source_manifest": json.loads((args.run / "manifest.json").read_text()),
                "n": len(cases), "ids": [c["id"] for c in cases], "model": args.model,
                "cases_sha256": digest(cases), "source_code_hashes": source_code_hashes(),
                "experiment_code_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "purpose": "Isolate writer model with the exact existing life record, system prompt and payload. Full manual reading, no pairwise judge, auto-selection or rewriting loop.",
                "limit": "Development comparison on four fixed people, not fresh evaluation. Source life errors may persist; wording cannot establish population fidelity."}
    args.output.mkdir(parents=True, exist_ok=True)
    if (args.output / "manifest.json").exists() and json.loads((args.output / "manifest.json").read_text()) != manifest:
        raise ValueError("Changed ablation: preserve prior run")
    write_json(args.output / "manifest.json", manifest)
    write_json(args.output / "cases.json", cases)
    for relative in manifest["source_code_hashes"]:
        target = args.output / "code_snapshot" / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((ROOT / relative).read_bytes())
    (args.output / "experiment_snapshot.py").write_bytes(Path(__file__).read_bytes())
    client = GroundedClient(args.model, key_file=args.key_file, timeout=240)
    runner = StageRunner(args.output, client)

    def generate(case):
        result = runner.run(case["id"], "writer_variant", case["system"], case["payload"], validate_prose,
                            temperature=case["temperature"], max_tokens=case["max_tokens"])
        value = {"id": case["id"], "writer_model": args.model, "life_model": manifest["source_manifest"]["model"],
                 "baseline_texts": case["profile"]["texts"], **result}
        write_json(args.output / "results" / (case["id"] + ".json"), value)
        return value

    results, failures = [], []
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = {pool.submit(generate, c): c["id"] for c in cases}
        for future in as_completed(futures):
            try:
                results.append(future.result())
            except Exception as error:
                failures.append({"id": futures[future], "error": str(error)})
    write_json(args.output / "summary.json", {"expected_n": len(cases), "completed_n": len(results), "failures": failures,
                                               "manual_comparison_pending": True, "automatically_selected": False})
    print(json.dumps({"completed": len(results), "failures": failures}))
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
