"""Replay fixed sampled rows through current generation, with no component editor.

This isolates life/writer fixes. It is a development test, never a fresh cohort or
an alternate production revision policy. Original failures remain untouched.
"""
import argparse
import hashlib
import json
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from inference_client import GroundedClient
from rich_pipeline import (LIFE_SYSTEM, RECIPE, WRITER_MODEL, WRITER_SYSTEM,
                           cohort_summary, digest, generation_contract, run_person, source_code_hashes, write_json)


def generate_rows(rows, source_indices, output, key_file, workers=2, *,
                  client_factory=None, person_runner=None, progress=None, narrative_seed=0):
    """Run independent people; each worker owns its client, output order is fixed.

    Injection points support offline tests, not alternate sampling or prompts.
    StageRunner inside run_person retains the existing receipt/resume behavior.
    """
    if workers not in (1, 2) or type(workers) is not int:
        raise ValueError("workers must be 1 or 2")
    if len(rows) != len(source_indices) or len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Each selected row needs one source index and a unique person ID")
    output = Path(output)
    factory = client_factory or GroundedClient
    runner = person_runner or run_person
    local = threading.local()
    progress_lock = threading.Lock()

    def emit(row, index, status):
        event = {"name": row["base"].get("name"), "index": index, "id": row["id"], "status": status}
        with progress_lock:
            if progress is not None:
                progress(event)
            else:
                print(json.dumps(event, ensure_ascii=False), flush=True)

    def generate(position, row, index):
        emit(row, index, "started")
        try:
            if not hasattr(local, "client"):
                local.client = factory(WRITER_MODEL, key_file=key_file, timeout=240)
            profile = runner(row, output, local.client, editor=False, narrative_seed=narrative_seed)
            write_json(output / "profiles" / (row["id"] + ".json"), profile)
        except Exception as error:
            emit(row, index, "failed")
            return position, None, {"id": row["id"], "index": index, "error": str(error)}
        emit(row, index, "completed")
        return position, profile, None

    outcomes = {}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(generate, position, row, index)
                   for position, (row, index) in enumerate(zip(rows, source_indices))]
        for future in as_completed(futures):
            position, profile, failure = future.result()
            outcomes[position] = (profile, failure)
    # Input order, not completion order, defines profiles.jsonl and failure lists.
    profiles = [outcomes[p][0] for p in range(len(rows)) if outcomes[p][0] is not None]
    failures = [outcomes[p][1] for p in range(len(rows)) if outcomes[p][1] is not None]
    return profiles, failures


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source-run", type=Path, required=True)
    ap.add_argument("--indices", type=int, nargs="+", required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--key-file", required=True)
    ap.add_argument("--workers", type=int, choices=(1, 2), default=2)
    ap.add_argument("--narrative-seed", type=int, default=0)
    args = ap.parse_args()
    source = json.loads((args.source_run / "sampled.json").read_text())
    if len(set(args.indices)) != len(args.indices) or any(i < 0 or i >= len(source) for i in args.indices):
        ap.error("indices must be distinct, in-range original sample positions")
    rows = [source[i] for i in args.indices]
    registry = json.loads((args.source_run / "registry.json").read_text())
    manifest = {"recipe": RECIPE, "n": len(rows), "model": WRITER_MODEL, "review_model": None,
                "narrative_seed": args.narrative_seed, "generation_contract": generation_contract(),
                "editor": "off", "refine": "off", "cohort_role": "development",
                "experiment": "fixed-input generation regression", "fresh_inference": True,
                "source_run": str(args.source_run.resolve()), "source_indices": args.indices,
                "source_sample_sha256": hashlib.sha256((args.source_run / "sampled.json").read_bytes()).hexdigest(),
                "sample_sha256": digest(rows), "registry_sha256": digest(registry),
                "source_code_hashes": source_code_hashes(),
                "workers": args.workers,
                "prompt_hashes": {name: hashlib.sha256(value.encode()).hexdigest()
                                  for name, value in (("life", LIFE_SYSTEM), ("writer", WRITER_SYSTEM))},
                "experiment_code_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "revision_policy": "Development generation regression: no classifier or component editing; current production classifier policy is unchanged."}
    args.output.mkdir(parents=True, exist_ok=True)
    previous = args.output / "manifest.json"
    if previous.exists() and json.loads(previous.read_text()) != manifest:
        raise ValueError("Inputs changed; preserve the original run")
    write_json(previous, manifest)
    write_json(args.output / "sampled.json", rows)
    write_json(args.output / "registry.json", registry)
    write_json(args.output / "prompts.json", {"life": LIFE_SYSTEM, "writer": WRITER_SYSTEM})
    (args.output / "experiment_snapshot.py").write_bytes(Path(__file__).read_bytes())
    for relative, expected in manifest["source_code_hashes"].items():
        content = (ROOT / relative).read_bytes()
        if hashlib.sha256(content).hexdigest() != expected:
            raise ValueError("Code changed while freezing")
        target = args.output / "code_snapshot" / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
    profiles, failures = generate_rows(rows, args.indices, args.output, args.key_file, args.workers,
                                      narrative_seed=args.narrative_seed)
    (args.output / "profiles.jsonl").write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in profiles))
    write_json(args.output / "failures.json", failures)
    write_json(args.output / "summary.json", {**cohort_summary(profiles), "expected_n": len(rows),
                                            "fully_completed_n": len(profiles), "generated_n": len(profiles),
                                            "all_people_accounted_for": len(profiles) == len(rows), "failures": failures})
    print(json.dumps({"completed_n": len(profiles), "expected_n": len(rows),
                      "failed_ids": [failure["id"] for failure in failures]}), flush=True)
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
