"""Merge model-written texts into the structured release, for the same uuids.

Usage: python3 src/prose_merge.py PROSE.jsonl OUT.parquet [--data data/swedish_personas_100k.parquet]

Writes OUT.parquet plus the matching _seeds and _conditions tables, so that
src/metrics.py can score the result exactly like a full release.
"""

import argparse
import json
import hashlib
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]


def grounded_merge(records, data, out):
    """Complete-cohort merge with evidence retained; never discard failed people."""
    from grounded_prose import FIELDS, digest, validate_dossier, validate_assessment, assessment_issues, derived_lists, language_issues
    source = data.with_name(data.stem + "_grounded_seeds.jsonl")
    seeds = [json.loads(line) for line in source.read_text(encoding="utf-8").splitlines() if line.strip()]
    ids = [r["uuid"] for r in records]
    expected = {s["uuid"] for s in seeds}
    if len(ids) != len(set(ids)) or set(ids) != expected:
        raise ValueError("Grounded merge requires exactly the complete source cohort; missing, duplicate or foreign records")
    by_id = {r["uuid"]: r for r in records}
    table = pq.read_table(data)
    if set(table.column("uuid").to_pylist()) != expected or table.num_rows != len(expected):
        raise ValueError("Structured table differs from its grounded evidence cohort")
    seed_lookup = {s["uuid"]: s for s in seeds}
    writable = set(FIELDS) | {"skills_and_expertise_list", "hobbies_and_interests_list"}
    for structured in table.to_pylist():
        seed = seed_lookup[structured["uuid"]]
        for key in set(table.schema.names) - writable:
            if structured[key] != seed.get(key):
                raise ValueError("Structured source differs from factual ledger: " + key)
    condition_table = pq.read_table(data.with_name(data.stem + "_conditions.parquet"))
    if condition_table.num_rows:
        raise ValueError("Grounded health observations belong in the ledger; unexpected diagnosis companion rows")
    seed_table = pq.read_table(data.with_name(data.stem + "_seeds.parquet"))
    if seed_table.num_rows != len(seeds) or {r["uuid"] for r in seed_table.to_pylist()} != expected:
        raise ValueError("Seed companion identities differ from factual ledger")
    for item in seed_table.to_pylist():
        if any(item[key] != seed_lookup[item["uuid"]].get(key) for key in seed_table.schema.names):
            raise ValueError("Seed companion differs from factual ledger")
    for seed in seeds:
        validate_dossier(seed)
        row = by_id[seed["uuid"]]
        evidence = row.get("grounded", {})
        if "failed" in row or evidence.get("status") != "model_review_passed":
            raise ValueError("Grounded merge refuses failed or unreviewed output")
        if evidence.get("input_dossier") != seed["grounded_dossier"] or row.get("input_sha256") != digest(seed):
            raise ValueError("Grounded output does not match the sampled input")
        for key, values in derived_lists(seed).items():
            if row.get(key) != values:
                raise ValueError("Auxiliary list differs from explicit source labels: " + key)
        texts = {f: row.get(f) for f in FIELDS}
        if any(not isinstance(v, str) for v in texts.values()):
            raise ValueError("All eleven prose fields must be strings")
        if language_issues(seed, texts):
            raise ValueError("Grounded output fails deterministic Swedish language checks")
        if evidence.get("output_sha256") != digest(texts) or evidence.get("semantic_assessment_output_sha256") != digest(texts):
            raise ValueError("Grounded text changed after assessment")
        for field, state in seed["grounded_dossier"]["field_states"].items():
            if (state == "known") != bool(texts[field].strip()):
                raise ValueError("Field state differs from text coverage")
        assessment = evidence.get("semantic_assessment")
        if validate_assessment(seed, texts, assessment) or assessment_issues(assessment):
            raise ValueError("Grounded output lacks a valid passing semantic receipt")
    sidecars = [out.with_name(out.stem + suffix) for suffix in ("_seeds.parquet", "_conditions.parquet", "_grounded_seeds.jsonl", "_grounded_prose.jsonl", "_provenance.json")]
    if out.exists() or any(p.exists() for p in sidecars):
        raise ValueError("Refusing to overwrite an existing grounded delivery")
    rows = table.to_pylist()
    for row in rows:
        prose = by_id[row["uuid"]]
        for key in set(table.schema.names) - writable - {"uuid"}:
            if key in prose and prose[key] != row[key]:
                raise ValueError("Prose cannot overwrite structured attribute: " + key)
        row.update({k: prose[k] for k in FIELDS})
        row.update({k: str(v) for k, v in derived_lists(seed_lookup[row["uuid"]]).items()})
    out.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pylist(rows, schema=table.schema), out)
    for suffix in ("_seeds", "_conditions"):
        side = pq.read_table(data.with_name(data.stem + suffix + ".parquet"))
        pq.write_table(side, out.with_name(out.stem + suffix + ".parquet"))
    out.with_name(out.stem + "_grounded_seeds.jsonl").write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
    output_prose = out.with_name(out.stem + "_grounded_prose.jsonl")
    output_prose.write_text("".join(json.dumps(by_id[s["uuid"]], ensure_ascii=False) + "\n" for s in seeds), encoding="utf-8")
    manifest = {"mode": "grounded", "rows": len(rows), "source_input_sha256": digest(seeds),
                "prose_sha256": hashlib.sha256(output_prose.read_bytes()).hexdigest(),
                "parquet_sha256": hashlib.sha256(out.read_bytes()).hexdigest(),
                "dropped_records": 0, "population_release_approved": False,
                "note": "Model writing review passed; statistical source limits and human review remain separate."}
    out.with_name(out.stem + "_provenance.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"{len(rows)} grounded personas, zero dropped records -> {out}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("prose")
    ap.add_argument("out")
    ap.add_argument("--data", default=str(ROOT / "data/swedish_personas_100k.parquet"))
    ap.add_argument("--rich-run", type=Path, help="Export the complete, receipt-checked rich run owning PROSE.jsonl")
    ap.add_argument("--allow-development", action="store_true", help="Explicitly label rich output as unaccepted development data")
    ap.add_argument("--acceptance", type=Path, help="Hash-bound rich cohort audit acceptance record")
    ap.add_argument("--work", type=Path, help="Complete rich work-profile records")
    ap.add_argument("--catalogue", type=Path, help="Existing v3 task catalogue for rich export")
    args = ap.parse_args()
    if args.rich_run:
        if Path(args.prose).resolve() != (args.rich_run / "profiles.jsonl").resolve():
            ap.error("PROSE must be the rich run's complete profiles.jsonl")
        from rich_export import DEFAULT_CATALOGUE, export_run
        result = export_run(args.rich_run, args.out, allow_development=args.allow_development,
                            acceptance=args.acceptance, work_path=args.work,
                            catalogue_path=args.catalogue or DEFAULT_CATALOGUE)
        print(f"{result['rows']} rich personas, zero dropped records, {result['export_status']} -> {args.out}")
        return
    if args.allow_development or args.acceptance or args.work or args.catalogue:
        ap.error("Rich export options require --rich-run")
    records = [json.loads(line) for line in Path(args.prose).read_text(encoding="utf-8").splitlines() if line.strip()]
    if any("selected_components" in r or "registry_sha256" in r for r in records):
        ap.error("Rich profiles require --rich-run; they cannot use the legacy filtering merge")
    data, out = Path(args.data), Path(args.out)
    if data.with_name(data.stem + "_grounded_seeds.jsonl").exists() or any("grounded" in r for r in records):
        grounded_merge(records, data, out)
        return
    prose = {}
    for row in records:
        if "failed" not in row:
            prose[row["uuid"]] = row
    data, out = Path(args.data), Path(args.out)
    table = pq.read_table(data)
    rows = [r for r in table.to_pylist() if r["uuid"] in prose]
    for r in rows:
        # list columns are stored as Python-literal strings, as in Nemotron-Personas
        r.update({k: str(v) if isinstance(v, list) else v for k, v in prose[r["uuid"]].items() if k in table.schema.names})
    out.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pylist(rows, schema=table.schema), out)
    for suffix in ("_seeds", "_conditions"):
        side = pq.read_table(data.with_name(data.stem + suffix + ".parquet"))
        keep = pa.array([u in prose for u in side.column("uuid").to_pylist()])
        pq.write_table(side.filter(keep), out.with_name(out.stem + suffix + ".parquet"))
    print(f"{len(rows)} personas -> {out}")


if __name__ == "__main__":
    main()
