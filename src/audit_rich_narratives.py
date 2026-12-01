"""Read-only diagnostics for completed rich-persona runs; no quality verdicts.

Usage: python src/audit_rich_narratives.py --run artifacts/rich/RUN
Lexical matches locate wording. They do not identify traits, diagnose people or
verify the meaning of claims. Major-attribute logs are model declarations, not a
complete semantic audit of the prose.
"""
import argparse
import hashlib
import json
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path

from grounded_population import FIELDS

PHRASES = {
    "vardcentral": r"\bvårdcentral\w*",
    "grew_up": r"\bväxte upp\b",
    "spreads_safety_joy": r"\b(?:sprider|skapar) (?:trygghet|glädje)\b",
    "life_journey": r"\b(?:vandrar genom livet|livsresa)\b",
    "competence_praise": r"\b(?:besitter|utmärker sig|inspiration för|enastående)\b",
    "enough_ending": r"\b(?:det räcker för|och det räcker)\b",
}


def texts_of(row):
    for key in ("texts", "fields", "final_output", "output"):
        value = row.get(key)
        if isinstance(value, dict) and any(field in value for field in FIELDS):
            return value
    return row


def row_id(row):
    return str(row.get("uuid", row.get("id", row.get("case_id", ""))))


def words(text):
    return re.findall(r"[^\W_]+(?:[-’'][^\W_]+)*", text.casefold(), re.UNICODE)


def repeated_ngrams(rows, size=5):
    """Count n-gram windows also present in another person; within-person reuse excluded."""
    occurrences, owners = [], defaultdict(set)
    for row in rows:
        rid = row_id(row)
        for field in FIELDS:
            tokens = words(texts_of(row).get(field, ""))
            for i in range(len(tokens) - size + 1):
                gram = tuple(tokens[i:i + size])
                owners[gram].add(rid)
                occurrences.append((rid, field, gram))
    repeated = [entry for entry in occurrences if len(owners[entry[2]]) > 1]
    counts = Counter(entry[2] for entry in repeated)
    return {"definition": f"Fraction of all {size}-word windows occurring in at least two different people; includes supported factual wording.",
            "window_count": len(occurrences), "repeated_window_count": len(repeated),
            "repeated_window_fraction": len(repeated) / len(occurrences) if occurrences else None,
            "common": [{"phrase": " ".join(gram), "occurrences": count, "people": len(owners[gram])}
                       for gram, count in counts.most_common(20)],
            "interpretation": "Diagnostic only. A small sample and shared official categories differ from a 100,000-person corpus; no direct release-rate comparison."}



def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def material_observation(profile):
    """Count declared material and plans, without judging text or executing stages."""
    notes = profile.get("life_record", {}).get("details", [])
    plan = profile.get("entrypoint_plan")
    work = profile.get("work_record")
    result = {"life_note_count": len(notes),
              "life_note_words": sum(len(note.get("text", "").split()) for note in notes),
              "marked_entrypoint_notes": sum(note.get("entrypoint_candidate") is True for note in notes),
              "entrypoint": None, "work": None}
    if isinstance(plan, dict):
        selected = plan.get("selected")
        result["entrypoint"] = {"status": plan.get("status", "status_missing"),
                                "candidate_count": len(plan.get("candidate_ids", [])),
                                "candidate_ids": plan.get("candidate_ids", []),
                                "selected_detail_id": selected.get("detail_id") if isinstance(selected, dict) else None,
                                "target_field": plan.get("target_field")}
    if isinstance(work, dict):
        tasks = (work.get("work") or {}).get("tasks", [])
        result["work"] = {"status": work.get("status", "status_missing"),
                          "origin": work.get("origin"), "occupation_code": work.get("occupation_code"),
                          "task_count": len(tasks),
                          "share_percent_total": sum(t.get("share_percent", 0) for t in tasks)}
    return result


