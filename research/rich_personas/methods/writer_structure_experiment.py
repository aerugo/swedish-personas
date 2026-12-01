"""Frozen, one-attempt writer experiment; preparing never calls inference.

Declared fixed six, in dev05_connected16 zero-based order: 0,1,2,7,11,15
(Stig84, Julia11, Anton26, Anneli56, Jacob22, Caroline41). This covers
older, middle-aged, young-adult and child writing with different backgrounds.
The infant at index5 has no completed source life/prose: selecting that index
preserves it as source_unavailable, never substitutes another person.

Cheap design: prepare one candidate arm with --system-file and the same Gemma4
model; at most six provider requests. The saved baseline is observational and
may include prose retries. If a matched fresh control is warranted, prepare a
separate arm without --system-file: at most twelve calls total. One stochastic
output per cell does not identify a stable prompt effect. No model reviewer,
auto-selection, critique, life repair, resampling or prose rewriting is invoked.

Read all eleven fields across people as well as each complete portrait. Record
openings, endings, paragraph/sentence patterns, repeated rhetorical sequences,
and whether recurring topics develop rather than repeat. Judge specificity,
ordinary relationships/processes, factual scope and natural Swedish directly;
neither longer text nor lexical variety constitutes a richness pass. Inherited
source defects remain visible. Writer-only results cannot validate the upstream
life generator, especially its often religion-heavy cultural-background tags.

Prepare:
  python3 research/rich_personas/methods/writer_structure_experiment.py \
    --run artifacts/rich/dev05_connected16 --indices 0,1,2,7,11,15 \
    --system-file /path/to/candidate-system.txt --output /path/to/new-arm
Execute the same command with --execute --key-file /path/to/key.

Exact first-attempt user message bytes are kept as a JSON string: no context
projection or reconstruction using current production code. The original
request, source profile, candidates, life/stage receipts and source failures
are copied byte-for-byte and hashed before execution. Only model and system
message can differ. A changed source/prompt/code requires a different output.
Each requested index remains in the manifest and summary, including unavailable
or failed cases. A started request without a saved receipt is never retried on
resume: its provider outcome is unknown. Transport also has exactly one attempt.
"""
import argparse
import copy
import hashlib
import json
import math
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from inference_client import NVIDIA_URL, NoRedirect, credential_redactor, read_key

VERSION = "writer-structure-experiment-0.1"
DEFAULT_MODEL = "nvidia/google/gemma-4-31b-it"
DEFAULT_INDICES = "0,1,2,7,11,15"
FIELDS = ("persona", "cultural_background", "professional_persona", "skills_and_expertise",
          "hobbies_and_interests", "career_goals_and_ambitions", "sports_persona", "arts_persona",
          "travel_persona", "culinary_persona", "healthcare_persona")


def raw_hash(raw):
    return hashlib.sha256(raw).hexdigest()


def digest(value):
    return raw_hash(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode())


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_bytes(json_bytes(value))
    temporary.replace(path)


