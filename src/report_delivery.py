"""Join validated biographies to the exact population and package report evidence.

This delivery layer never infers, resamples, or changes a statistical value.
Provider reasoning is retained in the private run archive but is not part of
the public prompt/output trace. Requests, final answers and validation remain
available for inspection.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from population_store import PopulationStore, canonical, project_row, decode, EXCLUDE_BASE
from population_supplement import project_dossier
from grounded_population import FIELDS
from rich_model_policy import KIMI_K31
from life_reference_repair import verify_life_reference_repairs

ROOT = Path(__file__).resolve().parents[1]
STATISTICAL_ASSIGNMENT_AUDIT = Path("reports/release-v4/fixed100-activity-overlap-audit.json")


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def file_hash(path):
    hasher = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    temp.replace(path)


def trace_for(run, identifier):
    """Allowlist report fields; never embed an unfiltered provider response."""
    if not re.fullmatch(r"[0-9a-f]{32}", identifier):
        raise ValueError("Invalid biography ID")
    folder = Path(run) / "stages" / identifier
    stages = []
    for path in folder.glob("*.attempt*.json"):
        if not re.fullmatch(r".+\.attempt\d+\.json", path.name):
            continue
        envelope = read(path)
        receipt = envelope["receipt"]
        stage_name, number = re.fullmatch(r"(.+)\.attempt(\d+)\.json", path.name).groups()
        from recovery_contract import validate_recovery
        validate_recovery(folder, stage_name, int(number), envelope)
        accepted = read(folder / (stage_name + ".json")) if (folder / (stage_name + ".json")).exists() else {}
        request = receipt.get("request", {})
        response = receipt.get("response", {})
        choices = response.get("choices", []) if isinstance(response, dict) else []
        finish = choices[0].get("finish_reason") if choices else None
        validation = next((item for item in accepted.get("validation_attempts", [])
                           if item.get("attempt") == int(number)), None)
        safe = {key: receipt[key] for key in (
            "model", "endpoint", "text", "usage", "request_sha256", "started_utc", "elapsed_seconds")
            if key in receipt}
        safe["request"] = {key: request[key] for key in (
            "model", "messages", "temperature", "max_tokens", "stream", "reasoning_effort",
            "response_format", "top_p", "seed") if key in request}
        safe["finish_reason"] = finish
        safe["response_model"] = response.get("model") if isinstance(response, dict) else None
        stages.append({"stage": stage_name + " · attempt " + number,
            "stage_name": stage_name, "attempt": int(number),
            "status": "validated" if validation is not None and not validation.get("errors") else "rejected",
            "validation": validation, "receipt": safe,
            "input_sha256": envelope.get("input_sha256"),
            "original_receipt_sha256": file_hash(path),
            "recovery": envelope.get("recovery"),
            "accepted_result": accepted.get("result") if validation is not None and not validation.get("errors") else None})
    stages.sort(key=lambda stage: (stage["receipt"].get("started_utc", ""), stage["stage_name"], stage["attempt"]))
    return {"id": identifier, "stages": stages,
        "scope": "Exact requests, final model answers and validation; provider-internal reasoning is omitted."}


def read_trace(directory, identifier):
    if not re.fullmatch(r"[0-9a-f]{32}", str(identifier)):
        raise ValueError("Invalid biography ID")
    path = Path(directory) / "biography-traces" / (identifier + ".json")
    return read(path) if path.is_file() else {"id": identifier, "stages": [], "status": "not_available"}


def report_profile(profile):
    """Keep the initial atlas download small; full provenance loads on demand."""
    keys = ("id", "uuid", "index", "name", "model", "status", "texts",
            "skills_and_expertise_list", "hobbies_and_interests_list", "editorial_revision")
    result = {key: profile[key] for key in keys if key in profile}
    result["base"] = {key: value for key, value in profile["base"].items() if key not in EXCLUDE_BASE}
    return result


def enrich_revision_evidence(revision_evidence, review_register, assignment_warnings, life_repairs):
    """One public evidence projection shared by delivery and final verification."""
    readings = {entry["id"]: entry for entry in review_register["profiles"]}
    result = {}
    for source in revision_evidence:
        identifier = source["id"]
        revision = copy.deepcopy(source)
        revision["original_reading"] = copy.deepcopy(readings[identifier])
        revision["life_only_warnings"] = copy.deepcopy(readings[identifier].get("life_only_warnings", []))
        revision["statistical_assignment_warnings"] = copy.deepcopy(assignment_warnings[identifier])
        if identifier in life_repairs:
            revision["life_reference_repair"] = copy.deepcopy(life_repairs[identifier])
        result[identifier] = revision
    return result


def verify_editorial_review(originals, evidence, review):
    entries = {item["id"]: item for item in review["profiles"]}
    revisions = {item["id"]: item for item in evidence}
    if len(entries) != len(review["profiles"]) or set(entries) != {item["id"] for item in originals}:
        raise ValueError("Every original biography needs its own complete editorial review")
    for original in originals:
        entry = entries[original["id"]]
        if entry.get("source_profile_sha256") != digest(original):
            raise ValueError("Editorial review refers to a different original biography")
        scope = entry.get("read_scope", {})
        if any(scope.get(key) is not True for key in (
                "all_eleven_final_texts", "both_lists", "complete_life_record", "base_and_assigned_components")):
            raise ValueError("Editorial review did not cover the complete person")
        findings = {item["id"] for item in entry.get("findings", []) if item.get("status") == "confirmed"}
        resolved = set((revisions[original["id"]].get("review") or {}).get("resolved_findings", []))
        if findings != resolved:
            raise ValueError(original["id"] + ": confirmed narrative findings remain unresolved")
        if not findings and entry.get("status") not in {"passed", "accepted", "reviewed_no_findings"}:
            raise ValueError(original["id"] + ": editorial acceptance is missing")
    return {"reviewed_count": len(entries), "reviewer": review.get("reviewer"),
        "review_sha256": digest(review),
        "revised_count": sum(item["text_source"] == "reviewed_revision" for item in evidence),
        "life_only_warnings": {key: value["life_only_warnings"] for key, value in entries.items() if value.get("life_only_warnings")}}


def verify_population_acceptance(population, acceptance):
    required = {"integrity", "supplement_join", "properties_and_denominators", "declared_margins", "full_replay"}
    checks = acceptance.get("checks", {})
    if (acceptance.get("status") != "passed" or
            acceptance.get("population_contract_sha256") != population["contract_sha256"] or
            acceptance.get("population_size") != population["population_size"] or
            not required <= checks.keys() or
            any(checks[key].get("status") != "passed" for key in required)):
        raise ValueError("Full-population acceptance is missing, failed or belongs to another draw")
    replay = checks["full_replay"]
    if replay.get("indices") != population["biography_sample"]["indices"]:
        raise ValueError("Population acceptance must replay the complete fixed biography sample")


def statistical_assignment_warnings(sampled, sample_path, audit_path):
    """Bind the bounded overlap audit to this exact draw before public projection.

    These warnings describe preserved assignments, not narrative defects or an
    estimate of population prevalence. Neither the sample nor review is edited.
    """
    raw = Path(audit_path).read_bytes()
    audit = json.loads(raw)
    inputs, summary = audit.get("input", {}), audit.get("summary", {})
    if (audit.get("schema_version") != "fixed100-activity-overlap-audit-1" or
            audit.get("status") != "completed_bounded_statistical_assignment_audit" or
            audit.get("fixed_inputs_unchanged") is not True or
            not isinstance(audit.get("scope"), str) or not audit["scope"].strip() or
            inputs.get("sample_file_sha256") != file_hash(sample_path) or
            inputs.get("sample_canonical_sha256") != digest(sampled) or
            digest(read(sample_path)) != digest(sampled) or
            inputs.get("record_count") != len(sampled) or summary.get("sample_count") != len(sampled)):
        raise ValueError("Statistical assignment audit does not match the exact sampled records")
    rows = {row["id"]: row for row in sampled}
    if len(rows) != len(sampled) or any(not re.fullmatch(r"[0-9a-f]{32}", key) for key in rows):
        raise ValueError("Statistical assignment audit requires unique sampled member IDs")
    assignments = {}
    for identifier, row in rows.items():
        values = row["components"]["assignments"]
        assignments[identifier] = {value["id"]: value for value in values}
        if len(assignments[identifier]) != len(values):
            raise ValueError("Statistical assignment audit found duplicate assigned component IDs")

    def checked_record(record, component_ids):
        identifier = record.get("persona_id")
        if identifier not in rows:
            raise ValueError("Statistical assignment audit contains a foreign member ID")
        row, selected = rows[identifier], assignments[identifier]
        if (record.get("sample_record_sha256") != digest(row) or
                record.get("name") != row["base"]["name"] or
                not component_ids or len(set(component_ids)) != len(component_ids) or
                any(key not in selected for key in component_ids) or
                record.get("values") != {key: selected[key]["value"] for key in component_ids}):
            raise ValueError(identifier + ": statistical assignment warning differs from the sampled record")
        return row, selected

    flags, comparison_ids = {}, set()
    for comparison in audit.get("comparisons", []):
        comparison_id = comparison["id"]
        component_ids = comparison["components"]
        if comparison_id in comparison_ids:
            raise ValueError("Statistical assignment audit contains duplicate comparisons")
        comparison_ids.add(comparison_id)
        comparison_flags = comparison.get("flags", [])
        assigned_count = sum(all(key in values for key in component_ids) for values in assignments.values())
        if (comparison.get("matched_flags_count") != len(comparison_flags) or
                comparison.get("assigned_pair_count") != assigned_count or
                comparison.get("unavailable_pair_count") != len(sampled) - assigned_count):
            raise ValueError("Statistical assignment audit comparison counts changed")
        for flag in comparison_flags:
            row, selected = checked_record(flag, component_ids)
            key = (comparison_id, row["id"])
            if (key in flags or flag.get("population_index") != row["index"] or
                    flag.get("age") != row["base"]["age"] or
                    flag.get("reference_periods") != {key: selected[key]["reference_period"] for key in component_ids} or
                    flag.get("source_reference_years") != {key: selected[key]["reference_year"] for key in component_ids}):
                raise ValueError("Statistical assignment audit contains duplicate or changed comparison evidence")
            flags[key] = (comparison, flag)
    projected = {identifier: [] for identifier in rows}
    seen = set()
    public_fields = ("id", "persona_id", "name", "category", "comparison_id", "classification",
                     "component_ids", "values", "message", "audit_path", "requires_narrative_edit",
                     "fixed_values_changed", "sample_record_sha256")
    for warning in audit.get("per_person_warnings", []):
        key = (warning.get("comparison_id"), warning.get("persona_id"))
        if key in seen or key not in flags:
            raise ValueError("Statistical assignment audit contains duplicate or unverified warnings")
        seen.add(key)
        comparison, flag = flags[key]
        checked_record(warning, warning.get("component_ids", []))
        if (warning.get("id") != "activity-overlap:" + ":".join(key) or
                warning.get("category") != "statistical_assignment_overlap" or
                warning.get("classification") != comparison["classification"] or
                warning.get("component_ids") != comparison["components"] or
                warning.get("values") != flag["values"] or
                warning.get("audit_path") != STATISTICAL_ASSIGNMENT_AUDIT.as_posix() or
                warning.get("requires_narrative_edit") is not False or
                warning.get("fixed_values_changed") is not False or
                not isinstance(warning.get("message"), str) or not warning["message"].strip()):
            raise ValueError("Statistical assignment warning metadata differs from its bounded audit")
        projected[key[1]].append({field: warning[field] for field in public_fields})
    affected = sum(bool(warnings) for warnings in projected.values())
    if (seen != set(flags) or summary.get("flagged_comparisons") != len(seen) or
            summary.get("unique_flagged_people") != affected):
        raise ValueError("Statistical assignment audit warning coverage is incomplete")
    return projected, {"audit_path": STATISTICAL_ASSIGNMENT_AUDIT.as_posix(),
        "audit_file_sha256": hashlib.sha256(raw).hexdigest(), "audit_canonical_sha256": digest(audit),
        "sample_file_sha256": inputs["sample_file_sha256"], "sample_count": len(sampled),
        "warning_count": len(seen), "affected_people": affected, "scope": audit["scope"],
        "assessed_utc": audit.get("assessed_utc"), "population_prevalence_estimate": False,
        "fixed_values_changed": False, "narrative_findings_changed": False}


def validate_join(store, manifest, sampled, profiles, expected_model=KIMI_K31):
    """Check every persisted statistical value, including availability and origins."""
    population = store.manifest
    sample_contract = population["biography_sample"]
    selection = manifest.get("population_selection", {})
    expected_indices = sample_contract["indices"]
    if (selection.get("indices") != expected_indices or
            selection.get("population_size") != population["population_size"] or
            selection.get("sample_seed") != sample_contract["seed"] or
            manifest.get("seed") != population["seed"]):
        raise ValueError("Biographies do not use the declared population sample")
    if manifest.get("model") != expected_model or manifest.get("editor") != "off":
        raise ValueError("Biographies require the declared Kimi K3.1 model and editor-off policy")
    if len(sampled) != sample_contract["count"] or len(profiles) != len(sampled):
        raise ValueError("The complete declared biography cohort is required")
    by_id = {profile["id"]: profile for profile in profiles}
    if len(by_id) != len(profiles) or {row["id"] for row in sampled} != set(by_id):
        raise ValueError("Duplicate, missing or foreign biography IDs")
    if sorted(row["index"] for row in sampled) != expected_indices:
        raise ValueError("Sample indices changed")
    output = []
    for row in sampled:
        profile = by_id[row["id"]]
        if profile["base"] != row["base"]:
            raise ValueError(row["id"] + ": biography changed demographic/identity values")
        original = row["components"]["assignments"]
        if profile["initial_components"] != original or profile["selected_components"] != original:
            raise ValueError(row["id"] + ": biography changed a statistical component")
        if profile.get("editor_invoked"):
            raise ValueError(row["id"] + ": component editor was invoked")
        texts = profile.get("texts", {})
        if set(texts) != set(FIELDS) or any(not isinstance(text, str) or len(text.split()) < 8 for text in texts.values()):
            raise ValueError(row["id"] + ": eleven complete text fields required")
        for key in ("skills_and_expertise_list", "hobbies_and_interests_list"):
            if not isinstance(profile.get(key), list) or not profile[key] or any(not isinstance(item, str) or not item.strip() for item in profile[key]):
                raise ValueError(row["id"] + ": missing or invalid " + key)
        person = store.person(row["index"])
        if person is None or person["uuid"] != row["id"]:
            raise ValueError(row["id"] + ": population identity mismatch")
        projected = project_row(row)
        projected.update(project_dossier(row))
        property_keys = {key for key in projected if key.startswith(("base.", "component."))}
        absent = property_keys - set(store.catalog)
        if absent:
            raise ValueError(row["id"] + ": statistical properties missing from catalog: " + ", ".join(sorted(absent)))
        if not property_keys <= set(person["properties"]):
            raise ValueError(row["id"] + ": statistical properties missing from stored person")
        expected = {key: decode(value, store.catalog[key]) for key, value in projected.items() if key in store.catalog}
        actual = person["properties"]
        expected = {key: expected.get(key) for key in set(expected) | set(actual)}
        if expected != actual:
            changed = [key for key in expected if expected[key] != actual[key]]
            raise ValueError(row["id"] + ": population projection mismatch: " + ", ".join(changed))
        for prefix, field in (("availability.", "availability"), ("origin.", "origins")):
            expected_states = {key[len(prefix):]: value for key, value in projected.items() if key.startswith(prefix)}
            if any(person[field].get(key) != value for key, value in expected_states.items()):
                raise ValueError(row["id"] + ": population " + field + " mismatch")
        output.append({**profile, "index": row["index"], "uuid": row["id"],
                       "name": row["base"]["name"], "model": expected_model, "status": "complete"})
    return output


def attach(output, frontend):
    output, frontend = Path(output).resolve(), Path(frontend).resolve()
    population, run = output / "population", output / "biographies"
    from population_projection import current_directory, refresh_bundle
    current = current_directory(population)
    if current != population:
        # A schema-only revision preserves the completed, accepted cohort.
        # Never rewrite its original runs or restore retired output fields.
        original_bios, current_bios = read(population / "biographies.json"), read(current / "biographies.json")
        canonical_bios = [{k: v for k, v in item.items() if k != "base"} for item in original_bios["items"]]
        projected_bios = [{k: v for k, v in item.items() if k != "base"} for item in current_bios["items"]]
        if canonical_bios != projected_bios:
            raise ValueError("Biographies changed after the current projection; rebuild the projection")
        refresh_bundle(current, frontend)
        return current_bios["manifest"]
    manifest, sampled = read(run / "manifest.json"), read(run / "sampled.json")
    profiles = [json.loads(line) for line in (run / "profiles.jsonl").read_text().splitlines() if line.strip()]
    life_repairs, life_repair_evidence = verify_life_reference_repairs(run, manifest, sampled, profiles, output)
    export = read(output / "biography-export_provenance.json")
    if export["source_manifest_sha256"] != digest(manifest) or export["profiles_sha256"] != digest(profiles):
        raise ValueError("Validated export does not match these exact biographies")
    for relative, expected in export["output_sha256"].items():
        path = (output / relative).resolve()
        if not path.is_relative_to(output) or file_hash(path) != expected:
            raise ValueError("Validated export file changed: " + relative)
    if read(run / "failures.json"):
        raise ValueError("Unresolved generation failures remain")
    if read(population / "progress.json").get("status") != "complete":
        raise ValueError("Full population build must complete before report delivery")
    store = PopulationStore(population)
    try:
        if not store.metadata().get("foundation_outcomes_complete"):
            raise ValueError("Every original foundational draw must be available in the population query layer")
        population_acceptance = read(output / "population-acceptance.json")
        verify_population_acceptance(store.manifest, population_acceptance)
        validate_join(store, manifest, sampled, profiles)
        from biography_polish import load_reviewed_profiles, accepted_trace
        revised, revision_evidence = load_reviewed_profiles(profiles, output / "reviewed-biographies")
        review_register = read(ROOT / "reports/release-v4/biography-review.json")
        editorial = verify_editorial_review(profiles, revision_evidence, review_register)
        assignment_warnings, assignment_audit = statistical_assignment_warnings(
            sampled, run / "sampled.json", ROOT / STATISTICAL_ASSIGNMENT_AUDIT)
        items = validate_join(store, manifest, sampled, revised)
        traces = [trace_for(run, item["id"]) for item in items]
        by_original = {item["id"]: item for item in profiles}
        by_revision = enrich_revision_evidence(revision_evidence, review_register, assignment_warnings, life_repairs)
        for trace in traces:
            polish = accepted_trace(by_original[trace["id"]], output / "reviewed-biographies")
            if polish:
                trace["stages"].extend(polish["stages"])
            trace["editorial_revision"] = by_revision[trace["id"]]
            if not trace["stages"] or not any(stage["stage_name"] == "prose" and stage["status"] == "validated" for stage in trace["stages"]):
                raise ValueError(trace["id"] + ": successful prose receipt missing")
            if any(stage["receipt"].get("model") != manifest["model"] or
                   stage["receipt"]["request"].get("model") != manifest["model"] or
                   stage["receipt"].get("response_model") != manifest["model"] for stage in trace["stages"]):
                raise ValueError(trace["id"] + ": unexpected model in stage receipt")
        evidence = {"status": "complete", "count": len(items), "model": manifest["model"],
            "population_contract_sha256": store.manifest["contract_sha256"],
            "population_acceptance_sha256": digest(population_acceptance),
            "sample_indices": store.manifest["biography_sample"]["indices"],
            "original_profiles_sha256": digest(profiles), "delivered_profiles_sha256": digest(revised),
            "statistical_values_unchanged": True, "editorial_review": editorial,
            "statistical_assignment_audit": assignment_audit,
            "life_reference_repairs": life_repair_evidence,
            "availability_and_origins_unchanged": True, "exact_receipt_model_verified": True,
            "export_status": export["export_status"], "export_acceptance_issues": export["acceptance_issues"],
            "note": "Completeness and exact population joins verified. Literary/content review is recorded separately.",
            "built_utc": datetime.now(timezone.utc).isoformat()}
        for trace in traces:
            write(population / "biography-traces" / (trace["id"] + ".json"), trace)
        bios = {"manifest": evidence, "items": [report_profile({**item,
            "editorial_revision": by_revision[item["id"]]}) for item in items]}
        write(population / "biographies.json", bios)
        write(output / "biography-join-acceptance.json", evidence)
        summary = store.summary()
        summary["age_by_registered_sex"] = store.crosstab("base.age", "base.sex", limit=1000)
        write(population / "summary.json", summary)
        write(frontend / "report-data.json", {"metadata": store.metadata(), "properties": store.properties(),
            "summary": summary, "biographies": bios, "delivery": evidence})
        return evidence
    finally:
        store.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/releases/v4")
    parser.add_argument("--frontend", type=Path, default=ROOT / "report_v4")
    args = parser.parse_args()
    print(json.dumps(attach(args.output, args.frontend), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
