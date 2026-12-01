"""Two bounded hosted-mode requests; no retries, biography or production edits."""
import argparse
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from inference_client import NVIDIA_URL, NoRedirect, credential_redactor, read_key

VERSION = "gemma-explicit-mode-probe-0.1"
MODEL = "nvidia/google/gemma-4-31b-it"
MAX_TOKENS = 1024
TEMPERATURE = 0.7
ARMS = ("false", "true")
MESSAGES = [
    {"role": "system", "content": "Svara på svenska. Följ det begärda svarsformatet."},
    {"role": "user", "content": (
        "En förening har 24 lådor med 18 biljetter i varje låda. Biljetterna i fem hela lådor används. "
        "Sedan tillkommer 27 lösa biljetter. De återstående biljetterna delas lika mellan sju grupper; "
        "varje grupp ska få ett helt antal biljetter. Hur många får varje grupp och hur många blir över? "
        'Svara bara med ett JSON-objekt med nycklarna "biljetter_per_grupp" och "over", och heltal som värden.')},
]
EXPECTED = {"biljetter_per_grupp": 52, "over": 5}


def digest(data):
    return hashlib.sha256(json.dumps(data, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode()).hexdigest()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_once(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as handle:
        handle.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def request_for(arm):
    return {"model": MODEL, "messages": MESSAGES, "temperature": TEMPERATURE,
            "max_tokens": MAX_TOKENS, "stream": False,
            "chat_template_kwargs": {"enable_thinking": arm == "true"}}


def prepare(output):
    assert NVIDIA_URL == "https://inference-api.nvidia.com/v1"
    if output.exists():
        raise ValueError("Output directory already exists; inspect it rather than replacing receipts")
    requests = {arm: request_for(arm) for arm in ARMS}
    assert {k: v for k, v in requests["false"].items() if k != "chat_template_kwargs"} == {
        k: v for k, v in requests["true"].items() if k != "chat_template_kwargs"}
    sources = {"runner.py": Path(__file__), "inference_client.py": ROOT / "src/inference_client.py"}
    manifest = {"recipe": VERSION, "scope": "research-only hosted capability probe; no biographies",
                "endpoint": NVIDIA_URL, "model": MODEL, "arms": list(ARMS),
                "temperature": TEMPERATURE, "max_tokens": MAX_TOKENS, "max_requests": 2,
                "retries": 0, "only_changed_field": "chat_template_kwargs.enable_thinking",
                "requests_sha256": digest(requests), "expected_final_json": EXPECTED,
                "code_sha256": {name: sha(path) for name, path in sources.items()},
                "activation_criterion": "Reasoning token accounting or structured reasoning output; HTTP200 alone is insufficient.",
                "unknown_dispatch_policy": "Stop and inspect; never automatically redispatch an incomplete attempt.",
                "reasoning_text_printed": False}
    write_once(output / "manifest.json", manifest)
    write_once(output / "requests.json", requests)
    for name, path in sources.items():
        target = output / "code_snapshot" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as handle:
            handle.write(path.read_bytes())
    print(json.dumps({"prepared": 2, "inference_requests": 0, "max_tokens_each": MAX_TOKENS}))


def metadata(receipt):
    response = receipt.get("response")
    response = response if isinstance(response, dict) else {}
    choices = response.get("choices")
    choice = choices[0] if isinstance(choices, list) and choices and isinstance(choices[0], dict) else {}
    message = choice.get("message")
    message = message if isinstance(message, dict) else {}
    raw_usage = response.get("usage")
    raw_usage = raw_usage if isinstance(raw_usage, dict) else {}
    # Only numeric usage metadata may reach stdout. The complete sanitized
    # provider object stays in the receipt, never in the displayed summary.
    usage = {k: raw_usage[k] for k in ("prompt_tokens", "completion_tokens", "total_tokens")
             if type(raw_usage.get(k)) in (int, float)}
    for key in ("prompt_tokens_details", "completion_tokens_details"):
        if isinstance(raw_usage.get(key), dict):
            usage[key] = {k: v for k, v in raw_usage[key].items() if type(v) in (int, float)}
    details = usage.get("completion_tokens_details")
    details = details if isinstance(details, dict) else {}
    answer = message.get("content")
    try:
        parsed = json.loads(answer) if isinstance(answer, str) else None
    except ValueError:
        parsed = None
    correct = (isinstance(parsed, dict) and set(parsed) == set(EXPECTED) and
               all(type(parsed[k]) is int and parsed[k] == value for k, value in EXPECTED.items()))
    reasoning_fields = {key: bool(value) for key, value in message.items() if "reason" in key or "think" in key}
    return {"http_status": receipt.get("http_status"), "received_complete_response": receipt.get("received_complete_response"),
            "elapsed_seconds": receipt.get("elapsed_seconds"), "finish_reason": choice.get("finish_reason"),
            "response_id": response.get("id"), "returned_model": response.get("model"),
            "usage": usage, "reasoning_tokens": details.get("reasoning_tokens"),
            "reasoning_fields_present_and_nonempty": reasoning_fields,
            "final_answer_correct": correct, "final_answer_characters": len(answer) if isinstance(answer, str) else None,
            "internal_reasoning_printed": False}


def infer(output, key_file):
    manifest = json.loads((output / "manifest.json").read_text())
    requests = json.loads((output / "requests.json").read_text())
    assert manifest["recipe"] == VERSION and manifest["endpoint"] == NVIDIA_URL
    assert manifest["requests_sha256"] == digest(requests)
    assert requests == {arm: request_for(arm) for arm in ARMS}
    sources = {"runner.py": Path(__file__), "inference_client.py": ROOT / "src/inference_client.py"}
    assert manifest["code_sha256"] == {name: sha(path) for name, path in sources.items()}
    for name, expected in manifest["code_sha256"].items():
        assert sha(output / "code_snapshot" / name) == expected
    key = read_key(key_file)
    redact = credential_redactor(key)
    opener = urllib.request.build_opener(NoRedirect())
    summaries = {}
    for arm in ARMS:
        path = output / arm / "receipt.json"
        if path.exists():
            receipt = json.loads(path.read_text())
            assert receipt["request"] == requests[arm] and receipt["received_complete_response"] is True
            summaries[arm] = metadata(receipt)
            continue
        dispatch = output / arm / "dispatch.json"
        if dispatch.exists():
            raise RuntimeError("Unresolved dispatch for " + arm + "; no request will be repeated")
        body = json.dumps(requests[arm], ensure_ascii=False).encode("utf-8")
        started = time.time()
        start_utc = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(started))
        write_once(dispatch, {"arm": arm, "started_utc": start_utc,
                              "request_sha256": hashlib.sha256(body).hexdigest(), "attempt": 1})
        receipt = {"arm": arm, "endpoint": NVIDIA_URL, "request": requests[arm],
                   "request_sha256": hashlib.sha256(body).hexdigest(), "started_utc": start_utc,
                   "received_complete_response": False, "http_status": None}
        try:
            request = urllib.request.Request(NVIDIA_URL + "/chat/completions", body,
                        {"Authorization": "Bearer " + key, "Content-Type": "application/json"}, method="POST")
            try:
                with opener.open(request, timeout=90) as response:
                    raw = response.read().decode("utf-8", "replace")
                    receipt["http_status"] = response.status
            except urllib.error.HTTPError as error:
                raw = error.read().decode("utf-8", "replace")
                receipt["http_status"] = error.code
            receipt["received_complete_response"] = True
            receipt["raw_response"] = redact(raw)
            try:
                receipt["response"] = redact(json.loads(raw))
            except ValueError:
                receipt["response"] = None
                receipt["response_parse_error"] = "Response was not JSON"
        except Exception as error:
            receipt["transport_error"] = {"type": type(error).__name__, "detail": redact(str(error))}
        receipt["elapsed_seconds"] = round(time.time() - started, 3)
        receipt = redact(receipt)
        write_once(path, receipt)
        summaries[arm] = metadata(receipt)
        print(json.dumps({"arm": arm, **summaries[arm]}, ensure_ascii=False), flush=True)
        if not receipt["received_complete_response"]:
            write_once(output / "unknown_dispatch.json", {"arm": arm, "action": "inspect; do not redispatch",
                                                          "receipt": str(path.relative_to(output))})
            raise RuntimeError("Unknown dispatch outcome; stopped without retry or subsequent request")
    totals = {key: sum(s["usage"].get(key, 0) for s in summaries.values())
              for key in ("prompt_tokens", "completion_tokens", "total_tokens")}
    visible = lambda s: (isinstance(s["reasoning_tokens"], (int, float)) and s["reasoning_tokens"] > 0 or
                         any(s["reasoning_fields_present_and_nonempty"].values()))
    off, on = summaries["false"], summaries["true"]
    evidence = ("mode_differential_observed" if visible(on) and not visible(off) else
                "reasoning_observed_in_both_modes" if visible(on) and visible(off) else
                "unresolved_no_on_mode_reasoning_evidence")
    summary = {"recipe": VERSION, "requests": 2, "completed_responses": 2, "retries": 0,
               "only_changed_field_verified": manifest["only_changed_field"], "arms": summaries,
               "usage_totals": totals, "usage_missing_arms": [a for a, s in summaries.items() if not s["usage"]],
               "latency_total_seconds": round(sum(s["elapsed_seconds"] for s in summaries.values()), 3),
               "mode_evidence": evidence, "monetary_cost": None,
               "cost_scope": "Received token usage only; no verified monetary pricing.",
               "limits": "One task per mode; not a quality, biography or population experiment. HTTP acceptance alone is not proof of parameter handling.",
               "receipt_sha256": {a: sha(output / a / "receipt.json") for a in ARMS}}
    write_once(output / "summary.json", summary)
    print(json.dumps({"completed_responses": 2, "mode_evidence": evidence, "usage_totals": totals,
                      "latency_total_seconds": summary["latency_total_seconds"]}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--infer", action="store_true")
    parser.add_argument("--key-file")
    args = parser.parse_args()
    if args.infer:
        if not args.key_file:
            parser.error("--infer requires --key-file")
        infer(args.output.resolve(), args.key_file)
    else:
        prepare(args.output.resolve())