def material_process(profiles, manifest):
    """Optional additive diagnostics; legacy runs retain their earlier shape."""
    enabled = (manifest.get("life_material_mode") == "concrete-notes" or bool(manifest.get("prelife_work"))
               or any("entrypoint_plan" in p or "work_record" in p for p in profiles))
    if not enabled:
        return None, {}
    people = {p["id"]: material_observation(p) for p in profiles}
    observations = list(people.values())
    notes = [r["life_note_count"] for r in observations]
    openings = [r["entrypoint"] for r in observations if r["entrypoint"] is not None]
    work = [r["work"] for r in observations if r["work"] is not None]
    return {"scope": "Saved profiles only. Counts describe stored records and instructions, not quality, retention or population frequency.",
            "life_material_mode": manifest.get("life_material_mode", "not_declared"),
            "life_notes": {"total": sum(notes), "median": statistics.median(notes) if notes else None,
                           "minimum": min(notes) if notes else None, "maximum": max(notes) if notes else None,
                           "total_words": sum(r["life_note_words"] for r in observations)},
            "background_entrypoints": {
                "enabled": manifest.get("life_material_mode") == "concrete-notes" or bool(openings),
                "plans": len(openings), "missing_plans": len(observations) - len(openings),
                "marked_note_count": sum(r["marked_entrypoint_notes"] for r in observations),
                "candidate_count": sum(r["candidate_count"] for r in openings),
                "statuses": dict(Counter(r["status"] for r in openings))},
            "work": {"enabled": bool(manifest.get("prelife_work")) or bool(work),
                     "records": len(work), "missing_records": len(observations) - len(work),
                     "statuses": dict(Counter(r["status"] for r in work)),
                     "task_count": sum(r["task_count"] for r in work)}}, people