def freeze_bytes(path, raw):
    """Never overwrite a different snapshot, including on resume."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("xb") as stream:
            stream.write(raw)
    except FileExistsError:
        if path.read_bytes() != raw:
            raise ValueError("Frozen artifact changed; use a new output directory: " + str(path))


def parse_indices(text):
    try:
        values = [int(s.strip()) for s in text.split(",")]
    except (ValueError, AttributeError):
        raise ValueError("--indices must contain comma-separated zero-based integers")
    if not values or min(values) < 0 or len(values) != len(set(values)):
        raise ValueError("Indices must be nonnegative, nonempty and unique")
    return values


def parse_prose(text):
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.I)
        text = re.sub(r"\s*```$", "", text)
    value = json.loads(text)
    if not isinstance(value, dict):
        raise ValueError("Expected a JSON object")
    return value


def validate_prose(value):
    """Shape only, matching the production eleven-field minimum; no style score."""
    if not isinstance(value, dict) or not isinstance(value.get("texts"), dict) or set(value["texts"]) != set(FIELDS):
        return ["Expected exactly all eleven text fields"]
    errors = ["Empty or skeletal field: " + k for k, v in value["texts"].items()
              if not isinstance(v, str) or len(v.split()) < 8]
    for key in ("skills_and_expertise_list", "hobbies_and_interests_list"):
        items = value.get(key)
        if not isinstance(items, list) or not items or not all(isinstance(x, str) and x.strip() for x in items):
            errors.append("Missing concrete list: " + key)
    return errors


def text_diagnostics(texts):
    """Descriptive reading aid only: no threshold, pass, ranking or rewrite."""
    result = {}
    for field in FIELDS:
        text = texts.get(field, "") if isinstance(texts, dict) else ""
        if not isinstance(text, str):
            text = ""
        sentences = [s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s]
        result[field] = {"words": len(text.split()), "characters": len(text),
                         "paragraphs": len([p for p in re.split(r"\n\s*\n", text) if p.strip()]),
                         "rough_sentence_count": len(sentences),
                         "opening_sentence": sentences[0] if sentences else "",
                         "closing_sentence": sentences[-1] if sentences else ""}
    return result


def _json(raw):
    return json.loads(raw.decode("utf-8"))


def _check_request(request, profile, selected, sampled):
    errors = []
    if not isinstance(request, dict):
        return ["Source first prose receipt has no request object"], None
    if set(request) != {"model", "messages", "temperature", "max_tokens", "stream"}:
        errors.append("Unreviewed source request shape; do not silently drop provider parameters")
    messages = request.get("messages")
    if (not isinstance(messages, list) or len(messages) != 2 or
        [m.get("role") if isinstance(m, dict) else None for m in messages] != ["system", "user"] or
        not all(isinstance(m.get("content"), str) for m in messages)):
        return errors + ["Need the original two-message prose.attempt1 request, not a repair conversation"], None
    try:
        payload = json.loads(messages[1]["content"])
    except (ValueError, TypeError):
        return errors + ["Source writer user message is not a JSON payload"], None
    if not isinstance(payload, dict):
        return errors + ["Source writer payload is not an object"], None
    if set(payload.get("field_names", [])) != set(FIELDS):
        errors.append("Source writer payload does not request the eleven expected fields")
    if payload.get("life_record") != profile.get("life_record") or not isinstance(profile.get("life_record"), dict):
        errors.append("Source profile and initial writer request do not share the exact life record")
    if selected != profile.get("selected_components"):
        errors.append("Selected candidate components differ from source profile")
    compact = payload.get("components", {}).get("items", []) if isinstance(payload.get("components"), dict) else []
    identity_fields = ("id", "value", "origin", "unit", "reference_period")
    if (not isinstance(compact, list) or not all(isinstance(a, dict) for a in compact) or
        [{k: a.get(k) for k in identity_fields} for a in compact] !=
        [{k: a.get(k) for k in identity_fields} for a in selected]):
        errors.append("Source writer components differ from the saved selected assignments")
    if not isinstance(payload.get("base"), dict) or any(payload["base"].get(k) != sampled["base"].get(k) for k in ("name", "age")):
        errors.append("Source writer base name/age differ from sampled row")
    temperature, maximum = request.get("temperature"), request.get("max_tokens")
    if (type(temperature) not in (int, float) or not math.isfinite(temperature) or
        type(maximum) is not int or maximum < 1 or request.get("stream") is not False):
        errors.append("Invalid or unreviewed source generation parameters")
    return errors, payload


def prepare_run(run, output, indices, system_file=None, model=DEFAULT_MODEL):
    """Freeze exact inputs without reading a key or constructing a network client."""
    run, output = Path(run).resolve(), Path(output).resolve()
    if output == run or run in output.parents or output in run.parents:
        raise ValueError("Output must be separate from, and not contain, the source run")
    if not model or not isinstance(model, str):
        raise ValueError("Model must be a nonempty string")
    source_files = {}

    def read(relative, required=True):
        path = run / relative
        if not path.exists() and not required:
            return None
        raw = path.read_bytes()
        source_files[str(relative)] = raw
        return raw

    sampled = _json(read("sampled.json"))
    source_manifest = _json(read("manifest.json"))
    read("registry.json")
    for name in ("failure_events.jsonl", "summary.json", "editorial_reading.json", "life_tag_guard_audit_v1.json"):
        read(name, required=False)
    if (not indices or len(indices) != len(set(indices)) or
        any(type(i) is not int or i < 0 or i >= len(sampled) for i in indices)):
        raise ValueError("Requested indices must be unique and present in sampled.json")
    new_system_raw = Path(system_file).read_bytes() if system_file else None
    new_system = new_system_raw.decode("utf-8") if new_system_raw is not None else None
    if new_system is not None and not new_system.strip():
        raise ValueError("System prompt must not be empty")
    cases = []
    for index in indices:
        row = sampled[index]
        ident = row["id"]
        if not re.fullmatch(r"[a-fA-F0-9]{16,64}", ident):
            raise ValueError("Unreviewed source person ID")
        case = {"index": index, "id": ident, "name": row["base"]["name"], "age": row["base"]["age"],
                "sampled_row_sha256": digest(row), "status": "source_unavailable", "source_errors": []}
        folder = run / "stages" / ident
        if folder.exists():
            for path in sorted(folder.glob("*.json")):
                read(path.relative_to(run))
        profile_raw = read(Path("profiles") / (ident + ".json"), required=False)
        source_request_path = "stages/" + ident + "/prose.attempt1.json"
        candidates_path = "stages/" + ident + "/candidates.json"
        if profile_raw is None:
            case["source_errors"].append("No completed source profile; no new life generation or replacement case")
        if source_request_path not in source_files:
            case["source_errors"].append("No original first-attempt writer receipt")
        if candidates_path not in source_files:
            case["source_errors"].append("No saved selected candidate components")
        if not case["source_errors"]:
            try:
                profile = _json(profile_raw)
                candidates = _json(source_files[candidates_path])
                choice = candidates["selected"]
                selected = candidates[choice]
                if choice not in {"original", "edited"} or not isinstance(selected, list):
                    raise ValueError("Unreviewed candidate selection shape")
                receipt = _json(source_files[source_request_path])["receipt"]
                errors, payload = _check_request(receipt.get("request"), profile, selected, row)
                if receipt.get("request_sha256") != raw_hash(json.dumps(receipt.get("request"), ensure_ascii=False).encode()):
                    errors.append("Source receipt wire-request hash does not match its recorded request")
                case["source_errors"].extend(errors)
                case.update(source_profile_sha256=raw_hash(profile_raw), selected_components_sha256=digest(selected),
                            life_record_sha256=digest(profile.get("life_record")), selected_candidate=choice,
                            baseline_texts=profile.get("texts", {}),
                            baseline_shape_errors=validate_prose(profile),
                            baseline_diagnostics=text_diagnostics(profile.get("texts", {})),
                            source_first_prose_attempt=source_request_path,
                            source_first_request_sha256=digest(receipt.get("request")),
                            source_writer_model=receipt.get("request", {}).get("model"),
                            source_profile_status=profile.get("assessment_status", "not_stated"),
                            source_life_audit=profile.get("life_audit"))
                if not errors:
                    request = copy.deepcopy(receipt["request"])
                    request["model"] = model
                    if new_system is not None:
                        request["messages"][0]["content"] = new_system
                    case.update(status="ready", request=request, request_sha256=digest(request),
                                wire_request_sha256=raw_hash(json.dumps(request, ensure_ascii=False).encode()),
                                original_user_content_sha256=raw_hash(request["messages"][1]["content"].encode()),
                                payload_semantic_sha256=digest(payload),
                                source_system_content_sha256=raw_hash(receipt["request"]["messages"][0]["content"].encode()),
                                source_endpoint=receipt.get("endpoint"))
            except (KeyError, TypeError, ValueError, AttributeError) as error:
                case["source_errors"].append("Source input cannot be safely reused: " + str(error))
                case["status"] = "source_unavailable"
                case.pop("request", None)
        cases.append(case)
    code = {"experiment.py": Path(__file__).read_bytes(), "inference_client.py": (ROOT / "src/inference_client.py").read_bytes()}
    manifest = {"version": VERSION, "experiment": "writer-only-frozen-inputs", "declared_before_inference": True,
        "source_run": str(run), "source_manifest": source_manifest, "indices": indices, "ids": [c["id"] for c in cases],
        "model": model, "endpoint": NVIDIA_URL, "max_attempts": 1, "max_transport_attempts": 1,
        "cases_sha256": digest(cases), "system_mode": "replacement" if new_system is not None else "original_first_attempt",
        "replacement_system_sha256": raw_hash(new_system_raw) if new_system_raw is not None else None,
        "source_file_sha256": {p: raw_hash(raw) for p, raw in sorted(source_files.items())},
        "execution_code_sha256": {p: raw_hash(raw) for p, raw in code.items()},
        "source_run_missing_profile_ids": [r["id"] for r in sampled if not (run / "profiles" / (r["id"] + ".json")).exists()],
        "field_names": list(FIELDS), "maximum_provider_requests": sum(c["status"] == "ready" for c in cases),
        "comparison_limit": "Development cases, one output each. Saved final baseline may include retries; it is not a fresh matched control. Input defects remain inherited; no claim that writer changes repair life generation.",
        "reading_policy": "Manual full eleven-field comparison, including cross-person structure and within-person richness. Diagnostics are descriptive, never selection or rewrite gates."}
    if output.exists() and any(output.iterdir()) and not (output / "manifest.json").exists():
        raise ValueError("Output is nonempty without an experiment manifest; use a new directory")
    freeze_bytes(output / "manifest.json", json_bytes(manifest))
    freeze_bytes(output / "cases.json", json_bytes(cases))
    for path, raw in source_files.items():
        freeze_bytes(output / "source_snapshot" / path, raw)
    for path, raw in code.items():
        freeze_bytes(output / "code_snapshot" / path, raw)
    if new_system_raw is not None:
        freeze_bytes(output / "system.txt", new_system_raw)
    for case in cases:
        if case["status"] == "ready":
            freeze_bytes(output / "requests" / (case["id"] + ".json"), json_bytes(case["request"]))
    return manifest, cases


def one_request(request, key_file, timeout=240):
    """Exactly one HTTP attempt, including errors. Never return credentials."""
    key = read_key(key_file)
    redact = credential_redactor(key)
    raw = json.dumps(request, ensure_ascii=False).encode()
    started = time.time()
    receipt = {"endpoint": NVIDIA_URL, "request": request, "request_sha256": raw_hash(raw),
               "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(started)), "transport_attempts": 1}
    try:
        req = urllib.request.Request(NVIDIA_URL + "/chat/completions", raw,
            {"Content-Type": "application/json", "Authorization": "Bearer " + key})
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=timeout) as response:
            response_text = response.read().decode("utf-8")
        receipt["raw_response"] = redact(response_text)
        data = redact(json.loads(response_text))
        receipt["response"] = data
        receipt["text"] = data["choices"][0]["message"]["content"]
        if not isinstance(receipt["text"], str):
            raise ValueError("Response content is not text")
        receipt["usage"] = data.get("usage", {})
    except urllib.error.HTTPError as error:
        receipt["error"] = {"type": "http", "status": error.code, "detail": redact(error.read().decode("utf-8", "replace"))}
    except Exception as error:
        receipt["error"] = {"type": type(error).__name__, "detail": redact(str(error))}
    receipt["elapsed_seconds"] = round(time.time() - started, 3)
    return redact(receipt)


def execute_case(case, output, key_file=None, transport=one_request):
    """Resume only preserved receipts/results; a lost outcome is never resent."""
    output = Path(output)
    result_path = output / "results" / (case["id"] + ".json")
    if result_path.exists():
        saved = json.loads(result_path.read_text())
        if saved.get("case_sha256") != digest(case):
            raise ValueError("Saved result belongs to different frozen inputs")
        if saved.get("receipt_sha256"):
            receipt_path = output / "attempts" / case["id"] / "receipt.json"
            if not receipt_path.exists() or raw_hash(receipt_path.read_bytes()) != saved["receipt_sha256"]:
                raise ValueError("Saved receipt changed after result creation")
        return saved
    result = {"id": case["id"], "index": case["index"], "case_sha256": digest(case),
              "status": case["status"], "source_errors": case["source_errors"],
              "manual_review_pending": True, "automatically_selected": False}
    if case["status"] != "ready":
        write_json(result_path, result)
        return result
    folder = output / "attempts" / case["id"]
    request_path = output / "requests" / (case["id"] + ".json")
    if (not request_path.exists() or json.loads(request_path.read_text()) != case["request"] or
        case["request_sha256"] != digest(case["request"])):
        raise ValueError("Prepared request differs from the frozen case")
    folder.mkdir(parents=True, exist_ok=True)
    receipt_path, start_path = folder / "receipt.json", folder / "started.json"
    if receipt_path.exists():
        receipt = json.loads(receipt_path.read_text())
        if receipt.get("request") != case["request"]:
            raise ValueError("Saved receipt belongs to another request")
    else:
        try:
            with start_path.open("x") as stream:
                json.dump({"case_sha256": digest(case), "request_sha256": case["request_sha256"]}, stream)
        except FileExistsError:
            result.update(status="interrupted_unknown_provider_outcome", error="A request was started without a saved receipt; not resent on resume")
            write_json(result_path, result)
            return result
        receipt = transport(case["request"], key_file)
        write_json(receipt_path, receipt)
    if receipt.get("request") != case["request"]:
        raise ValueError("Provider receipt does not contain the exact frozen request")
    result.update(usage=receipt.get("usage", {}), elapsed_seconds=receipt.get("elapsed_seconds"),
                  receipt_sha256=raw_hash(receipt_path.read_bytes()),
                  baseline_texts=case["baseline_texts"], baseline_diagnostics=case["baseline_diagnostics"])
    if "error" in receipt:
        result.update(status="transport_failed", error=receipt["error"])
    else:
        try:
            value = parse_prose(receipt["text"])
            errors = validate_prose(value)
            result.update(status="shape_failed" if errors else "completed_unreviewed",
                          result=value, validation_errors=errors, diagnostics=text_diagnostics(value.get("texts", {})))
        except (ValueError, TypeError, KeyError) as error:
            result.update(status="shape_failed", validation_errors=[str(error)])
    write_json(result_path, result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--indices", default=DEFAULT_INDICES)
    parser.add_argument("--system-file", type=Path)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--max-attempts", type=int, choices=(1,), default=1)
    parser.add_argument("--workers", type=int, choices=(1, 2), default=2)
    parser.add_argument("--key-file", type=Path)
    parser.add_argument("--execute", action="store_true", help="Otherwise prepare and freeze inputs only; no key is read")
    args = parser.parse_args()
    manifest, cases = prepare_run(args.run, args.output, parse_indices(args.indices), args.system_file, args.model)
    if not args.execute:
        print(json.dumps({"prepared_n": len(cases), "ready_n": manifest["maximum_provider_requests"],
                          "source_unavailable": [c["id"] for c in cases if c["status"] != "ready"], "inference_requests": 0}))
        return
    if not args.key_file:
        parser.error("--execute requires --key-file; preparation has completed")
    results = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(execute_case, c, args.output, args.key_file): c for c in cases}
        for future in as_completed(futures):
            case = futures[future]
            try:
                results.append(future.result())
            except Exception as error:
                results.append({"id": case["id"], "index": case["index"], "status": "execution_error",
                                "error": str(error), "manual_review_pending": True})
    order = {c["id"]: i for i, c in enumerate(cases)}
    results.sort(key=lambda r: order[r["id"]])
    summary = {"version": VERSION, "expected_n": len(cases),
               "completed_n": sum(r["status"] == "completed_unreviewed" for r in results),
               "cases": [{k: r.get(k) for k in ("id", "index", "status", "source_errors", "validation_errors", "error")} for r in results],
               "usage": {k: sum(r.get("usage", {}).get(k, 0) or 0 for r in results)
                         for k in ("prompt_tokens", "completion_tokens", "total_tokens")},
               "maximum_provider_requests": manifest["maximum_provider_requests"],
               "manual_comparison_pending": True, "automatically_selected": False,
               "limit": manifest["comparison_limit"]}
    write_json(args.output / "summary.json", summary)
    print(json.dumps({"completed_n": summary["completed_n"], "expected_n": len(cases),
                      "statuses": [r["status"] for r in results]}))
    if summary["completed_n"] != len(cases):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
