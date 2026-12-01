"""Acceptance of the stored draw against its explicit executable contract.

This verifies implementation, identity coverage and declared sampling margins.
It does not certify unmeasured joints or turn transported model assumptions into
independently validated facts about Sweden's residents.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

from population_store import PopulationStore, canonical, quote_identifier


def sha256(path):
    value = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024*1024), b""):
            value.update(block)
    return value.hexdigest()


def key(value):
    return canonical(value)


def compare_counts(observed, probabilities, size, *, family_alpha=.001):
    """Simultaneous two-sided Bernstein bounds, including rare source cells.

    Each marginal control uses alpha .001. The final report additionally applies
    a union bound over the declared controls; no independence between them is
    asserted. Expected counts below five are retained, not pooled or discarded.
    """
    if not probabilities or abs(sum(probabilities.values())-1) > 1e-8:
        raise ValueError("Control probabilities must sum to one")
    states = set(observed) | set(probabilities)
    log_term = math.log(2*len(states)/family_alpha)
    cells = []
    for state in states:
        p = probabilities.get(state, 0.)
        actual = observed.get(state, 0)
        expected = size*p
        variance = size*p*(1-p)
        bound = math.sqrt(2*variance*log_term) + 2*log_term/3 if 0 < p < 1 else 0.
        difference = actual-expected
        cells.append({"state": json.loads(state), "observed": actual, "expected": expected,
                      "difference": difference, "simultaneous_tolerance": bound,
                      "standardized_residual": difference/math.sqrt(variance) if variance else None,
                      "pass": abs(difference) <= bound + 1e-8})
    cells.sort(key=lambda c: abs(c["difference"])/(c["simultaneous_tolerance"] or 1e-8), reverse=True)
    return {"status": "passed" if all(c["pass"] for c in cells) and sum(observed.values()) == size else "failed",
            "observed_total": sum(observed.values()), "expected_total": size*sum(probabilities.values()),
            "cells_tested": len(cells), "family_alpha": family_alpha,
            "method": "simultaneous two-sided Bernstein bounds plus union bound; rare cells retained",
            "failed_cells": [c for c in cells if not c["pass"]], "largest_deviations": cells[:20]}


def grouped_counts(store, columns):
    sql = "SELECT " + ",".join(quote_identifier(c) for c in columns) + ",count(*) FROM people GROUP BY " + ",".join(str(i+1) for i in range(len(columns)))
    rows = store.connection.execute(sql).fetchall()
    return {key(row[0] if len(columns) == 1 else list(row[:-1])): row[-1] for row in rows}


def integrity(directory, manifest, store):
    import pyarrow.parquet as pq
    failures, shard_rows, expected_start = [], 0, 0
    receipts = sorted((directory / "shards").glob("*.json"))
    for path in receipts:
        receipt = json.loads(path.read_text())
        parquet = path.with_suffix(".parquet")
        if receipt["start"] != expected_start or receipt["stop"]-receipt["start"] != receipt["rows"]:
            failures.append({"shard": path.name, "error": "gap, overlap or inconsistent range"})
        expected_start = receipt["stop"]
        if not parquet.exists() or sha256(parquet) != receipt["sha256"]:
            failures.append({"shard": path.name, "error": "file digest differs"})
        elif pq.read_metadata(parquet).num_rows != receipt["rows"]:
            failures.append({"shard": path.name, "error": "Parquet metadata row count differs"})
        if receipt["contract_sha256"] != manifest["contract_sha256"]:
            failures.append({"shard": path.name, "error": "contract differs"})
        shard_rows += receipt["rows"]
    if len(receipts) != len(list((directory / "shards").glob("*.parquet"))):
        failures.append({"error": "orphaned Parquet or receipt file"})
    actual, indices, ids, minimum, maximum = store.connection.execute('SELECT count(*),count(DISTINCT "index"),count(DISTINCT uuid),min("index"),max("index") FROM people').fetchone()
    size = manifest["population_size"]
    if (actual, indices, ids, minimum, maximum, shard_rows) != (size, size, size, 0, size-1, size):
        failures.append({"error": "identity coverage differs from population contract"})
    for relative, expected in {**manifest["source_input_hashes"], **manifest["source_code_hashes"], **manifest.get("supplemental_generation_inputs", {})}.items():
        path = directory / "replay" / relative
        if not path.is_file() or sha256(path) != expected:
            failures.append({"error": "frozen replay input changed", "path": relative})
    if store.sqlite:
        sql_count, sql_ids = store.sqlite.execute("SELECT count(*),count(DISTINCT uuid) FROM people").fetchone()
        if (sql_count, sql_ids) != (size, size):
            failures.append({"error": "search index coverage differs"})
    else:
        failures.append({"error": "identity search index missing"})
    return {"status": "passed" if not failures else "failed", "rows": actual, "unique_indices": indices,
            "unique_uuids": ids, "index_min": minimum, "index_max": maximum,
            "shards": len(receipts), "failures": failures}


def property_checks(store, size):
    failures, properties, domains = [], {}, defaultdict(lambda: {"property_count": 0, "assigned_person_property_values": 0})
    # One physical scan per batch; every scalar and structured parent is checked.
    descriptors = [p for p in store.properties() if p.get("role") != "identifier"]
    for start in range(0, len(descriptors), 40):
        batch = descriptors[start:start+40]
        expressions = ["count(" + store._column(p["id"]) + ")" for p in batch]
        counts = store.connection.execute("SELECT " + ",".join(expressions) + " FROM people").fetchone()
        for p, count in zip(batch, counts):
            ident = p["id"]
            entry = {"assigned": count, "missing": size-count, "total": size,
                     "type": p["type"], "unit": p.get("unit"), "source_ids": p.get("source_ids", []),
                     "domain": p.get("domain", "other")}
            properties[ident] = entry
            domains[entry["domain"]]["property_count"] += 1
            domains[entry["domain"]]["assigned_person_property_values"] += count
            if not 0 <= count <= size:
                failures.append({"property": ident, "error": "invalid denominator"})
            if ident.startswith("component.") and "." not in ident[len("component."):]:
                suffix = ident[len("component."):]
                availability = "availability." + suffix
                origin = "origin." + suffix
                column = store._column(ident)
                if availability in store.columns:
                    a = quote_identifier(availability)
                    errors = store.connection.execute(f"SELECT count(*) FROM people WHERE ({column} IS NOT NULL AND ({a} IS NULL OR {a} != 'assigned')) OR ({column} IS NULL AND {a} = 'assigned')").fetchone()[0]
                    if errors:
                        failures.append({"property": ident, "error": "assigned/missing availability mismatch", "rows": errors})
                if origin in store.columns:
                    origins = store.connection.execute(f"SELECT {quote_identifier(origin)},count(*) FROM people WHERE {column} IS NOT NULL GROUP BY 1").fetchall()
                    entry["origins"] = {o: n for o, n in origins}
                    if any(o is None for o, n in origins):
                        failures.append({"property": ident, "error": "assigned value lacks origin"})
    summary = store.summary().get("properties", {})
    missing_summaries = sorted(set(properties)-set(summary))
    if missing_summaries:
        failures.append({"error": "saved aggregates missing for catalog properties", "properties": missing_summaries})
    for ident, saved in summary.items():
        if ident not in properties:
            continue
        actual = properties[ident]
        if any(saved.get(k) != actual[k] for k in ("assigned", "missing", "total")):
            failures.append({"property": ident, "error": "saved aggregate denominator differs from stored rows"})
        if not saved.get("truncated") and saved.get("presentation") != "structured":
            if sum(v["count"] for v in saved.get("values", [])) != actual["assigned"]:
                failures.append({"property": ident, "error": "complete distribution values do not conserve assigned count"})
        if saved.get("bins") and sum(v["count"] for v in saved["bins"]) != actual["assigned"]:
            failures.append({"property": ident, "error": "numeric histogram does not conserve assigned count"})
    return {"status": "passed" if not failures else "failed", "properties": properties,
            "domains": dict(domains), "domain_count_note": "Person-property assignments, not unique-person prevalence across a domain.",
            "failures": failures}


def validate_join(directory, manifest, store):
    """Expanded projection preserves original identity/ranges and source columns."""
    if store.supplement is None:
        return {"status": "failed", "failures": ["Foundational dossier outcomes have not been projected."]}
    failures, rows, position = [], 0, 0
    supplemental = store.supplement
    for key in ("source_code_hashes", "source_input_hashes"):
        if supplemental.get(key) != manifest.get(key):
            failures.append({"error": "supplement frozen input declarations differ", "field": key})
    for name, expected in supplemental.get("implementation_hashes", {}).items():
        if sha256(directory / "supplement" / "implementation" / name) != expected:
            failures.append({"error": "supplement implementation changed", "file": name})
    receipts = sorted((directory / "supplement" / "shards").glob("*.json"))
    for path in receipts:
        expanded = json.loads(path.read_text())
        source = json.loads((directory / "shards" / path.name).read_text())
        if (expanded["start"], expanded["stop"], expanded["rows"], expanded["source_sha256"]) != (source["start"], source["stop"], source["rows"], source["sha256"]):
            failures.append({"error": "supplement/source linkage differs", "shard": path.name})
        if expanded["start"] != position or not expanded.get("base_columns_exact_readback"):
            failures.append({"error": "range or original-column preservation gate failed", "shard": path.name})
        if sha256(path.with_suffix(".parquet")) != expanded["sha256"]:
            failures.append({"error": "expanded shard digest differs", "shard": path.name})
        if expanded["implementation_sha256"] != supplemental["implementation_sha256"]:
            failures.append({"error": "mixed supplement implementations", "shard": path.name})
        position, rows = expanded["stop"], rows+expanded["rows"]
    if rows != manifest["population_size"] or len(receipts) != len(list((directory / "shards").glob("*.json"))):
        failures.append({"error": "expanded coverage differs"})
    return {"status": "passed" if not failures else "failed", "rows": rows, "shards": len(receipts),
            "original_columns_exact_readback": not failures, "failures": failures,
            "method": "Immutable source-shard digests and matching index ranges; expanded file digests; exact original-column readback recorded at construction; full dossier replay checked separately."}


def margin_checks(store, manifest, replay):
    import numpy as np
    sys.path.insert(0, str(replay / "src"))
    from grounded_population import PopulationSampler, MARITAL, BACKGROUND, work_band, health_band
    from rich_name_birthplaces import FamilyBirthplaceSampler
    population = PopulationSampler(replay)
    total = population.base.total
    expected_joint, contexts = Counter(), Counter()
    for row in population.base.rows:
        age = "100" if row["age"].startswith("100") else row["age"]
        mass = float(row["population"])/total
        expected_joint[key([row["county_code"], age, row["sex_code"], MARITAL[row["marital_code"]]])] += mass
        contexts[(row["county_code"], int(age), row["sex_code"])] += mass
    size = manifest["population_size"]
    controls = {}
    controls["base_demographic_joint"] = compare_counts(grouped_counts(store, ["base.county_code", "base.age", "base.registered_sex_code", "base.marital_status"]), expected_joint, size)
    controls["base_demographic_joint"]["source"] = "scb_population_2025; exact county × age × registered-sex × legal-marital cells"
    for position, field in enumerate(("county_code", "age", "registered_sex_code", "marital_status")):
        weights = Counter()
        for state, p in expected_joint.items():
            weights[key(json.loads(state)[position])] += p
        controls[field] = compare_counts(grouped_counts(store, ["base." + field]), weights, size)
    county_mass = Counter()
    for (county, age, sex), p in contexts.items():
        county_mass[county] += p
    municipality = Counter()
    for county, mass in county_mass.items():
        distribution = population.municipality[(county,)]
        for row in distribution.rows:
            municipality[key(row["municipality_code"])] += mass*float(row[distribution.weight])/distribution.total
    controls["municipality"] = compare_counts(grouped_counts(store, ["base.kommun_code"]), municipality, size)
    controls["municipality"]["assumption"] = "Municipality is independent of age/sex/marital status conditional on county, as declared by the sampler."
    # Integrate the exact conditional source tables rather than comparing an
    # employee or adult-only denominator with the entire synthetic population.
    education, education_codes, work_cells = Counter(), Counter(), Counter()
    for (county, age, sex), mass in contexts.items():
        distribution = population.education.get((county, "95+" if age >= 95 else str(age), sex)) if age >= 16 else None
        if distribution is None:
            education[key(None)] += mass
            education_codes[key(None)] += mass
            work_cells[(work_band(age), sex, None)] += mass
            continue
        for row in distribution.rows:
            probability = mass*float(row[distribution.weight])/distribution.total
            code = row["UtbildningsNiva"]
            education[key(row["UtbildningsNiva_text"] if code != "US" else None)] += probability
            education_codes[key(code)] += probability
            work_cells[(work_band(age), sex, code)] += probability
    employment, occupations, industries = Counter(), Counter(), Counter()
    membership, occupation_codes, industry_codes = Counter(), Counter(), Counter()
    for cell, mass in work_cells.items():
        occupied = population.occupation.get(cell)
        if occupied is None:
            employment[key(None)] += mass
            occupations[key(None)] += mass
            industries[key(None)] += mass
            membership[key(None)] += mass
            occupation_codes[key(None)] += mass
            industry_codes[key(None)] += mass
            continue
        denominator = population.employee_denominators[cell]
        employee_mass = mass*occupied.total/denominator
        employment[key("anställd")] += employee_mass
        employment[key(None)] += mass-employee_mass
        membership[key("true")] += employee_mass
        membership[key("false")] += mass-employee_mass
        occupations[key(None)] += mass-employee_mass
        industries[key(None)] += mass-employee_mass
        occupation_codes[key(None)] += mass-employee_mass
        industry_codes[key(None)] += mass-employee_mass
        for row in occupied.rows:
            probability = mass*float(row[occupied.weight])/denominator
            code = row["Yrke2012"]
            occupations[key(code if code != "0002" else None)] += probability
            occupation_codes[key(code)] += probability
            distribution = population.industry.get((code, cell[0], cell[1])) if code != "0002" else None
            if distribution is None:
                industries[key(None)] += probability
                industry_codes[key(None)] += probability
                continue
            for industry in distribution.rows:
                label = industry["SNI2007_text"].strip() if industry["SNI2007"] != "00" else None
                industries[key(label)] += probability*float(industry[distribution.weight])/distribution.total
                industry_codes[key(industry["SNI2007"])] += probability*float(industry[distribution.weight])/distribution.total
    for name, field, probabilities in (
            ("education", "base.education_level", education),
            ("employee_register_membership", "base.employment_status", employment),
            ("occupation", "base.occupation_code", occupations),
            ("industry", "base.industry", industries)):
        controls[name] = compare_counts(grouped_counts(store, [field]), probabilities, size)
        controls[name]["interpretation"] = "Exact mixture of sampler conditional tables, including unavailable/null outcomes. Education uses 2025 cells; 2024 employee/occupation/industry relations are transported to 2025. No broader employment status is inferred from non-membership."
    if store.supplement:
        for name, probabilities in (("education_code", education_codes),
                ("employee_register_member", membership), ("occupation_register_code", occupation_codes),
                ("industry_register_code", industry_codes)):
            controls["grounded_" + name] = compare_counts(grouped_counts(store, ["component.grounded_" + name]), probabilities, size)
            controls["grounded_" + name]["interpretation"] = "Original source-register outcome, retaining unknown sentinel codes and distinguishing false from unavailable. Same transport limits as the corresponding base control."
        health_outcomes = Counter()
        for (_, age, sex), mass in contexts.items():
            available = population.health.get((health_band(age), sex), [])
            if not available:
                health_outcomes[key([None, None])] += mass
            for record in available:
                p = record["percent"]/100
                health_outcomes[key([record["condition"], "true"])] += mass/len(available)*p
                health_outcomes[key([record["condition"], "false"])] += mass/len(available)*(1-p)
        controls["grounded_health_indicator_and_outcome"] = compare_counts(grouped_counts(store,
            ["component.grounded_health_self_report.indicator", "component.grounded_health_self_report.outcome"]), health_outcomes, size)
        controls["grounded_health_indicator_and_outcome"]["interpretation"] = "One uniformly selected available FHM self-report indicator per eligible record, then its age/registered-sex source probability. Unselected indicators remain unobserved, not negative."
    identity = FamilyBirthplaceSampler(replay)
    mixture = np.zeros(len(identity.states))
    transported = []
    for (county, age, sex), mass in contexts.items():
        prior, context = identity.prior(age, sex, county)
        mixture += mass*prior
        if context.get("background_context_transport"):
            transported.append({"county": county, "age": age, "sex": sex,
                "expected_synthetic_count": size*mass, "transport": context["background_context_transport"]})
    backgrounds = Counter()
    countries = {role: Counter() for role in ("person", "mother", "father")}
    for index, state in enumerate(identity.states):
        mass = float(mixture[index])
        backgrounds[key(BACKGROUND[str(identity.kinds[index])])] += mass
        for role, country in zip(countries, state):
            countries[role][key(country)] += mass
    controls["family_background"] = compare_counts(grouped_counts(store, ["base.background"]), backgrounds, size)
    for role, field in (("person", "base.country_of_birth_code"), ("mother", "base.parent_birth_countries.mother.code"), ("father", "base.parent_birth_countries.father.code")):
        controls[role + "_birth_country"] = compare_counts(grouped_counts(store, [field]), countries[role], size)
        controls[role + "_birth_country"]["interpretation"] = "Marginal of the declared synthetic family-state model, not independent validation of name/country associations. Null parents remain unresolved for foreign-born focal people."
    # The names-only coupling preserves the historic source naming marginals.
    surname_total = sum(identity.names.base.surnames.values())
    surname = {key(name): count/surname_total for name, count in identity.names.base.surnames.items()}
    controls["fictional_surname"] = compare_counts(grouped_counts(store, ["base.last_name"]), surname, size)
    controls["fictional_surname"]["interpretation"] = "Historical truncated name-list target preserved by names-only coupling; not a current measured surname population claim."
    age_sex = Counter()
    for (_, age, sex), mass in contexts.items():
        age_sex[(age, sex)] += mass
    given = Counter()
    for (age, sex), mass in age_sex.items():
        tables = identity.names.base.given_tables(sex, 2025-age)
        denominator = sum(table.total for table in tables.values())
        for table in tables.values():
            for name, weight in table.weights.items():
                given[key(name)] += mass*weight/denominator
    controls["fictional_given_name"] = compare_counts(grouped_counts(store, ["base.first_name"]), given, size)
    controls["fictional_given_name"]["interpretation"] = "Age/registered-sex mixture of the declared historic/age-weighted naming aid; model quantities, not independent current measured name frequencies."
    return {"status": "passed" if all(c["status"] == "passed" for c in controls.values()) else "failed",
            "controls": controls, "family_context_transports": transported,
            "union_bound_false_alarm_at_most": sum(c["family_alpha"] for c in controls.values()),
            "interpretation": "Checks implementation against fixed source/model probabilities. Does not certify unobserved joints or individual predictive accuracy."}


def replay_checks(store, manifest, replay, count=100):
    sys.path.insert(0, str(replay / "src"))
    from rich_sampling import prepare_rich_sampler
    spec = importlib.util.spec_from_file_location("frozen_population_projection", replay / "src/population_store.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    supplement = None
    if store.supplement:
        spec = importlib.util.spec_from_file_location("frozen_supplement_projection", store.directory / "supplement" / "implementation" / "population_supplement.py")
        supplement = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(supplement)
    sampler = prepare_rich_sampler(manifest["seed"], root=replay, recipe=manifest["recipe"],
        name_model=manifest["name_model"], migration_scenario=manifest.get("migration_scenario"),
        persist_joint_state=manifest.get("persist_joint_state", True), compact_identity=False)
    selected = manifest["biography_sample"]["indices"][:count]
    failures = []
    for index in selected:
        row = sampler.sample_one(index)
        expected = module.project_row(row)
        if supplement:
            expected.update(supplement.project_dossier(row))
        cursor = store.connection.execute('SELECT * FROM people WHERE "index" = ?', [index])
        columns = [c[0] for c in cursor.description]
        values = cursor.fetchone()
        if values is None:
            failures.append({"index": index, "error": "missing population row"})
            continue
        actual = dict(zip(columns, values))
        different = [key for key in set(actual) | set(expected) if actual.get(key) != expected.get(key)]
        if different:
            failures.append({"index": index, "error": "full-receipt replay differs from persisted compact projection", "fields": sorted(different)})
    return {"status": "passed" if not failures else "failed", "records_checked": len(selected),
            "indices": selected, "method": "Full rich-sampler receipts rebuilt with frozen code and inputs; compare every projected value/availability/origin/identifier with compact stored record.", "failures": failures}


def validate(directory, output, replay_count=100):
    directory = Path(directory).resolve()
    store = PopulationStore(directory)
    manifest = store.manifest
    start = time.monotonic()
    result = {"version": "rich-population-acceptance-1", "population_contract_sha256": manifest["contract_sha256"],
              "population_size": manifest["population_size"], "checks": {}}
    for name, function in (
        ("integrity", lambda: integrity(directory, manifest, store)),
        ("supplement_join", lambda: validate_join(directory, manifest, store)),
        ("properties_and_denominators", lambda: property_checks(store, manifest["population_size"])),
        ("declared_margins", lambda: margin_checks(store, manifest, directory / "replay")),
        ("full_replay", lambda: replay_checks(store, manifest, directory / "replay", replay_count))):
        t = time.monotonic()
        try:
            result["checks"][name] = function()
        except Exception as error:
            result["checks"][name] = {"status": "failed", "error": f"{type(error).__name__}: {error}"}
        result["checks"][name]["seconds"] = round(time.monotonic()-t, 3)
        print(canonical({"check": name, "status": result["checks"][name]["status"], "seconds": result["checks"][name]["seconds"]}), flush=True)
    result["status"] = "passed" if all(c["status"] == "passed" for c in result["checks"].values()) else "failed"
    result["elapsed_seconds"] = round(time.monotonic()-start, 3)
    result["limitations"] = ["Acceptance covers storage, reproducibility, eligibility reporting and declared statistical margins.",
        "High-dimensional dependencies, source transport validity, name/family-country associations and biography quality require separate evidence and remain explicitly bounded.",
        "All major domains have actual full-population property counts; only the listed analytic source/model controls are assessed against expected probabilities."]
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(output.suffix + ".tmp")
    temporary.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    temporary.replace(output)
    store.close()
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("reports/release-v4/population-acceptance.json"))
    parser.add_argument("--replay-count", type=int, default=100)
    args = parser.parse_args()
    if not 1 <= args.replay_count <= 100:
        parser.error("replay-count must be between 1 and 100")
    result = validate(args.data, args.output, args.replay_count)
    raise SystemExit(0 if result["status"] == "passed" else 1)