def diagnostics(run):
    run = Path(run)
    manifest = read(run / "manifest.json")
    profiles = [json.loads(line) for line in (run / "profiles.jsonl").read_text().splitlines() if line.strip()]
    ids = [p["id"] for p in profiles]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate person IDs")
    rows, scores, origins = [], Counter(), Counter()
    mentions = defaultdict(list)
    for p in profiles:
        texts = p["texts"]
        counts = {f: len(texts.get(f, "").split()) for f in FIELDS}
        for tag, pattern in PHRASES.items():
            for field in FIELDS:
                for match in re.finditer(pattern, texts.get(field, ""), re.IGNORECASE):
                    mentions[tag].append({"id": p["id"], "field": field,
                                          "quote": match.group(), "start": match.start()})
        attributes = p["life_record"].get("major_attributes", [])
        origins.update(a["origin"] for a in attributes)
        score = (p.get("believability") or {}).get("score")
        if score is not None:
            scores[str(score)] += 1
        initial = {a["id"]: a["value"] for a in p["initial_components"]}
        selected = {a["id"]: a["value"] for a in p["selected_components"]}
        changed = [k for k in sorted(set(initial) | set(selected)) if initial.get(k) != selected.get(k)]
        rows.append({"id": p["id"], "name": p["life_record"]["preferred_name"], "age": p["base"]["age"],
                     "word_counts": counts, "total_words": sum(counts.values()),
                     "populated_fields": sum(v > 0 for v in counts.values()),
                     "life_details": len(p["life_record"]["details"]),
                     "believability_score": score, "editor_invoked": p.get("editor_invoked"),
                     "changed_component_ids": changed,
                     "declared_model_major_attributes": [a for a in attributes if a["origin"] == "model_prior_assignment"],
                     "texts_sha256": hashlib.sha256(json.dumps(texts, ensure_ascii=False, sort_keys=True).encode()).hexdigest()})
    usage = defaultdict(lambda: {"requests_with_receipts": 0, "prompt_tokens": 0,
                                 "completion_tokens": 0, "total_tokens": 0, "summed_request_seconds": 0.0})
    usage_by_execution = {kind: {"requests_with_receipts": 0, "prompt_tokens": 0,
                                "completion_tokens": 0, "total_tokens": 0}
                          for kind in ("new_inference", "reused_receipts")}
    for path in sorted((run / "stages").glob("*/*.attempt*.json")):
        stage = path.name.split(".attempt")[0]
        envelope = read(path)
        receipt = envelope.get("receipt", {})
        execution = usage_by_execution["reused_receipts" if envelope.get("reused_from") else "new_inference"]
        execution["requests_with_receipts"] += 1
        bucket = usage[stage]
        bucket["requests_with_receipts"] += 1
        for key in ("prompt_tokens", "completion_tokens", "total_tokens"):
            bucket[key] += receipt.get("usage", {}).get(key, 0)
            execution[key] += receipt.get("usage", {}).get(key, 0)
        bucket["summed_request_seconds"] += receipt.get("elapsed_seconds", 0)
    for bucket in usage.values():
        bucket["summed_request_seconds"] = round(bucket["summed_request_seconds"], 3)
    totals = {key: sum(v[key] for v in usage.values()) for key in
              ("requests_with_receipts", "prompt_tokens", "completion_tokens", "total_tokens")}
    process, process_people = material_process(profiles, manifest)
    if process is not None:
        for row in rows:
            row["material_process"] = process_people[row["id"]]
    result = {"version": "rich-narrative-diagnostics-0.3" if process is not None else "rich-narrative-diagnostics-0.2", "n": len(profiles), "expected_n": manifest["n"],
            "all_people_accounted_for": len(profiles) == manifest["n"],
            "input_hashes": {name: file_hash(run / name) for name in ("manifest.json", "profiles.jsonl", "sampled.json")},
            "audit_code_sha256": file_hash(__file__), "recipe": manifest["recipe"],
            "word_count_definition": "Whitespace-separated words, summed across the eleven text fields; same as HTML report.",
            "median_words": statistics.median(r["total_words"] for r in rows) if rows else None,
            "populated_fields": sum(r["populated_fields"] for r in rows),
            "believability_scores": dict(scores), "editor_invocations": sum(r["editor_invoked"] is True for r in rows),
            "people_with_changed_components": sum(bool(r["changed_component_ids"]) for r in rows),
            "declared_major_attribute_origins": dict(origins),
            "people_with_declared_model_major_attributes": sum(bool(r["declared_model_major_attributes"]) for r in rows),
            "phrase_patterns": PHRASES,
            "phrase_hits": {tag: {"people": len({m["id"] for m in mentions[tag]}), "matches": mentions[tag]} for tag in PHRASES},
            "cross_person_five_word_repetition": repeated_ngrams(profiles),
            "usage_by_stage": dict(usage), "usage_total": totals,
            "usage_by_execution": usage_by_execution, "people": rows,
            "limits": ["No statistical or prose-quality acceptance is inferred from these diagnostics.",
                       "Lexical matches include negation and harmless wording; absence is not proof of absence of a trait or style defect.",
                       "Declared major-attribute origins are self-reports by the generator. Undeclared additions, false provenance and semantic changes require reading.",
                       "Usage covers saved response receipts, including validation retries. Provider processing without a saved response may be missing. Summed request seconds are not wall time or a price.",
                       "usage_total and usage_by_stage include archived replayed receipts. Only usage_by_execution.new_inference counts responses newly obtained in this run.",
                       "Classifier ratings concern the input components before writing, not the finished biography."]}
    if process is not None:
        result["material_process"] = process
        result["limits"].extend([
            "Life-note and opening-candidate counts are mechanical. More notes or a selected opening do not establish richer prose, substantive variety, or retention of history.",
            "Opening candidates are model annotations; a logged selection does not verify the annotation's meaning or whether the writer followed it. Missing plans differ from explicit no_eligible_candidate outcomes.",
            "Work statuses are saved stage results, not semantic acceptance. Missing work does not imply unemployment. Work task choices and time shares are fictional, not measured weekly activity frequencies.",
            "Per-person material and work counts cover completed profiles only. Stage receipts may also cover attempts for people whose profiles did not complete; reused receipts remain separated in usage_by_execution."])
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run", type=Path, required=True)
    args = ap.parse_args()
    result = diagnostics(args.run)
    target = args.run / "narrative_diagnostics.json"
    if target.exists() and read(target) != result:
        raise ValueError("Preserve the earlier diagnostics; inputs or audit code changed")
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("n", "median_words", "populated_fields", "believability_scores", "editor_invocations", "usage_total")}))


if __name__ == "__main__":
    main()
