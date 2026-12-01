"""Release checks for generated data and its SCB source margins."""

import csv
import argparse
import ast
import hashlib
import json
from collections import Counter
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]


def normalized_counts(items, key, weight):
    counts = Counter()
    for item in items:
        counts[key(item)] += weight(item)
    total = sum(counts.values())
    return {key: count / total for key, count in counts.items()}


def total_variation(a, b):
    return sum(abs(a.get(key, 0) - b.get(key, 0)) for key in a.keys() | b.keys()) / 2


def validate_health(rows, conditions_path):
    """Observed condition counts must match the source rates implied by each persona's age and sex."""
    from generate import FOHM_BANDS, SOS_ADULT_EXCLUDED, SOS_NAMES, load_health
    sos, fohm = load_health()
    observed = Counter((r["source"], r["code"]) for r in pq.read_table(conditions_path).to_pylist())
    expected = Counter()
    for row in rows:
        age, sex = row["age"], row["sex"]
        for code, table in sos.items():
            if code in SOS_NAMES and not (age >= 16 and code in SOS_ADULT_EXCLUDED):
                expected[("socialstyrelsen", code)] += table.get((min(85, age // 5 * 5), sex), 0.0)
        if age >= 16:
            band = next(name for name, lo, hi in FOHM_BANDS if lo <= age <= hi)
            for condition, table in fohm.items():
                expected[("folkhalsomyndigheten", condition)] += table.get((band, sex), 0.0)
    checked = 0
    for key, exp in expected.items():
        if exp >= 200:
            assert abs(observed[key] - exp) / exp < 0.12, f"{key}: observed {observed[key]} vs expected {exp:.0f}"
            checked += 1
    assert not any(r["sex"] == "Kvinna" and "prostat" in r["healthcare_persona"] for r in rows), "prostate condition assigned to women"
    assert all(r["age"] >= 16 or "depression" not in r["healthcare_persona"] for r in rows), "adult-only condition for a child"
    print(f"health: {checked} conditions match source rates")


def validate_structure(rows):
    """The v2 structured columns must reproduce the national margins of their SCB source tables."""
    from structure import BACKGROUND, EDUCATION, read

    def source(table, key, keep=lambda r: True):
        return normalized_counts([r for r in read(table) if keep(r)], key, lambda r: float(r["count"]))

    skip = ("Sverige", "okänt födelseland", "övriga födelseländer")
    checks = {
        "background": (source("background_by_county_age_sex_2025", lambda r: BACKGROUND[r["UtlBakgrund"]]),
                       normalized_counts(rows, lambda r: r["background"], lambda r: 1), .01),
        "country of birth (foreign-born)": (
            source("birth_country_by_county_2025", lambda r: r["Fodelseregion_text"].strip(),
                   lambda r: r["Fodelseregion"] != "TOTfod" and r["Fodelseregion_text"].strip() not in skip),
            normalized_counts([r for r in rows if r["country_of_birth"] != "Sverige"], lambda r: r["country_of_birth"], lambda r: 1), .05),
        "education (16+)": (source("education_by_county_age_sex_2025", lambda r: EDUCATION[r["UtbildningsNiva"]]),
                            normalized_counts([r for r in rows if r["age"] >= 16], lambda r: r["education_level"], lambda r: 1), .02),
        "occupation major group (employees)": (
            source("occupation3_by_county_age_sex_2024", lambda r: r["Yrke2012"][0], lambda r: r["Yrke2012"] != "0002"),
            normalized_counts([r for r in rows if r["employment_status"] == "anställd"], lambda r: r["occupation_code"][0], lambda r: 1), .04),
    }
    for name, (target, observed, ceiling) in checks.items():
        distance = total_variation(target, observed)
        assert distance < ceiling, f"{name} differs from SCB: TV={distance:.3f}"
        print(f"{name}: total variation {distance:.4f}")
    licensed = [r for r in rows if r["occupation_code"][:2] in ("22", "23")]
    assert all(r["education_level"].startswith(("eftergymnasial", "forskar")) for r in licensed), "licensed profession without post-secondary education"
    assert all((r["country_of_birth"] != "Sverige") == (r["background"] == "utrikes född") for r in rows), "background and country of birth disagree"
    assert all((r["occupation"] == "not_in_workforce") == (r["employment_status"] not in ("anställd", "egenföretagare")) for r in rows)


def validate_grounded(path):
    """Verify actual nullable outputs and replay their recorded source draws.

    This is artifact/source-replay validation, not a representative-population
    certificate or a native-Swedish review. It never invokes legacy health or
    occupation defaults. Historic cohorts require their own recorded code.
    """
    from metrics import load_grounded
    from grounded_population import PopulationSampler
    from grounded_prose import FIELDS, LIST_FIELDS, digest, derived_lists, language_issues, validate_assessment, assessment_issues
    from grounded_ulf import enrich_population, CACHE
    path = Path(path)
    rows, seeds = load_grounded(path)
    lookup = {s["uuid"]: s for s in seeds}
    sampler = PopulationSampler()
    ulf_code = hashlib.sha256((ROOT / "src/grounded_ulf.py").read_bytes()).hexdigest()
    ulf_manifest = hashlib.sha256((CACHE / "manifest.json").read_bytes()).hexdigest()
    # Chunk the replay so release-size validation does not duplicate the entire
    # source ledger in memory. Each module's original seed/index is preserved.
    for start in range(0, len(seeds), 256):
        chunk = seeds[start:start + 256]
        recreated, extensions = {}, {}
        for seed in chunk:
            sampling = seed["grounded_dossier"].get("sampling", {})
            if (sampling.get("algorithm") != "grounded-population-v1"
                or sampling.get("code_sha256") != sampler.code_sha256
                or sampling.get("source_manifest_sha256") != sampler.manifest_sha256):
                raise ValueError("Grounded source replay requires the recorded sampler code and source manifest version")
            if type(sampling.get("seed")) is not int or type(sampling.get("index")) is not int or sampling["index"] < 0:
                raise ValueError("Invalid recorded sampling seed/index")
            rebuilt = sampler.sample_one(sampling["seed"], sampling["index"])
            recreated[seed["uuid"]] = rebuilt
            extra = sampling.get("extensions", {})
            if set(extra) - {"ulf"}:
                raise ValueError("Unsupported sampling extension; use its recorded validator")
            if "ulf" in extra:
                extension = extra["ulf"]
                if (extension.get("algorithm") != "ulf-sparse-observations-v1"
                    or extension.get("code_sha256") != ulf_code or extension.get("manifest_sha256") != ulf_manifest
                    or type(extension.get("seed")) is not int):
                    raise ValueError("ULF source replay requires the recorded extension code, manifest and seed")
                extensions.setdefault(extension["seed"], []).append(rebuilt)
        for extension_seed, group in extensions.items():
            enrich_population(group, extension_seed)
        if any(digest(recreated[seed["uuid"]]) != digest(seed) for seed in chunk):
            raise ValueError("Grounded seed differs from an exact replay of its source draws")
    expected_ids = set(lookup)
    for suffix in ("_seeds", "_conditions"):
        companion = pq.read_table(path.with_name(path.stem + suffix + ".parquet")).to_pylist()
        if suffix == "_conditions":
            if companion:
                raise ValueError("Grounded health self-reports must stay in the ledger, not a diagnosis companion")
        elif len(companion) != len(seeds) or {r["uuid"] for r in companion} != expected_ids or any(
            any(value != lookup[item["uuid"]].get(key) for key, value in item.items()) for item in companion):
            raise ValueError("Grounded seed companion differs from its evidence ledger")
    prose_path = path.with_name(path.stem + "_grounded_prose.jsonl")
    if prose_path.exists():
        prose = [json.loads(line) for line in prose_path.read_text().splitlines() if line.strip()]
        if len(prose) != len(rows) or {r["uuid"] for r in prose} != expected_ids:
            raise ValueError("Grounded prose receipt cohort is incomplete or duplicated")
        prose_lookup = {r["uuid"]: r for r in prose}
        for row in rows:
            seed, receipt = lookup[row["uuid"]], prose_lookup[row["uuid"]]
            evidence = receipt.get("grounded", {})
            texts = {field: row[field] for field in FIELDS}
            if "failed" in receipt or evidence.get("status") != "model_review_passed":
                raise ValueError("Grounded delivery has failed or unreviewed prose")
            if receipt.get("input_sha256") != digest(seed) or evidence.get("input_dossier") != seed["grounded_dossier"]:
                raise ValueError("Grounded prose receipt does not bind the sampled input")
            if any(receipt.get(field) != value for field, value in texts.items()) or any(
                evidence.get(key) != digest(texts) for key in ("output_sha256", "semantic_assessment_output_sha256")):
                raise ValueError("Grounded text differs from its assessed receipt")
            for field, state in seed["grounded_dossier"]["field_states"].items():
                if (state == "known") != bool(texts[field].strip()):
                    raise ValueError("Grounded field state differs from delivered text")
            if language_issues(seed, texts):
                raise ValueError("Grounded delivered text fails the current deterministic language checks")
            for key, values in derived_lists(seed).items():
                try:
                    delivered_values = ast.literal_eval(row[key])
                except (ValueError, TypeError, SyntaxError):
                    raise ValueError("Grounded auxiliary list is not a valid literal list: " + key) from None
                if receipt.get(key) != values or delivered_values != values:
                    raise ValueError("Grounded auxiliary list differs from its sourced labels")
            assessment = evidence.get("semantic_assessment")
            if validate_assessment(seed, texts, assessment) or assessment_issues(assessment):
                raise ValueError("Grounded semantic receipt is invalid or has unresolved issues")
        provenance = json.loads(path.with_name(path.stem + "_provenance.json").read_text())
        if (provenance.get("rows") != len(rows) or provenance.get("dropped_records") != 0
            or provenance.get("source_input_sha256") != digest(seeds)
            or provenance.get("prose_sha256") != hashlib.sha256(prose_path.read_bytes()).hexdigest()
            or provenance.get("parquet_sha256") != hashlib.sha256(path.read_bytes()).hexdigest()):
            raise ValueError("Grounded delivery manifest differs from the saved artifacts")
        stage = "merged_prose"
    else:
        if any(row[field] for row in rows for field in FIELDS) or any(row[key] != "[]" for row in rows for key in LIST_FIELDS):
            raise ValueError("Grounded populated prose requires its _grounded_prose.jsonl reviewed receipt")
        generation = json.loads(path.with_name(path.stem + "_generation.json").read_text())
        if generation.get("size") != len(rows) or generation.get("cohort_sha256") != digest(seeds):
            raise ValueError("Grounded generation manifest differs from the evidence cohort")
        stage = "structured_only"
    result = {"mode": "grounded", "stage": stage, "rows": len(rows), "source_draw_replay": "matched",
              "artifact_integrity": "passed", "model_prose_receipts_checked": prose_path.exists(),
              "population_release_approved": False, "native_swedish_review_verified": False}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return result


def validate(path=ROOT / "data/swedish_personas_100k.parquet"):
    from metrics import is_grounded
    path = Path(path)
    if is_grounded(path):
        return validate_grounded(path)
    rows = pq.read_table(path).to_pylist()
    with (ROOT / "data/scb_county_age_sex_marital_2025.csv").open(encoding="utf-8") as handle:
        source = list(csv.DictReader(handle))
    assert len(rows) == 100_000, "release must contain 100,000 rows"
    assert len({row["uuid"] for row in rows}) == len(rows), "duplicate uuids"
    dup = 1 - len({row["persona"] for row in rows}) / len(rows)
    assert dup < 0.02, f"too many duplicate personas: {dup:.3f}"
    assert len({row["lan"] for row in rows}) == 21, "missing counties"
    assert len({row["kommun"] for row in rows}) >= 285, "missing municipalities"
    assert all(row["age"] >= 16 or row["occupation"] == "not_in_workforce" for row in rows)
    assert all(row["age"] >= 65 or "äldreboende" not in row["household_type"] for row in rows)
    assert all(row["age"] >= 18 or row["marital_status"] == "ogift" for row in rows)
    assert all(row["country"] == "Sverige" for row in rows)
    assert all(row["professional_persona"] and row["persona"] and row["cultural_background"] for row in rows)
    dimensions = {
        "county": (lambda r: r["county"], lambda r: r["lan"], .02),
        "age": (lambda r: 100 if r["age"].startswith("100+") else int(r["age"]), lambda r: r["age"], .03),
        "sex": (lambda r: "Man" if r["sex_code"] == "1" else "Kvinna", lambda r: r["sex"], .01),
        "marital": (lambda r: r["marital_code"], lambda r: {"ogift": "OG", "gift": "G", "skild": "SK", "änka eller änkling": "ÄNKL"}[r["marital_status"]], .01),
    }
    for name, (source_key, generated_key, ceiling) in dimensions.items():
        target = normalized_counts(source, source_key, lambda r: int(r["population"]))
        observed = normalized_counts(rows, generated_key, lambda r: 1)
        distance = total_variation(target, observed)
        assert distance < ceiling, f"{name} distribution differs from SCB: TV={distance:.3f}"
        print(f"{name}: total variation {distance:.4f}")
    validate_structure(rows)
    validate_health(rows, path.with_name(path.stem + "_conditions.parquet"))
    print("Release validation passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", nargs="?", type=Path, default=ROOT / "data/swedish_personas_100k.parquet")
    validate(parser.parse_args().path)
