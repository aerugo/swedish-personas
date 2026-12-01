"""Exact shared fit cache for an already frozen population build.

This operational adapter never changes the frozen recipe, model hash or random
streams. It stores the original fit method's arrays verbatim, then maps those
arrays read-only in each worker instead of repeating deterministic matrix fits.
The immutable replay tree remains authoritative and is never edited here.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import sys
import time
from pathlib import Path

VERSION = "exact-family-fit-cache-v1"
ARRAY_KEYS = ("prior", "target", "latent_name_mass", "conditional_groups",
              "active_latent_rows", "compatibility_scores")
_CACHE = None
_ORIGINAL = None


def sha256(path):
    value = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024*1024), b""):
            value.update(block)
    return value.hexdigest()


def write_json(path, value):
    path = Path(path)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    temporary.replace(path)


def load_frozen(data, *, verify=True):
    data = Path(data).resolve()
    manifest = json.loads((data / "manifest.json").read_text())
    replay = data / "replay"
    if verify:
        for relative, expected in {**manifest["source_input_hashes"], **manifest["source_code_hashes"],
                                   **manifest.get("supplemental_generation_inputs", {})}.items():
            path = replay / relative
            if not path.is_relative_to(replay) or not path.is_file() or sha256(path) != expected:
                raise ValueError("Frozen input changed: " + relative)
    sys.path.insert(0, str(replay / "src"))
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    for name in ("rich_name_birthplaces", "rich_sampling", "population_build", "population_store"):
        loaded = sys.modules.get(name)
        if loaded is not None and not Path(loaded.__file__).resolve().is_relative_to(replay):
            raise RuntimeError("Run this adapter in a fresh process; non-frozen module already loaded: " + name)
    return data, manifest, replay


class ExactFitCache:
    def __init__(self, path, *, verify_files=True, expected_manifest=None):
        import numpy as np
        self.path = Path(path).resolve()
        digest = sha256(self.path / "manifest.json")
        if expected_manifest and digest != expected_manifest:
            raise ValueError("Fit cache manifest changed")
        self.manifest_sha256 = digest
        self.manifest = json.loads((self.path / "manifest.json").read_text())
        if self.manifest["version"] != VERSION:
            raise ValueError("Unsupported fit cache")
        for filename, receipt in self.manifest["files"].items():
            source = self.path / filename
            if not source.is_file() or source.stat().st_size != receipt["bytes"]:
                raise ValueError("Fit cache file missing or size changed: " + filename)
            if verify_files and sha256(source) != receipt["sha256"]:
                raise ValueError("Fit cache file digest changed: " + filename)
        self.entries = json.loads((self.path / "contexts.json").read_text())
        self.lookup = {tuple(entry["key"]): i for i, entry in enumerate(self.entries)}
        if len(self.lookup) != self.manifest["context_count"]:
            raise ValueError("Duplicate or missing cache contexts")
        self.arrays = {key: np.load(self.path / (key + ".npy"), mmap_mode="r", allow_pickle=False)
                       for key in ARRAY_KEYS}
        if any(value.flags.writeable for value in self.arrays.values()):
            raise ValueError("Cache arrays must be read-only")

    def fit(self, sampler, age, sex, county=None):
        if sampler.model_sha256 != self.manifest["model_sha256"]:
            raise ValueError("Fit cache model differs from frozen sampler")
        key = sampler.context(age, sex, county)
        index = self.lookup.get(key)
        if index is None:
            # Interactive national/marginal queries may use other valid contexts.
            # Actual population county draws all belong to the verified cache.
            return _ORIGINAL(sampler, age, sex, county)
        entry = self.entries[index]
        result = dict(entry["metadata"])
        for name, array in self.arrays.items():
            shape = entry["shapes"][name]
            result[name] = array[(index, *(slice(0, n) for n in shape))]
        return result


def install(data, cache_path, *, verify=True, expected_manifest=None):
    global _CACHE, _ORIGINAL
    _, contract, _ = load_frozen(data, verify=verify)
    from rich_name_birthplaces import FamilyBirthplaceSampler
    cache = ExactFitCache(cache_path, verify_files=verify, expected_manifest=expected_manifest)
    if cache.manifest["source_code_hashes"] != contract["source_code_hashes"] or cache.manifest["source_input_hashes"] != contract["source_input_hashes"]:
        raise ValueError("Cache source inputs differ from frozen population")
    if _ORIGINAL is None:
        _ORIGINAL = FamilyBirthplaceSampler.fit
    _CACHE = cache
    FamilyBirthplaceSampler.fit = cached_fit
    return cache


def cached_fit(sampler, age, sex, county=None):
    if _CACHE is None:
        raise RuntimeError("Worker fit cache was not initialized")
    return _CACHE.fit(sampler, age, sex, county)


def prepare(data, destination):
    started = time.monotonic()
    data, contract, replay = load_frozen(data)
    import numpy as np
    from rich_name_birthplaces import FamilyBirthplaceSampler
    from grounded_population import PopulationSampler
    if destination.exists():
        cache = ExactFitCache(destination)
        if cache.manifest["source_code_hashes"] != contract["source_code_hashes"]:
            raise ValueError("Existing cache belongs to another frozen source snapshot")
        print(json.dumps({"status": "cache_verified", "contexts": cache.manifest["context_count"]}), flush=True)
        return
    temporary = destination.with_name(destination.name + ".preparing")
    temporary.mkdir(parents=True, exist_ok=True)
    model = FamilyBirthplaceSampler(replay)
    population = PopulationSampler(replay)
    contexts = sorted({(int(r["age"]) if not r["age"].startswith("100") else 100,
                        r["sex_code"], r["county_code"]) for r in population.base.rows},
                      key=lambda key: (key[1], key[0], key[2]))
    first = model.fit(*contexts[0])
    maximum_shapes = {key: list(first[key].shape) for key in ARRAY_KEYS}
    maximum_shapes["active_latent_rows"] = [len(model.labels)**2]
    maximum_shapes["compatibility_scores"] = [len(model.labels)**2, len(model.group_profiles)]
    arrays = {key: np.lib.format.open_memmap(temporary / (key + ".npy"), mode="w+",
                dtype=first[key].dtype, shape=(len(contexts), *maximum_shapes[key])) for key in ARRAY_KEYS}
    entries = []
    for index, context in enumerate(contexts):
        fit = model.fit(*context)
        shapes = {}
        for key, array in arrays.items():
            shape = fit[key].shape
            if any(n > maximum for n, maximum in zip(shape, maximum_shapes[key])):
                raise ValueError("Unexpected variable fit shape: " + key)
            view = array[(index, *(slice(0, n) for n in shape))]
            view[...] = fit[key]
            if not np.array_equal(view, fit[key]):
                raise ValueError("Cache write changed exact fit values")
            shapes[key] = list(shape)
        metadata = {k: v for k, v in fit.items() if k not in ARRAY_KEYS}
        if json.loads(json.dumps(metadata)) != metadata:
            raise ValueError("JSON cache metadata is not exact")
        entries.append({"key": list(context), "shapes": shapes, "metadata": metadata})
        if (index+1) % 100 == 0 or index+1 == len(contexts):
            progress = {"status": "preparing_exact_cache", "contexts": index+1,
                        "total": len(contexts), "seconds": round(time.monotonic()-started, 2)}
            write_json(temporary / "progress.json", progress)
            print(json.dumps(progress), flush=True)
    for array in arrays.values():
        array.flush()
    write_json(temporary / "contexts.json", entries)
    files = {path.name: {"bytes": path.stat().st_size, "sha256": sha256(path)}
             for path in [temporary / "contexts.json", *(temporary / (key + ".npy") for key in ARRAY_KEYS)]}
    manifest = {"version": VERSION, "model_sha256": model.model_sha256,
        "context_count": len(contexts), "array_keys": list(ARRAY_KEYS), "files": files,
        "source_code_hashes": contract["source_code_hashes"], "source_input_hashes": contract["source_input_hashes"],
        "runtime_versions": {"python": platform.python_version(), "numpy": np.__version__},
        "adapter_sha256": sha256(__file__), "seconds": round(time.monotonic()-started, 3),
        "parity": {"contexts_compared_to_original_fit": len(contexts), "comparison": "numpy.array_equal for every original array; lossless JSON metadata", "rng_change": False}}
    write_json(temporary / "manifest.json", manifest)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary.rename(destination)
    for filename in [*files, "manifest.json"]:
        (destination / filename).chmod(0o444)
    print(json.dumps({"status": "cache_ready", "contexts": len(contexts), "bytes": sum(f["bytes"] for f in files.values()),
                      "seconds": manifest["seconds"]}), flush=True)


def validate_records(data, cache_path, count=100):
    """Full receipts and compact projections agree at fixed independent indices."""
    data, contract, replay = load_frozen(data)
    from rich_name_birthplaces import FamilyBirthplaceSampler
    from rich_sampling import prepare_rich_sampler
    from population_store import project_row
    original = FamilyBirthplaceSampler.fit
    options = dict(seed=contract["seed"], root=replay, recipe=contract["recipe"],
                   name_model=contract["name_model"], migration_scenario=contract["migration_scenario"],
                   persist_joint_state=contract["persist_joint_state"])
    full = prepare_rich_sampler(**options)
    compact = prepare_rich_sampler(**options, compact_identity=True)
    cache = install(data, cache_path)
    indices = contract["biography_sample"]["indices"][:count]
    if not indices:
        raise ValueError("No fixed sample indices to verify")
    timings = {"original": 0., "cached_full": 0., "cached_compact": 0.}
    for number, index in enumerate(indices):
        FamilyBirthplaceSampler.fit = original
        start = time.monotonic()
        expected = full.sample_one(index)
        timings["original"] += time.monotonic()-start
        FamilyBirthplaceSampler.fit = cached_fit
        start = time.monotonic()
        actual = full.sample_one(index)
        timings["cached_full"] += time.monotonic()-start
        if actual != expected:
            raise ValueError("Cached full receipt differs at index " + str(index))
        start = time.monotonic()
        projected = project_row(compact.sample_one(index), {})
        timings["cached_compact"] += time.monotonic()-start
        if projected != project_row(expected, {}):
            raise ValueError("Cached compact projection differs at index " + str(index))
        if (number+1) % 10 == 0:
            print(json.dumps({"status": "validating_cache", "records": number+1, "total": len(indices)}), flush=True)
    warm = time.monotonic()
    for index in indices:
        compact.sample_one(index)
    timings["cached_compact_warm"] = time.monotonic()-warm
    result = {"status": "passed", "indices": indices, "records": len(indices),
              "full_receipts_equal": True, "compact_value_projections_equal": True,
              "cache_manifest_sha256": cache.manifest_sha256,
              "population_contract_sha256": contract["contract_sha256"],
              "timings_seconds": timings, "adapter_sha256": sha256(__file__)}
    write_json(cache_path / ("record-parity-" + contract["contract_sha256"] + ".json"), result)
    print(json.dumps(result), flush=True)
    return result


def run(data, cache_path, workers, shard_size, skip_summary=False):
    data, contract, _ = load_frozen(data)
    cache = install(data, cache_path)
    parity = json.loads((cache_path / ("record-parity-" + contract["contract_sha256"] + ".json")).read_text())
    if parity["status"] != "passed" or parity["cache_manifest_sha256"] != cache.manifest_sha256 or parity["population_contract_sha256"] != contract["contract_sha256"] or parity["adapter_sha256"] != sha256(__file__):
        raise ValueError("Exact record parity receipt missing or belongs to another population")
    os.environ["SWEDISH_PERSONAS_FIT_CACHE"] = json.dumps({"data": str(data), "cache": str(cache_path),
        "manifest_sha256": cache.manifest_sha256})
    import population_build
    options = argparse.Namespace(output=data, size=contract["population_size"], seed=contract["seed"],
        recipe=contract["recipe"], name_model=contract["name_model"], migration_scenario=contract["migration_scenario"],
        sample_count=contract["biography_sample"]["count"], sample_seed=contract["biography_sample"]["seed"],
        workers=workers, shard_size=shard_size, skip_summary=skip_summary)
    # Validate range boundaries before workers can overwrite differently sized shards.
    for path in (data / "shards").glob("*.json"):
        receipt = json.loads(path.read_text())
        if receipt["start"] % shard_size or receipt["stop"] != min(contract["population_size"], receipt["start"]+shard_size):
            raise ValueError("Existing shard boundaries differ from requested shard size")
    started = time.time()
    receipt_path = data / "execution" / (time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(started)) + "-exact-cache.json")
    receipt_path.parent.mkdir(exist_ok=True)
    receipt = {"status": "running", "started_unix": started, "pid": os.getpid(),
        "adapter": str(Path(__file__).resolve()), "adapter_sha256": sha256(__file__),
        "cache": str(cache_path), "cache_manifest_sha256": cache.manifest_sha256,
        "model_sha256": cache.manifest["model_sha256"], "population_contract_sha256": contract["contract_sha256"],
        "workers": workers, "shard_size": shard_size, "existing_shards": len(list((data / "shards").glob("*.json"))),
        "method": "Original frozen builder and sampler with exact read-only shared fit arrays; all per-index random streams unchanged."}
    write_json(receipt_path, receipt)
    try:
        population_build.build(options)
    except BaseException as error:
        write_json(receipt_path, {**receipt, "status": "interrupted_or_failed", "error": repr(error), "finished_unix": time.time()})
        raise
    write_json(receipt_path, {**receipt, "status": "complete", "finished_unix": time.time()})


# Spawn re-executes this module before importing the frozen worker initializer.
# It verifies the small manifest and model hash per worker; the parent verifies
# all large array digests once immediately before spawning.
if __name__ == "__mp_main__" and os.environ.get("SWEDISH_PERSONAS_FIT_CACHE"):
    _configuration = json.loads(os.environ["SWEDISH_PERSONAS_FIT_CACHE"])
    install(_configuration["data"], _configuration["cache"], verify=False,
            expected_manifest=_configuration["manifest_sha256"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "validate", "run"))
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--count", type=int, default=100)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--shard-size", type=int, default=10000)
    parser.add_argument("--skip-summary", action="store_true")
    args = parser.parse_args()
    data = args.data.resolve()
    cache = (args.cache or data / "exact-fit-cache").resolve()
    if args.command == "prepare":
        prepare(data, cache)
    elif args.command == "validate":
        validate_records(data, cache, args.count)
    else:
        if args.workers < 1 or args.shard_size < 1:
            parser.error("workers and shard-size must be positive")
        run(data, cache, args.workers, args.shard_size, args.skip_summary)


if __name__ == "__main__":
    main()
