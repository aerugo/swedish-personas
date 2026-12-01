"""Read-only offline probe of all nine archived broad48 context blocks.

Writes a new research result only; never imports a client constructor or sends a
request. The production representation and budget helpers are used unchanged.
"""
import argparse
import copy
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from rich_request_representation import VERSION, assistant_text, payload_text
from rich_request_budget import audit_request_budget, asset_hashes

RUN = ROOT / "artifacts/rich/gemma_v1_broad48_checkpoint"
DEFAULT_OUTPUT = Path(__file__).with_name("request_representation_all9_2026_11_29.json")
STRINGS = re.compile(r'"(?:[^"\\]|\\.)*"', re.DOTALL)
FENCE = re.compile(r'\A([ \t\r\n]*```(?:json)?[ \t]*\r?\n)(.*?)(\r?\n[ \t]*```[ \t\r\n]*)\Z',
                   re.IGNORECASE | re.DOTALL)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(value):
    return sha(json.dumps(value, ensure_ascii=False).encode("utf-8"))


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key: " + key)
        result[key] = value
    return result


def invalid_constant(value):
    raise ValueError("Invalid JSON constant: " + value)


def strict(text):
    return json.loads(text, object_pairs_hook=unique, parse_float=Decimal,
                      parse_constant=invalid_constant)


def typed_ordered(value):
    if isinstance(value, dict):
        return ("dict", [(key, typed_ordered(item)) for key, item in value.items()])
    if isinstance(value, list):
        return ("list", [typed_ordered(item) for item in value])
    return (type(value).__name__, value)


def outside_whitespace(text):
    """Independent lexical check, used only after strict JSON validation."""
    return re.sub(r'"(?:[^"\\]|\\.)*"|[ \t\r\n]+',
                  lambda match: match[0] if match[0].startswith('"') else '', text)


