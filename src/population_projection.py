"""Publish an assigned-field projection without redrawing or editing a population.

The original dataset is read-only historical evidence. Every retained Parquet
column is compared with its source after writing; publication is atomic.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import shutil

from population_store import PopulationStore


def read(path):
    return json.loads(Path(path).read_text())


def write(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


def file_hash(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for data in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(data)
    return digest.hexdigest()


def current_directory(population):
    population = Path(population)
    current = population / "current"
    if not current.exists():
        return population
    acceptance = read(current / "projection-acceptance.json")
    if (acceptance.get("status") != "passed" or
            acceptance.get("parent_contract_sha256") != read(population / "manifest.json")["contract_sha256"]):
        raise ValueError("Current projection is incomplete or belongs to another population")
    return current


def project(source, target, workers=2):
    import pyarrow.parquet as pq
    source, target = Path(source).resolve(), Path(target).resolve()
    if target.exists() or source == target or source.is_relative_to(target):
        raise ValueError("Projection requires a new destination outside its source ancestors")
    stage = target.with_name(target.name + ".building")
    if stage.exists():
        raise ValueError("An unfinished projection exists; inspect it before retrying")
    store = PopulationStore(source)
    try:
        summary = store.summary()
        expected = store.manifest["population_size"]
        if store.metadata()["status"] != "complete" or summary["population_size"] != expected:
            raise ValueError("A complete source population and exact summary are required")
        catalog = {key: value for key, value in store.catalog.items()
                   if value.get("role") == "identifier" or summary["properties"][key]["assigned"] > 0}
        roots = {key.split(".")[1] for key in catalog if key.startswith("component.")}
        columns = set(catalog) | {"index", "uuid", "name", "search_name", "search_last"}
        columns |= {prefix + root for root in roots for prefix in ("availability.", "origin.")}
        shard_paths = sorted(store.shard_directory.glob("*.parquet"))
        manifest = dict(store.manifest)
        manifest["foundation_outcomes_complete"] = store.metadata()["foundation_outcomes_complete"]
    finally:
        store.close()
    stage.mkdir(parents=True)
    (stage / "shards").mkdir()

    def convert(path):
        original = pq.read_table(path)
        for name in set(original.column_names) - columns:
            if name.startswith(("base.", "component.")) and original[name].null_count != original.num_rows:
                raise ValueError("Summary would discard an assigned value: " + name)
        kept = original.select([name for name in original.column_names if name in columns])
        destination = stage / "shards" / path.name
        pq.write_table(kept, destination, compression="zstd", compression_level=3,
                       use_dictionary=True, row_group_size=10000)
        if not kept.equals(pq.read_table(destination), check_metadata=True):
            raise ValueError("Projection changed a retained value: " + path.name)
        return {"file": path.name, "rows": kept.num_rows,
                "source_sha256": file_hash(path), "sha256": file_hash(destination),
                "retained_columns": kept.column_names}

    with ThreadPoolExecutor(max_workers=workers) as executor:
        receipts = []
        for receipt in executor.map(convert, shard_paths):
            receipts.append(receipt)
            if len(receipts) % 100 == 0:
                print(json.dumps({"shards_verified": len(receipts), "of": len(shard_paths)}), flush=True)
    if sum(item["rows"] for item in receipts) != expected:
        raise ValueError("Projection row count changed")

    def clean_registry(item):
        if isinstance(item, list):
            return [clean_registry(child) for child in item]
        if not isinstance(item, dict):
            return item
        result = {}
        for key, value in item.items():
            if key in {"gaps", "earlier_gap_disposition"}:
                continue
            if key == "components" and isinstance(value, list) and all(isinstance(c, dict) for c in value):
                value = [c for c in value if c.get("enabled", True) and c["id"] in roots]
            result[key] = clean_registry(value)
        return result

    for descriptor in catalog.values():
        descriptor.pop("never_assigned_in_shard", None)
    summary["properties"] = {key: value for key, value in summary["properties"].items() if key in catalog}
    write(stage / "properties.json", catalog)
    write(stage / "summary.json", summary)
    write(stage / "registry.json", clean_registry(read(source / "registry.json")))
    # Index and trace receipts are immutable evidence. Link large unchanged files;
    # biographies get a current base projection, preserving all authored text.
    for name in ("identity.sqlite", "biography-sample.json"):
        if (source / name).exists():
            os.link(source / name, stage / name)
    if (source / "biography-traces").exists():
        shutil.copytree(source / "biography-traces", stage / "biography-traces", copy_function=os.link)
    bios = read(source / "biographies.json") if (source / "biographies.json").exists() else None
    if bios:
        for bio in bios["items"]:
            bio["base"] = {key: value for key, value in bio["base"].items() if "base." + key in catalog}
        write(stage / "biographies.json", bios)
    manifest["projection"] = {"version": "assigned-fields-1", "parent_contract_sha256": manifest["contract_sha256"],
                              "retained_properties": len(summary["properties"]), "catalog_entries": len(catalog),
                              "method": "Column projection only; every retained value verified against the original draw."}
    write(stage / "manifest.json", manifest)
    acceptance = {"status": "passed", "parent_contract_sha256": manifest["contract_sha256"],
                  "population_size": expected, "catalog_entries": len(catalog),
                  "statistical_properties": len(summary["properties"]),
                  "removed_catalog_entries": len(read(source / "summary.json")["properties"]) - len(summary["properties"]),
                  "all_retained_values_equal": True, "shards": receipts,
                  "biographies": len(bios["items"]) if bios else 0,
                  "biography_texts_unchanged": bios is None or all(
                      before["texts"] == after["texts"] for before, after in zip(read(source / "biographies.json")["items"], bios["items"]))}
    write(stage / "projection-acceptance.json", acceptance)
    stage.rename(target)
    return {key: value for key, value in acceptance.items() if key != "shards"}


def refresh_bundle(directory, frontend):
    frontend = Path(frontend)
    bundle = read(frontend / "report-data.json")
    store = PopulationStore(directory)
    try:
        bundle.update(metadata=store.metadata(), properties=store.properties(), summary=store.summary(),
                      biographies=read(Path(directory) / "biographies.json"))
        write(frontend / "report-data.json", bundle)
    finally:
        store.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--frontend", type=Path)
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    result = project(args.data, args.output, args.workers)
    if args.frontend:
        refresh_bundle(args.output, args.frontend)
    print(json.dumps(result, indent=2))
