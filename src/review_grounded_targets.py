"""Run a separately recorded model comparison against frozen Swedish targets."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import threading

from evaluate_grounded import DEFAULT_TARGETS, TARGET_RUBRIC_VERSION, build_judge_request, digest, load_jsonl, validate_judgment
from grounded_prose import parse_json
from inference_client import GroundedClient, NVIDIA_URL


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--targets", type=Path, default=DEFAULT_TARGETS)
    parser.add_argument("--model", required=True)
    parser.add_argument("--url", default=NVIDIA_URL)
    parser.add_argument("--key-file")
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    rows = load_jsonl(args.input)
    targets = json.loads(args.targets.read_text(encoding="utf-8"))
    output = Path(args.out)
    output.parent.mkdir(parents=True, exist_ok=True)
    manifest_path = output.with_suffix(output.suffix + ".manifest.json")
    config = {"input_sha256": digest(rows), "targets_sha256": digest(targets), "model": args.model,
              "url": args.url, "invalid_format_retries": 1, "rubric_version": TARGET_RUBRIC_VERSION,
              "evaluator_code_sha256": __import__("hashlib").sha256(Path(__file__).with_name("evaluate_grounded.py").read_bytes()).hexdigest()}
    if manifest_path.exists():
        if json.loads(manifest_path.read_text()) != config:
            raise ValueError("Target review configuration changed; use a new output path")
    elif output.exists():
        raise ValueError("Existing target review lacks a manifest")
    else:
        manifest_path.write_text(json.dumps(config, indent=2) + "\n")
    previous = load_jsonl(output) if output.exists() else []
    done = {r["id"] for r in previous}
    if len(done) != len(previous):
        raise ValueError("Duplicate target review records")
    by_id = {r["uuid"]: r for r in rows}
    if len(by_id) != len(rows) or not done <= set(by_id):
        raise ValueError("Duplicate input or foreign target review identities")
    for record in previous:
        if record.get("record_sha256") != digest(by_id[record["id"]]) or record.get("targets_sha256") != digest(targets) or record.get("reviewer") != args.model:
            raise ValueError("Existing target receipt has stale input/targets/reviewer binding")
    client = GroundedClient(args.model, args.url, args.key_file)
    lock = threading.Lock()
    results = list(previous)
    with output.open("a", encoding="utf-8") as handle:
        def review(row):
            request = build_judge_request(row, targets)
            record = {key: request[key] for key in ("id", "record_sha256", "targets_sha256", "rubric_version")}
            record.update({"assessment_type": "model", "reviewer": args.model, "attempts": []})
            messages = request["messages"]
            errors = []
            for attempt in range(2):
                response = client.chat(messages, temperature=request["temperature"], max_tokens=request["max_tokens"])
                record["attempts"].append({"messages": messages, "response": response})
                try:
                    judgment = parse_json(response["text"])
                    errors = validate_judgment(row, judgment)
                    record["judgment"] = judgment
                except (ValueError, KeyError, TypeError) as error:
                    errors = [type(error).__name__ + ": invalid assessment JSON"]
                if not errors:
                    break
                messages = request["messages"] + [{"role": "assistant", "content": response["text"]},
                           {"role": "user", "content": "Repair only the assessment format/coverage; do not change the candidate. Errors: " + json.dumps(errors)}]
            record["validation_errors"] = errors
            with lock:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
                handle.flush()
                results.append(record)
                print(record["id"], "valid" if not errors else "invalid", record.get("judgment", {}).get("style_verdict"), flush=True)
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            list(pool.map(review, [r for r in rows if r["uuid"] not in done]))
    print(json.dumps({"records": len(results), "valid": sum(not r["validation_errors"] for r in results)}))
    return 1 if len(results) != len(rows) or any(r["validation_errors"] for r in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