def probe():
    sources = {}

    def read(path):
        data = path.read_bytes()
        sources[str(path.relative_to(ROOT))] = sha(data)
        return json.loads(data)

    diagnosis = read(RUN / "failures_diagnosis.json")
    rows = read(RUN / "sampled.json")
    read(RUN / "manifest.json")
    assert len(diagnosis["cases"]) == 9
    cases = []
    for case in diagnosis["cases"]:
        ident, stage, attempt = case["id"], case["stage"], case["blocked_attempt"]
        folder = RUN / "stages" / ident
        path = folder / f"{stage}.budget{attempt}.json"
        saved = read(path)
        failure = read(folder / f"{stage}.failure{attempt}.json")
        if attempt > 1:
            read(folder / f"{stage}.attempt1.json")
        original = saved["request"]
        assert digest(original) == saved["request_sha256"]
        assert original["max_tokens"] == 8192
        client = SimpleNamespace(model=original["model"], url=saved["endpoint"],
            enable_thinking=original.get("chat_template_kwargs", {}).get("enable_thinking"),
            reasoning_effort=original.get("reasoning_effort"))
        before = audit_request_budget(client, original["messages"],
                                      original["temperature"], original["max_tokens"])
        assert before["request_sha256"] == saved["request_sha256"]
        assert before["estimated_prompt_tokens"] == saved["budget"]["estimated_prompt_tokens"]
        assert not before["dispatch_allowed"]
        represented = copy.deepcopy(original)
        initial = original["messages"][1]["content"]
        strict(initial)
        compact = payload_text(json.loads(initial))
        assert outside_whitespace(initial) == compact
        assert typed_ordered(strict(initial)) == typed_ordered(strict(compact))
        assert STRINGS.findall(initial) == STRINGS.findall(compact)
        represented["messages"][1]["content"] = compact
        assistant_checks = []
        for index, message in enumerate(original["messages"]):
            if message["role"] != "assistant":
                continue
            text = message["content"]
            result = assistant_text(text)
            represented["messages"][index]["content"] = result
            old_fence, new_fence = FENCE.fullmatch(text), FENCE.fullmatch(result)
            assert bool(old_fence) == bool(new_fence)
            old_body, new_body = text, result
            if old_fence:
                assert (old_fence[1], old_fence[3]) == (new_fence[1], new_fence[3])
                old_body, new_body = old_fence[2], new_fence[2]
            try:
                old_decoded, new_decoded = strict(old_body), strict(new_body)
            except ValueError as error:
                # The archived duplicate-key response must remain available in
                # full. Do not silently parse it with last-key-wins semantics.
                assert result == text
                decoded_check = None
                fallback = str(error)
            else:
                assert typed_ordered(old_decoded) == typed_ordered(new_decoded)
                assert outside_whitespace(old_body) == new_body
                decoded_check, fallback = True, None
            assert STRINGS.findall(text) == STRINGS.findall(result)
            assistant_checks.append({"message_index": index, "changed": result != text,
                "decoded_json_types_order_and_values_equal": decoded_check,
                "strict_decode_limitation": fallback,
                "invalid_text_preserved_exactly": result == text if fallback else None,
                "string_lexemes_preserved": True, "fence_present": bool(old_fence),
                "fence_prefix_suffix_preserved": True if old_fence else None,
                "before_text_sha256": sha(text.encode()), "after_text_sha256": sha(result.encode()),
                "characters_removed": len(text) - len(result)})
        unchanged_indices = [i for i, m in enumerate(original["messages"])
                             if i != 1 and m["role"] != "assistant"]
        assert all(represented["messages"][i] == original["messages"][i]
                   for i in unchanged_indices)
        settings = {k:v for k,v in original.items() if k != "messages"}
        assert settings == {k:v for k,v in represented.items() if k != "messages"}
        after = audit_request_budget(client, represented["messages"],
                                     original["temperature"], original["max_tokens"])
        assert after["request_sha256"] == digest(represented)
        assert before["max_tokens"] == after["max_tokens"] == 8192
        assert before["safety_reserve"] == after["safety_reserve"] == 64
        cases.append({"id": ident, "name": case["name"], "sample_index": case["sample_index"],
            "stage": stage, "attempt": attempt, "source_budget_path": str(path.relative_to(ROOT)),
            "source_row_file": str((RUN / "sampled.json").relative_to(ROOT)),
            "source_row_pointer": f"/{case['sample_index']}",
            "source_row_sha256": digest(rows[case["sample_index"]]),
            "archived_stage_input_sha256": saved["input_sha256"],
            "original_request_sha256": digest(original), "represented_request_sha256": digest(represented),
            "before": before, "after": after,
            "estimated_input_tokens_saved": before["estimated_prompt_tokens"] - after["estimated_prompt_tokens"],
            "preservation": {"decoded_initial_json_types_key_order_and_values_equal": True,
                "initial_json_nonwhitespace_lexemes_equal": True,
                "initial_string_lexemes_preserved": True,
                "initial_string_lexeme_count": len(STRINGS.findall(initial)),
                "system_text_and_all_feedback_exact": True, "unchanged_message_indices": unchanged_indices,
                "settings_exact": True, "messages_dropped": False, "assistant_checks": assistant_checks},
            "original_validation_errors": case["saved_validation_errors"],
            "cause_buckets": case["diagnosis"]["cause_buckets"],
            "original_failure_type": failure.get("failure_type", failure.get("error_type")),
            "dispatch_performed": False})

    sources.update(asset_hashes())
    for name in ("src/rich_request_representation.py", "src/inference_client.py",
                 str(Path(__file__).relative_to(ROOT))):
        sources[name] = sha((ROOT / name).read_bytes())
    assert all(sha((ROOT / path).read_bytes()) == expected for path, expected in sources.items())
    return {"status": "offline_preservation_and_budget_probe_complete", "created_utc": datetime.now(timezone.utc).isoformat(),
        "representation_version": VERSION, "run": str(RUN.relative_to(ROOT)),
        "method": "Apply production payload_text to the full initial JSON user payload and production assistant_text to saved assistant responses. Keep system, feedback, settings and 8192 output allowance exact. Recount the complete conversation with the current pinned production estimator.",
        "counts": {"requests": len(cases), "life_schema_retries": sum(c["stage"] == "life" for c in cases),
            "initial_writers": sum(c["stage"] == "prose" for c in cases),
            "originally_allowed": sum(c["before"]["dispatch_allowed"] for c in cases),
            "represented_allowed": sum(c["after"]["dispatch_allowed"] for c in cases),
            "inference_requests": 0, "original_artifacts_changed": 0},
        "cases": cases, "source_sha256": sources,
        "limits": ["This is an offline feasibility check, not a recovered response or proof of model behaviour equivalence.",
                   "The estimator is calibrated but not provider-exact, especially for retry conversations.",
                   "Original schema/family/source-reference errors remain unchanged; representation does not correct them.",
                   "Ali's duplicate-key assistant text cannot support a strict decoded-JSON comparison; it is retained byte-for-byte instead.",
                   "The two interrupted dispatches without receipts are excluded and must not be silently resubmitted.",
                   "These are existing development failures, not untouched evaluation examples or population estimates."]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    if args.output.resolve().is_relative_to(RUN.resolve()):
        raise SystemExit("Refusing to write inside the archived run")
    result = probe()
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"output": str(args.output), "counts": result["counts"],
        "budgets": [{"sample_index": c["sample_index"], "before": c["before"]["estimated_prompt_tokens"],
                     "after": c["after"]["estimated_prompt_tokens"], "headroom": c["after"]["estimated_headroom"]}
                    for c in result["cases"]]}))
