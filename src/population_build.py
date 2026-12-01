"""Resume an exact rich statistical population in independently verified shards.

No model inference occurs here. Global indices retain the ordinary sampler's
identity and independent module RNG streams even when workers sort execution by
demographic context. The 100 biography indices are selected once independently.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import random
import shutil
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from population_store import VERSION, PopulationStore, build_identity_index, canonical, merge_catalog, project_row

ROOT = Path(__file__).resolve().parents[1]
# Process parallelism owns the CPU budget; avoid BLAS thread multiplication.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
_SAMPLER = None
_DIRECTORY = None
_CONTRACT = None
_BASE = None


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for data in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(data)
    return digest.hexdigest()


def write_json(path, value):
    path = Path(path)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    temp.replace(path)


def biography_indices(size, count=100, seed=2026120102):
    if not 0 <= count <= size:
        raise ValueError("Biography count must be between zero and population size")
    return sorted(random.Random(seed).sample(range(size), count))


def initialize_worker(directory, contract):
    global _SAMPLER, _DIRECTORY, _CONTRACT, _BASE
    from rich_sampling import prepare_rich_sampler
    from grounded_population import PopulationSampler
    _DIRECTORY, _CONTRACT = Path(directory), contract
    _BASE = PopulationSampler(ROOT).base
    _SAMPLER = prepare_rich_sampler(contract["seed"], root=ROOT,
        recipe=contract["recipe"], name_model=contract["name_model"],
        migration_scenario=contract["migration_scenario"], compact_identity=True,
        persist_joint_state=contract["persist_joint_state"])
    actual = hashlib.sha256(canonical(_SAMPLER.registry).encode()).hexdigest()
    if actual != contract["registry_sha256"]:
        raise ValueError("Worker registry differs from frozen population contract")


def _context_key(index):
    # This repeats only the base cell's random draw. No source-rich persona is
    # created and no global random stream is consumed or reordered.
    cell, _ = _BASE.sample(random.Random(
        f"grounded-population-v1:{_CONTRACT['seed']}:{index}:base"))
    return cell["sex_code"], cell["age"], cell["county_code"]


def build_shard(bounds):
    import pyarrow as pa
    import pyarrow.parquet as pq
    start, stop = bounds
    prefix = f"part-{start:08d}-{stop:08d}"
    target = _DIRECTORY / "shards" / (prefix + ".parquet")
    receipt_path = target.with_suffix(".json")
    if target.exists() and receipt_path.exists():
        receipt = json.loads(receipt_path.read_text())
        if receipt["contract_sha256"] != _CONTRACT["contract_sha256"] or receipt["sha256"] != sha256(target):
            raise ValueError("Existing shard does not match frozen contract: " + prefix)
        return {"start": start, "stop": stop, "rows": stop-start, "resumed": True, "seconds": 0}
    started = time.monotonic()
    indices = sorted(range(start, stop), key=_context_key)
    rows, catalog = [], {}
    for index in indices:
        row = _SAMPLER.sample_one(index)
        if row["index"] != index or row["seed"] != _CONTRACT["seed"]:
            raise ValueError("Sampler changed global population identity")
        rows.append(project_row(row, catalog))
    # Values are strings; this deliberately avoids first-row Arrow inference
    # losing properties that first appear later in an age or eligibility cell.
    keys = sorted(set().union(*(row.keys() for row in rows)))
    schema = pa.schema([(key, pa.int64() if key == "index" else pa.string()) for key in keys])
    table = pa.Table.from_pylist(rows, schema=schema)
    temp = target.with_suffix(".parquet.tmp")
    pq.write_table(table, temp, compression="zstd", compression_level=3,
                   use_dictionary=True, row_group_size=10000, write_statistics=True)
    temp.replace(target)
    receipt = {"start": start, "stop": stop, "rows": len(rows),
        "sha256": sha256(target), "bytes": target.stat().st_size,
        "contract_sha256": _CONTRACT["contract_sha256"],
        "seconds": round(time.monotonic()-started, 3), "properties": catalog}
    write_json(receipt_path, receipt)
    return {k: v for k, v in receipt.items() if k != "properties"}


def make_contract(size, seed, recipe, name_model, migration_scenario=None, sample_count=100, sample_seed=2026120102):
    import duckdb
    import numpy
    import pyarrow
    from rich_sampling import prepare_rich_sampler
    sampler = prepare_rich_sampler(seed, root=ROOT, recipe=recipe,
        name_model=name_model, migration_scenario=migration_scenario,
        compact_identity=True, persist_joint_state=True)
    registry = sampler.registry
    source_hashes = dict(registry["input_hashes"])
    base_manifest = json.loads((ROOT / "data/grounded_sources/manifest.json").read_text())
    source_hashes.update(base_manifest["files"])
    source_hashes["data/grounded_sources/manifest.json"] = sha256(ROOT / "data/grounded_sources/manifest.json")
    supplemental = {relative: sha256(ROOT / relative) for relative in (
        "data/taxonomy/task_catalogue_v3.parquet", "data/taxonomy/task_catalogue_v3.source.json",
        "data/taxonomy/ssyk4.json", "config/release-v4.json") if (ROOT / relative).exists()}
    contract = {"version": VERSION, "population_size": size, "seed": seed,
        "reference_year": 2025, "recipe": recipe, "name_model": name_model,
        "runtime_versions": {"python": platform.python_version(), "numpy": numpy.__version__,
                             "pyarrow": pyarrow.__version__, "duckdb": duckdb.__version__},
        "persist_joint_state": True,
        "migration_scenario": migration_scenario,
        "statistical_layer": "actual deterministic pre-editor rich-sampler draw",
        "biography_sample": {"seed": sample_seed, "count": sample_count,
            "indices": biography_indices(size, sample_count, sample_seed),
            "selection": "simple random sample without replacement, independent of all values"},
        "registry_sha256": hashlib.sha256(canonical(registry).encode()).hexdigest(),
        "supplemental_generation_inputs": supplemental,
        "source_input_hashes": source_hashes,
        "source_code_hashes": {str(path.relative_to(ROOT)): sha256(path) for path in sorted((ROOT / "src").glob("*.py"))},
        "storage": {"format": "Parquet categorical and numeric-value projection + SQLite identity index",
            "preserves": "all base property values, every component value including nested leaves, every unavailable reason, assignment origins",
            "receipts": "shared frozen registry and source inputs; full per-person receipt deterministically replayable",
            "execution_order": "sorted by demographic context inside each shard, original per-index RNG streams unchanged"},
        "limits": ["Synthetic model draws are not observations of real residents.",
            "10,000,000 is the chosen synthetic population size; the source reference population differs.",
            "Unknown, unavailable, outside source scope and negative measurements remain distinct.",
            "Population figures describe assignments before model plausibility edits and biographies.",
            "Name associations, transported relationships and unmeasured joints remain labeled modeling assumptions."]}
    contract["contract_sha256"] = hashlib.sha256(canonical(contract).encode()).hexdigest()
    return contract, registry


def freeze(directory, contract, registry):
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "shards").mkdir(exist_ok=True)
    path = directory / "manifest.json"
    if path.exists():
        old = json.loads(path.read_text())
        if old != contract:
            raise ValueError("Population configuration or source code changed. Choose a new output directory.")
    else:
        write_json(path, contract)
    write_json(directory / "registry.json", registry)
    for relative, expected in {**contract["source_input_hashes"], **contract["source_code_hashes"],
                               **contract["supplemental_generation_inputs"]}.items():
        source = (ROOT / relative).resolve()
        if not source.is_relative_to(ROOT) or sha256(source) != expected:
            raise ValueError("Frozen input changed: " + relative)
        destination = directory / "replay" / relative
        if destination.exists() and sha256(destination) == expected:
            continue
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary = destination.with_suffix(destination.suffix + ".tmp")
        shutil.copyfile(source, temporary)
        temporary.replace(destination)
    write_json(directory / "freeze-complete.json", {"contract_sha256": contract["contract_sha256"]})


def collect_properties(directory):
    catalog, rows, expected = {}, 0, 0
    for receipt_path in sorted((directory / "shards").glob("*.json")):
        receipt = json.loads(receipt_path.read_text())
        if receipt["start"] != expected:
            raise ValueError("Population shards have a gap or overlap")
        expected = receipt["stop"]
        rows += receipt["rows"]
        merge_catalog(catalog, receipt["properties"])
    write_json(directory / "properties.json", catalog)
    return rows


def summarize(directory):
    store = PopulationStore(directory)
    result = {"population_size": store.metadata()["materialized_count"],
              "statistical_layer": "actual full draw before narrative or editor changes",
              "properties": {}}
    for descriptor in store.properties():
        if descriptor.get("role") == "identifier":
            continue
        ident = descriptor["id"]
        result["properties"][ident] = store.distribution(ident)
    store.close()
    write_json(directory / "summary.json", result)
    return result


def build(options):
    directory = options.output.resolve()
    frozen_script = directory / "replay" / "src" / "population_build.py"
    manifest_path = directory / "manifest.json"
    if manifest_path.exists() and frozen_script.is_file() and Path(__file__).resolve() != frozen_script:
        frozen_contract = json.loads(manifest_path.read_text())
        for relative, expected in {**frozen_contract["source_input_hashes"],
                                   **frozen_contract["source_code_hashes"],
                                   **frozen_contract.get("supplemental_generation_inputs", {})}.items():
            path = directory / "replay" / relative
            if not path.is_file() or sha256(path) != expected:
                raise ValueError("Existing frozen runtime incomplete or changed: " + relative)
        # Resume the original executable recipe even after non-statistical
        # report/server improvements have changed the working source tree.
        os.execv(sys.executable, [sys.executable, str(frozen_script), *sys.argv[1:]])
    started = time.monotonic()
    contract, registry = make_contract(options.size, options.seed, options.recipe,
        options.name_model, options.migration_scenario, options.sample_count, options.sample_seed)
    freeze(directory, contract, registry)
    if Path(__file__).resolve() != frozen_script:
        # All workers import this immutable source/source-data snapshot. Ongoing
        # repository cleanup cannot alter name-model hashes or later shards.
        print(canonical({"status": "frozen", "runtime": str(frozen_script),
                         "contract_sha256": contract["contract_sha256"]}), flush=True)
        os.execv(sys.executable, [sys.executable, str(frozen_script), *sys.argv[1:]])
    bounds = [(start, min(options.size, start+options.shard_size)) for start in range(0, options.size, options.shard_size)]
    done = 0
    with ProcessPoolExecutor(max_workers=options.workers, initializer=initialize_worker,
                             initargs=(str(directory), contract)) as executor:
        futures = {executor.submit(build_shard, pair): pair for pair in bounds}
        for future in as_completed(futures):
            receipt = future.result()
            done += receipt["rows"]
            elapsed = time.monotonic()-started
            progress = {"status": "building", "completed_rows": done, "population_size": options.size,
                        "elapsed_seconds": round(elapsed, 2), "rows_per_second": round(done/elapsed, 2),
                        "last_shard": receipt}
            write_json(directory / "progress.json", progress)
            print(canonical(progress), flush=True)
    count = collect_properties(directory)
    if count != options.size:
        raise ValueError("Population row count does not equal requested size")
    write_json(directory / "progress.json", {"status": "indexing", "completed_rows": count})
    build_identity_index(directory)
    if not options.skip_summary:
        write_json(directory / "progress.json", {"status": "aggregating", "completed_rows": count})
        summarize(directory)
    store = PopulationStore(directory)
    actual = store.metadata()["materialized_count"]
    unique = store.connection.execute('SELECT count(DISTINCT "index"),count(DISTINCT uuid),min("index"),max("index") FROM people').fetchone()
    if actual != options.size or unique != (options.size, options.size, 0, options.size-1):
        raise ValueError("Final identity coverage check failed")
    sample = []
    for index in contract["biography_sample"]["indices"]:
        person = store.person(index)
        if person is None:
            raise ValueError("Selected biography index missing from population")
        sample.append({"index": index, "uuid": person["uuid"], "name": person["name"]})
    write_json(directory / "biography-sample.json", {**contract["biography_sample"], "people": sample})
    store.close()
    complete = {"status": "complete", "completed_rows": actual,
                "elapsed_seconds": round(time.monotonic()-started, 2), "unique_ids": unique[1],
                "identity_index_sha256": sha256(directory / "identity.sqlite"),
                "population_contract_sha256": contract["contract_sha256"]}
    write_json(directory / "progress.json", complete)
    print(canonical(complete), flush=True)


def parser():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--size", type=int, default=10_000_000)
    ap.add_argument("--seed", type=int, default=2026120101)
    ap.add_argument("--recipe", default="rich-swedish-development-0.30")
    ap.add_argument("--name-model", default="family-birthplaces")
    ap.add_argument("--migration-scenario", default=None)
    ap.add_argument("--sample-count", type=int, default=100)
    ap.add_argument("--sample-seed", type=int, default=2026120102)
    ap.add_argument("--shard-size", type=int, default=10000)
    ap.add_argument("--workers", type=int, default=max(1, min(6, (os.cpu_count() or 2)-2)))
    ap.add_argument("--skip-summary", action="store_true", help="Benchmark only: defer aggregate computation")
    return ap


if __name__ == "__main__":
    ap = parser()
    options = ap.parse_args()
    if options.size < 1 or options.shard_size < 1 or options.workers < 1:
        ap.error("size, shard-size and workers must be positive")
    build(options)
