"""Independent readback of frozen factorial inputs and actual provider receipts."""
import argparse
import hashlib
import json
import re
import statistics
from collections import Counter
from pathlib import Path
from material_position_report import FIELDS


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False).encode()).hexdigest()


def parse_final_object(text):
    """Read one JSON object, permitting only its optional Markdown wrapper.

    Closing fences need not occupy their own line. Do not remove the final
    JSON line, search for a convenient interior object, or read reasoning.
    """
    stripped = text.strip()
    fenced = stripped.startswith("```")
    framing = {"markdown_fenced": fenced, "closing_fence_on_same_line": False}
    if fenced:
        opening = re.match(r"^```(?:json)?\s*", stripped, flags=re.I)
        if not stripped.endswith("```") or len(stripped) <= opening.end() + 3:
            raise ValueError("Missing or empty closing JSON fence")
        framing["closing_fence_on_same_line"] = not stripped[:-3].endswith(("\n", "\r"))
        stripped = stripped[opening.end():-3].strip()

    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate JSON key")
            result[key] = value
        return result

    value, end = json.JSONDecoder(object_pairs_hook=unique).raw_decode(stripped)
    if stripped[end:].strip() or not isinstance(value, dict):
        raise ValueError("Expected exactly one JSON object")
    return value, framing


