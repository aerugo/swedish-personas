"""Grounded-mode integration for the existing generate/seeds/prose CLIs."""
import hashlib
import json
import platform
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode()).hexdigest()


def write_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def generate_grounded(size, seed, output, enrich=True):
    import pyarrow as pa
    import pyarrow.parquet as pq
    from dataset_schema import SCHEMA, SEED_SCHEMA, CONDITION_SCHEMA
    from grounded_population import sample_population
    rows = sample_population(size, seed)
    if enrich:
        from grounded_ulf import enrich_population
        rows = enrich_population(rows, seed)
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    side = output.with_name(output.stem + "_grounded_seeds.jsonl")
    companions = [output.with_name(output.stem + suffix) for suffix in ("_seeds.parquet", "_conditions.parquet", "_generation.json")]
    if output.exists() or side.exists() or any(p.exists() for p in companions):
        raise ValueError("Use a new output path; existing sampled people are never overwritten")
    structured = []
    seed_rows = []
    for row in rows:
        record = {k: row.get(k) for k in SCHEMA.names}
        for field in row["grounded_dossier"]["field_states"]:
            record[field] = ""
        record["skills_and_expertise_list"] = "[]"
        record["hobbies_and_interests_list"] = "[]"
        structured.append(record)
        seed_rows.append({k: row.get(k) for k in SEED_SCHEMA.names})
    pq.write_table(pa.Table.from_pylist(structured, schema=SCHEMA), output)
    pq.write_table(pa.Table.from_pylist(seed_rows, schema=SEED_SCHEMA), output.with_name(output.stem + "_seeds.parquet"))
    # Specific FHM observations live in the evidence ledger. No fabricated diagnosis rows.
    pq.write_table(pa.Table.from_pylist([], schema=CONDITION_SCHEMA), output.with_name(output.stem + "_conditions.parquet"))
    side.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    write_json(output.with_name(output.stem + "_generation.json"), {
        "mode": "grounded", "size": size, "seed": seed, "cohort_sha256": digest(rows),
        "sources": {key: value for row in rows for key, value in row["grounded_dossier"]["sources"].items()},
        "population_representativeness_verified": False,
        "note": "Source-supported conditional sampling; see each fact's measurement and dependence limitations."})
    print(f"Wrote {len(rows)} sourced synthetic people to {output}; factual seeds: {side}")
    return rows


def extract_grounded_seeds(data, output, n):
    data = Path(data)
    source = data.with_name(data.stem + "_grounded_seeds.jsonl")
    rows = [json.loads(line) for line in source.read_text(encoding="utf-8").splitlines() if line.strip()]
    if n is not None and (n < 1 or n > len(rows)):
        raise ValueError("--n must be between 1 and the existing cohort size")
    rows = rows[:n]
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    content = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    if output.exists() and output.read_text(encoding="utf-8") != content:
        raise ValueError("Refusing to replace different factual seeds")
    output.write_text(content, encoding="utf-8")
    print(f"{len(rows)} grounded seed records -> {output}")


def run_grounded_prose(args):
    from grounded_prose import write_grounded
    from inference_client import GroundedClient, NVIDIA_URL
    seeds = [json.loads(line) for line in Path(args.seeds).read_text(encoding="utf-8").splitlines() if line.strip()]
    if args.shard:
        k, n = map(int, args.shard.split("/"))
        if n < 1 or not 0 <= k < n:
            raise ValueError("--shard must be K/N with 0 <= K < N")
        seeds = seeds[k::n]
    seeds = seeds[:args.limit]
    if not seeds or len({s["uuid"] for s in seeds}) != len(seeds):
        raise ValueError("Expected nonempty unique seed records")
    if not all("grounded_dossier" in s for s in seeds):
        raise ValueError("Grounded mode requires source-traced seeds; legacy authored fields cannot be promoted")
    if not args.model:
        raise ValueError("Grounded mode requires an explicit --model")
    url = args.url or NVIDIA_URL
    client = GroundedClient(args.model, url, args.key_file, args.http_timeout)
    judge = GroundedClient(args.judge_model, url, args.key_file, args.http_timeout) if args.judge_model else None
    output = Path(args.out)
    output.parent.mkdir(parents=True, exist_ok=True)
    manifest_path = output.with_suffix(output.suffix + ".manifest.json")
    source_files = ["grounded_prose.py", "grounded_io.py", "inference_client.py", "prose_generate.py",
                    "work_contracts.py", "dataset_schema.py"]
    signature = {"schema_version": "1.0", "recipe": "grounded", "input_sha256": digest(seeds),
                 "writer": args.model, "judge": args.judge_model, "url": url,
                 "max_repairs": args.max_repairs, "python": platform.python_version(),
                 "source_sha256": {f: hashlib.sha256((ROOT / "src" / f).read_bytes()).hexdigest() for f in source_files}}
    if manifest_path.exists():
        if json.loads(manifest_path.read_text()) != signature:
            raise ValueError("Run configuration changed; use a fresh output path, preserving previous attempts")
    elif output.exists():
        raise ValueError("Existing output has no matching run manifest")
    else:
        write_json(manifest_path, signature)
    previous = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines() if line.strip()] if output.exists() else []
    ids = [r["uuid"] for r in previous]
    if len(ids) != len(set(ids)) or not set(ids) <= {s["uuid"] for s in seeds}:
        raise ValueError("Output contains duplicate or foreign identities")
    seed_lookup = {s["uuid"]: s for s in seeds}
    for record in previous:
        seed = seed_lookup[record["uuid"]]
        if record.get("input_sha256") != digest(seed) or record.get("grounded_dossier") != seed["grounded_dossier"]:
            raise ValueError("Existing output differs from its sampled input")
        if "failed" not in record:
            from grounded_prose import FIELDS, derived_lists
            evidence = record.get("grounded", {})
            texts = {field: record.get(field) for field in FIELDS}
            if evidence.get("input_dossier") != seed["grounded_dossier"] or evidence.get("output_sha256") != digest(texts):
                raise ValueError("Existing output text or evidence changed after generation")
            if any(record.get(key) != value for key, value in derived_lists(seed).items()):
                raise ValueError("Existing auxiliary lists differ from source labels")
    # Completed failures are recorded attempts, never silently resampled/retried.
    done = set(ids)
    todo = [s for s in seeds if s["uuid"] not in done]
    lock = threading.Lock()
    results = list(previous)
    with output.open("a", encoding="utf-8") as handle:
        def run(seed):
            try:
                result = write_grounded(client, seed, judge_client=judge, max_repairs=args.max_repairs)
            except Exception as error:
                result = {"uuid": seed["uuid"], "failed": [str(error)], "grounded_dossier": seed["grounded_dossier"]}
            result["input_sha256"] = digest(seed)
            result["grounded_dossier"] = seed["grounded_dossier"]
            with lock:
                handle.write(json.dumps(result, ensure_ascii=False) + "\n")
                handle.flush()
                results.append(result)
                print(f"{len(results)}/{len(seeds)} {seed['uuid']}: {'failed' if 'failed' in result else 'written'}", flush=True)
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            list(pool.map(run, todo))
    failures = sum("failed" in r for r in results)
    summary = {"expected": len(seeds), "attempted": len(results), "failed": failures,
               "written": len(results) - failures, "judge_enabled": judge is not None,
               "automatic_checks_are_not_population_validation": True}
    write_json(output.with_suffix(output.suffix + ".summary.json"), summary)
    print(json.dumps(summary))
    return 1 if failures else 0
