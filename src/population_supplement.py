"""Expose statistical outcomes formerly present only in grounded receipts.

Original rich shards remain immutable. A versioned expanded projection keeps
every original value and adds the source-register unknown codes, employee false
outcomes, and the selected FHM health indicator/outcome. Only the original,
independent base RNG streams are replayed; no names or rich values are redrawn.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import shutil
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from population_store import PopulationStore, canonical, flatten_value, merge_catalog

VERSION = "grounded-outcome-projection-v1"
DEFINITIONS = (
    ("education", "grounded_education_code", "Registrerad utbildningskod", "education", "categorical", ["scb_education_2025"]),
    ("employee_register_member", "grounded_employee_register_member", "Ingår i anställningsregistret", "work", "boolean", ["scb_occupation_2024", "scb_education_denominator_2024"]),
    ("occupation", "grounded_occupation_register_code", "Registrerad yrkeskod", "work", "categorical", ["scb_occupation_2024"]),
    ("industry", "grounded_industry_register_code", "Registrerad näringsgrenskod", "work", "categorical", ["scb_industry_2024"]),
    ("health_self_report", "grounded_health_self_report", "Vald självrapporterad hälsoindikator", "health", "json", []),
)
NOTES = [
    "Original grounded-population draw exposed from its receipt, without new randomness.",
    "US education, 0002 occupation and 00 industry are source unknown codes; they are not outside-scope nulls.",
    "Employee-register false does not imply unemployment, retirement, study or non-employment.",
    "The selected FHM self-report is one observed indicator. Other conditions remain unobserved; no diagnosis, severity or treatment is inferred.",
]
SCOPES = {
    "education": {"minimum_age": 16, "description": "2025 county × exact age (95+ pooled) × registered-sex source cells; US is a known source unknown code."},
    "employee_register_member": {"description": "2024 occupation-register count divided by same-year population within the available age-band × registered-sex × education cell, transported to the 2025 draw."},
    "occupation": {"description": "Assigned employee-register members with a source occupation cell; 0002 denotes the recorded unknown occupation category."},
    "industry": {"description": "Assigned employee-register members with an available occupation × age-band × registered-sex industry cell; 00 is a source unknown code."},
    "health_self_report": {"description": "One uniformly selected available FHM indicator in the person's source age-band × registered-sex cell; other indicators are unobserved."},
}
_SAMPLER = _MANIFEST = _DATA = None


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024*1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_json(path, value):
    path = Path(path)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    temporary.replace(path)


def project_dossier(row, catalog=None):
    """Project meaningful receipt outcomes from an ordinary full sampled row."""
    catalog = {} if catalog is None else catalog
    output = {}
    by_id = {a["attribute"]: a for a in row["base"]["grounded_dossier"]["assignments"]}
    for attribute, ident, label, domain, kind, sources in DEFINITIONS:
        assignment = by_id.get(attribute)
        value = assignment["value"] if assignment else None
        if attribute == "health_self_report" and assignment:
            value = {"indicator": assignment["indicator"], "outcome": assignment["value"],
                     "source_id": assignment["source_ids"][0]}
        identifier = "component." + ident
        relevant_notes = [NOTES[0], NOTES[3] if attribute == "health_self_report" else NOTES[2] if attribute == "employee_register_member" else NOTES[1]]
        metadata = {"domain": domain, "unit": "person", "source_ids": sources or (assignment or {}).get("source_ids", []),
                    "notes": relevant_notes, "eligible_population": SCOPES[attribute],
                    "narrative_policy": "Keep the source meaning and availability. Do not infer unobserved conditions or broader employment status."}
        if attribute != "health_self_report":
            metadata["reference_period"] = "2025" if attribute == "education" else "2024 source transported to the 2025 population"
        before = list(catalog.get(identifier, {}).get("source_ids", []))
        flatten_value(identifier, value, label, metadata, output, catalog)
        catalog[identifier]["type"] = kind
        catalog[identifier]["source_ids"] = list(dict.fromkeys(before + metadata["source_ids"]))
        if kind == "json":
            for child, child_type in (("indicator", "categorical"), ("outcome", "boolean"), ("source_id", "categorical")):
                child_id = identifier + "." + child
                if child_id not in output:
                    flatten_value(child_id, None, label + " · " + child,
                                  {**metadata, "parent": identifier}, output, catalog)
                catalog[child_id]["type"] = child_type
                catalog[child_id]["source_ids"] = list(catalog[identifier]["source_ids"])
                catalog[child_id]["label"] = label + " · " + {"indicator": "indikator", "outcome": "utfall", "source_id": "källa"}[child]
        reason = "assigned" if assignment else "outside available source scope"
        if not assignment and attribute == "occupation":
            member = by_id.get("employee_register_member")
            reason = "not assigned to employee-register membership" if member else "employee-register membership unavailable"
        elif not assignment and attribute == "industry":
            reason = "occupation or industry source unavailable"
        output["availability." + ident] = reason
        output["origin." + ident] = "empirical_assignment" if assignment else None
    return output


def sample_dossier(sampler, seed, index, base):
    """Replay exactly the base methods/branches that hold otherwise hidden values."""
    from grounded_population import work_band, health_band
    age, sex, county = int(base["age"]), base["registered_sex_code"], base["county_code"]
    stream = lambda module: random.Random(f"grounded-population-v1:{seed}:{index}:{module}")
    assignments = []

    def assign(attribute, value, sources, **details):
        assignments.append({"attribute": attribute, "value": value, "source_ids": sources, **details})

    education_code = None
    education = sampler.education.get((county, "95+" if age >= 95 else str(age), sex)) if age >= 16 else None
    if education is not None:
        row, _ = education.sample(stream("education"))
        education_code = row["UtbildningsNiva"]
        assign("education", education_code, ["scb_education_2025"])
    cell = (work_band(age), sex, education_code)
    if cell in sampler.occupation:
        occupied = sampler.occupation[cell]
        member = stream("employee").random() < occupied.total/sampler.employee_denominators[cell]
        assign("employee_register_member", member, ["scb_occupation_2024", "scb_education_denominator_2024"])
        if member:
            occupation, _ = occupied.sample(stream("occupation"))
            code = occupation["Yrke2012"]
            assign("occupation", code, ["scb_occupation_2024"])
            industry = sampler.industry.get((code, cell[0], sex)) if code != "0002" else None
            if industry is not None:
                row, _ = industry.sample(stream("industry"))
                assign("industry", row["SNI2007"], ["scb_industry_2024"])
    health = sampler.health.get((health_band(age), sex), [])
    if health:
        selected = stream("health_indicator").choice(health)
        positive = stream("health_outcome").random() < selected["percent"]/100
        assign("health_self_report", positive, [selected["source_id"]], indicator=selected["condition"])
    return {"base": {"grounded_dossier": {"assignments": assignments}}}


def initialize_worker(data, manifest):
    global _SAMPLER, _MANIFEST, _DATA
    _DATA, _MANIFEST = Path(data), manifest
    replay = (_DATA / "replay").resolve()
    sys.path.insert(0, str(replay / "src"))
    from grounded_population import PopulationSampler
    if not Path(sys.modules["grounded_population"].__file__).resolve().is_relative_to(replay):
        raise ValueError("Supplement must replay the frozen base implementation")
    _SAMPLER = PopulationSampler(replay)


def expand_shard(filename):
    import pyarrow as pa
    import pyarrow.parquet as pq
    started = time.monotonic()
    source = _DATA / "shards" / filename
    source_receipt = json.loads(source.with_suffix(".json").read_text())
    if source_receipt["contract_sha256"] != _MANIFEST["contract_sha256"] or sha256(source) != source_receipt["sha256"]:
        raise ValueError("Original shard failed contract/digest verification")
    destination = _DATA / "supplement" / "shards" / filename
    receipt_path = destination.with_suffix(".json")
    if destination.exists() and receipt_path.exists():
        old = json.loads(receipt_path.read_text())
        if old["source_sha256"] != source_receipt["sha256"] or old["implementation_sha256"] != sha256(__file__) or old["sha256"] != sha256(destination):
            raise ValueError("Expanded shard does not match the same implementation/source")
        return old
    table = pq.read_table(source)
    catalog, projections = {}, []
    for row in table.select(["index", "base.age", "base.registered_sex_code", "base.county_code"]).to_pylist():
        base = {key[5:]: value for key, value in row.items() if key.startswith("base.")}
        dossier = sample_dossier(_SAMPLER, _MANIFEST["seed"], row["index"], base)
        projections.append(project_dossier(dossier, catalog))
    names = sorted(set().union(*(row.keys() for row in projections)))
    if set(names) & set(table.column_names):
        raise ValueError("Supplement would overwrite an existing statistical value")
    expanded = table
    for name in names:
        expanded = expanded.append_column(name, pa.array([row.get(name) for row in projections], type=pa.string()))
    temporary = destination.with_suffix(".parquet.tmp")
    pq.write_table(expanded, temporary, compression="zstd", compression_level=3, use_dictionary=True,
                   row_group_size=10000, write_statistics=True)
    # Check persisted original columns, including ordering, before committing.
    if not pq.read_table(temporary, columns=table.column_names).equals(table):
        raise ValueError("Expanded file changed an original statistical column")
    temporary.replace(destination)
    receipt = {"version": VERSION, "start": source_receipt["start"], "stop": source_receipt["stop"],
        "rows": table.num_rows, "source_sha256": source_receipt["sha256"], "sha256": sha256(destination),
        "population_contract_sha256": _MANIFEST["contract_sha256"], "implementation_sha256": sha256(__file__),
        "base_columns_exact_readback": True, "added_columns": names, "properties": catalog,
        "seconds": round(time.monotonic()-started, 3)}
    write_json(receipt_path, receipt)
    return receipt


def build(data, workers=6, skip_summary=False):
    data = Path(data).resolve()
    implementation = data / "supplement" / "implementation"
    frozen_script = implementation / "population_supplement.py"
    if Path(__file__).resolve() != frozen_script:
        receipt_path = implementation / "manifest.json"
        if receipt_path.exists():
            receipt = json.loads(receipt_path.read_text())
            for name, expected in receipt.items():
                if sha256(implementation / name) != expected:
                    raise ValueError("Supplement implementation snapshot changed")
        else:
            implementation.mkdir(parents=True, exist_ok=True)
            paths = [Path(__file__), Path(sys.modules["population_store"].__file__)]
            receipt = {path.name: sha256(path) for path in paths}
            for path in paths:
                shutil.copyfile(path, implementation / path.name)
            write_json(receipt_path, receipt)
        os.execv(sys.executable, [sys.executable, str(frozen_script), *sys.argv[1:]])
    manifest = json.loads((data / "manifest.json").read_text())
    progress = json.loads((data / "progress.json").read_text())
    if progress.get("status") != "complete" or not (data / "identity.sqlite").exists():
        raise ValueError("Wait for the original builder to finish indexing and aggregation before supplementing")
    original = sorted((data / "shards").glob("*.json"))
    position = 0
    for path in original:
        receipt = json.loads(path.read_text())
        if receipt["start"] != position:
            raise ValueError("Original population is incomplete or overlapping")
        position = receipt["stop"]
    if position != manifest["population_size"]:
        raise ValueError("Complete the original population before expanding its projection")
    for relative, expected in {**manifest["source_code_hashes"], **manifest["source_input_hashes"]}.items():
        if sha256(data / "replay" / relative) != expected:
            raise ValueError("Frozen replay input changed: " + relative)
    directory = data / "supplement"
    (directory / "shards").mkdir(parents=True, exist_ok=True)
    started, count, catalog = time.monotonic(), 0, {}
    with ProcessPoolExecutor(max_workers=workers, initializer=initialize_worker,
                             initargs=(str(data), manifest)) as pool:
        futures = [pool.submit(expand_shard, path.with_suffix(".parquet").name) for path in original]
        for future in as_completed(futures):
            receipt = future.result()
            count += receipt["rows"]
            merge_catalog(catalog, receipt["properties"])
            status = {"status": "expanding", "rows": count, "population_size": manifest["population_size"],
                      "seconds": round(time.monotonic()-started, 3)}
            write_json(directory / "progress.json", status)
            print(canonical(status), flush=True)
    write_json(directory / "properties.json", catalog)
    complete = {"version": VERSION, "status": "complete", "rows": count,
        "population_contract_sha256": manifest["contract_sha256"], "implementation_sha256": sha256(__file__),
        "implementation_hashes": json.loads((implementation / "manifest.json").read_text()),
        "source_code_hashes": manifest["source_code_hashes"], "source_input_hashes": manifest["source_input_hashes"],
        "original_shards_preserved": True, "original_columns_exact_readback": True,
        "method": "Original independent education/employee/occupation/industry/health streams, with frozen source cells and stored demographic context; no new model draws or name generation.",
        "notes": NOTES, "seconds": round(time.monotonic()-started, 3)}
    write_json(directory / "manifest.json", complete)
    if not skip_summary:
        summary = data / "summary.json"
        if summary.exists() and not (data / "summary.base.json").exists():
            (data / "summary.base.json").write_bytes(summary.read_bytes())
        store = PopulationStore(data)
        aggregates = {p["id"]: store.distribution(p["id"]) for p in store.properties() if p.get("role") != "identifier"}
        write_json(summary, {"population_size": count, "properties": aggregates, "projection_version": VERSION})
        store.close()
    write_json(directory / "progress.json", complete)
    print(canonical({key: complete[key] for key in ("version", "status", "rows", "seconds", "population_contract_sha256")}), flush=True)
    return complete


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--skip-summary", action="store_true", help="Fixture/benchmark only")
    options = parser.parse_args()
    if options.workers < 1:
        parser.error("workers must be positive")
    build(options.data, options.workers, options.skip_summary)