def audit(run):
    run = Path(run).resolve()
    manifest, cases = read(run / "manifest.json"), read(run / "cases.json")
    for relative, expected in manifest["source_files"].items():
        assert sha(run / relative) == expected, relative
    readings, by_arm = [], {}
    expected_ids = [case["id"] for case in cases]
    assert len(expected_ids) == len(set(expected_ids)) == 4
    for arm in manifest["arms"]:
        rows = []
        for case in cases:
            ident = case["id"]
            source = read(run / "source_snapshot" / ident / "prose.attempt1.json")["receipt"]["request"]
            frozen = read(run / "requests" / arm / (ident + ".json"))
            reconstructed = dict(frozen)
            assert reconstructed.pop("chat_template_kwargs") == {"enable_thinking": manifest["enable_thinking"][arm]}
            assert reconstructed["temperature"] == manifest["temperatures"][arm]
            reconstructed["temperature"] = source["temperature"]
            assert digest(reconstructed) == digest(source), (ident, arm, "changed content or order")
            path = run / "arms" / arm / "stages" / ident / "prose.attempt1.json"
            if not path.exists():
                readings.append({"id": ident, "arm": arm, "received": False})
                continue
            envelope = read(path)
            receipt = envelope["receipt"]
            assert digest(receipt["request"]) == digest(frozen) == receipt["request_sha256"]
            assert envelope["input_sha256"] == digest(frozen)
            assert envelope["messages_sha256"] == digest(frozen["messages"])
            assert read(path.parent / "dispatch.json")["request_sha256"] == digest(frozen)
            assert len(list(path.parent.glob("prose.attempt*.json"))) == 1
            assert frozen["max_tokens"] == 8192
            assert receipt["model"] == frozen["model"] == "nvidia/google/gemma-4-31b-it"
            assert receipt["endpoint"] == "https://inference-api.nvidia.com/v1"
            raw = json.loads(receipt["raw_response"])
            assert raw == receipt["response"]
            assert receipt["usage"] == raw["usage"]
            message = raw["choices"][0]["message"]
            assert message["content"] == receipt["text"]
            usage = raw["usage"]
            assert raw["choices"][0]["finish_reason"] == "stop"
            assert usage["prompt_tokens"] + usage["completion_tokens"] == usage["total_tokens"]
            assert all(type(usage[k]) is int for k in ("prompt_tokens", "completion_tokens", "total_tokens"))
            assert 0 <= usage["completion_tokens"] <= frozen["max_tokens"]
            budget = read(path.parent / "context_budget.json")
            row = {"id": ident, "arm": arm, "received": True, "receipt_sha256": sha(path),
                   "finish_reason": raw["choices"][0]["finish_reason"],
                   "input_tokens": usage["prompt_tokens"], "output_tokens": usage["completion_tokens"],
                   "total_tokens": usage["total_tokens"],
                   "reasoning_tokens": (usage.get("completion_tokens_details") or {}).get("reasoning_tokens"),
                   "elapsed_seconds": receipt["elapsed_seconds"],
                   "request_sha256": receipt["request_sha256"],
                   "recorded_transport_errors": len(receipt.get("transport_errors", [])),
                   "estimated_prompt_tokens": budget["estimated_prompt_tokens"],
                   "actual_minus_estimated_prompt_tokens": usage["prompt_tokens"] - budget["estimated_prompt_tokens"],
                   "actual_context_headroom": 32768 - frozen["max_tokens"] - usage["prompt_tokens"]}
            assert type(row["reasoning_tokens"]) is int and 0 <= row["reasoning_tokens"] <= row["output_tokens"]
            assert row["actual_context_headroom"] >= 64
            profile_path = run / "arms" / arm / "profiles" / (ident + ".json")
            if profile_path.exists():
                p = read(profile_path)
                final, framing = parse_final_object(receipt["text"])
                accepted = read(path.parent / "prose.json")
                assert accepted["input_sha256"] == digest(frozen)
                assert accepted["result"] == final
                assert accepted["validation_attempts"] == [{"attempt": 1, "errors": []}]
                row["final_framing"] = framing
                assert set(final) == {"texter", "kunskaper", "intressen"}
                assert set(final["texter"]) == set(FIELDS.values())
                assert p["texts"] == {field: final["texter"][label] for field, label in FIELDS.items()}
                assert p["skills_and_expertise_list"] == final["kunskaper"]
                assert p["hobbies_and_interests_list"] == final["intressen"]
                original = read(run / "source_snapshot" / ident / "profile.json")
                for key in ("base", "initial_components", "selected_components", "life_record", "narrative_selection",
                            "work_record", "established_work", "entrypoint_plan"):
                    assert (key in p) == (key in original), (ident, arm, key, "presence changed")
                    assert p.get(key) == original.get(key), (ident, arm, key)
                row["text_field_count"] = len(p["texts"])
                row["text_words"] = sum(len(t.split()) for t in p["texts"].values())
                row["list_count"] = sum(isinstance(p.get(k), list) and bool(p[k]) for k in (
                    "skills_and_expertise_list", "hobbies_and_interests_list"))
                row["profile_sha256"] = sha(profile_path)
                assert row["text_field_count"] == 11 and row["list_count"] == 2
            rows.append(row)
            readings.append(row)
        by_arm[arm] = {"received_responses": len(rows),
                      **{k: sum(row[k] for row in rows) for k in ("input_tokens", "output_tokens", "total_tokens", "elapsed_seconds")},
                      "reported_reasoning_tokens": sum(row["reasoning_tokens"] for row in rows if isinstance(row["reasoning_tokens"], int)),
                      "median_text_words": statistics.median(row["text_words"] for row in rows if "text_words" in row) if any("text_words" in row for row in rows) else None}
        profiles_path = run / "arms" / arm / "profiles.jsonl"
        if profiles_path.exists():
            profiles = [json.loads(line) for line in profiles_path.read_text().splitlines() if line.strip()]
            assert [p["id"] for p in profiles] == expected_ids
            assert all(p == read(run / "arms" / arm / "profiles" / (p["id"] + ".json")) for p in profiles)
            by_arm[arm]["profiles_jsonl_sha256"] = sha(profiles_path)
    received = [row for row in readings if row["received"]]
    totals = {k: sum(row[k] for row in received) for k in (
        "input_tokens", "output_tokens", "total_tokens", "reasoning_tokens", "elapsed_seconds", "recorded_transport_errors")}
    summary = read(run / "summary.json")
    for audit_key, summary_key in (("input_tokens", "prompt_tokens"), ("output_tokens", "completion_tokens"),
                                   ("total_tokens", "total_tokens"), ("reasoning_tokens", "reported_reasoning_tokens")):
        assert totals[audit_key] == summary["new_writer_usage"][summary_key]
    assert len(received) == summary["new_writer_usage"]["responses"]
    framing_counts = Counter((row["final_framing"]["markdown_fenced"], row["final_framing"]["closing_fence_on_same_line"])
                             for row in received if "final_framing" in row)
    result = {"audit_passed": True, "cells": readings, "by_arm": by_arm,
              "totals": totals, "received_responses": len(received),
              "framing_counts": [{"markdown_fenced": k[0], "closing_fence_on_same_line": k[1], "count": n}
                                 for k, n in framing_counts.items()],
              "all_prompt_estimates_match_provider": all(row["actual_minus_estimated_prompt_tokens"] == 0 for row in received),
              "monetary_cost": None, "monetary_cost_note": "No verified hosted token price; usage reported instead.",
              "audit_code_sha256": sha(Path(__file__)),
              "source_snapshot_files_verified": len(manifest["source_files"]),
              "source_sha256": {"manifest.json": sha(run / "manifest.json"), "cases.json": sha(run / "cases.json")},
              "scope": "Actual requests differ only in the two declared settings; received data and unchanged source records verified. Missing responses are explicit. This is not literary, semantic or population acceptance. Internal reasoning is not displayed."}
    (run / "input_receipt_usage_audit.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"audit_passed": True, "received": len(received), "totals": totals,
                      "framing_counts": result["framing_counts"],
                      "all_prompt_estimates_match_provider": result["all_prompt_estimates_match_provider"],
                      "by_arm": by_arm}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", required=True)
    audit(parser.parse_args().run)
