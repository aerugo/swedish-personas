"""Resume an unchanged request only after a preserved explicit HTTP 429 rejection.

Timeouts, connection failures, missing receipts without a recorded HTTP error,
and completed generation responses are never redispatched here. An explicit
--server-error-retry permits a separate invocation after HTTP500, retaining
unknown prior generation and usage instead of claiming known rejection.
Each recovery invocation has its own durable dispatch and outcome. Original
budget, dispatch and failure evidence are retained byte-for-byte.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from inference_client import GroundedClient
from rich_pipeline import StageRunner, digest
from recovery_contract import (rejected, explicit_http_error, validate_recovery, recovery_history,
                               HTTP429_VERSION, HTTP500_VERSION, MIXED_HTTP_VERSION)


def read(path):
    return json.loads(Path(path).read_text())


def recover(run, person_id, stage, attempt, key_file, client_factory=GroundedClient, *, server_error_retry=False):
    folder = Path(run).resolve() / "stages" / person_id
    prefix = f"{stage}."
    dispatch_path, budget_path, failure_path, target = (
        folder / (prefix + kind + str(attempt) + ".json")
        for kind in ("dispatch", "budget", "failure", "attempt"))
    if target.exists():
        raise ValueError("A completed response already exists; no recovery request allowed")
    dispatch, budget, failure = map(read, (dispatch_path, budget_path, failure_path))
    original500 = explicit_http_error(failure.get("error"), {500})
    if (failure.get("status") != "dispatch_exception" or failure.get("received_response") is not False or
            failure.get("receipt_persisted") is not False or
            not (rejected(failure.get("error")) or original500 and server_error_retry)):
        raise ValueError("Only an explicit HTTP 429 rejection with no response permits this recovery")
    binding = {key: value for key, value in dispatch.items()
               if key not in {"started_utc", "status", "budget_sha256"}}
    StageRunner._check_guard(failure, binding, "Rejected failure")
    StageRunner._check_guard(budget, binding, "Preserved budget")
    StageRunner._check_budget_identity(budget.get("budget"), binding)
    if (dispatch["budget_sha256"] != digest(budget) or
            budget.get("budget") is not None and not budget["budget"].get("dispatch_allowed")):
        raise ValueError("Original request budget is not valid")
    recovery_prefix = f"{stage}.recovery-for-attempt{attempt}-"
    previous, http500_evidence = recovery_history(folder, stage, attempt, dispatch, failure,
                                                   allow_explicit500=server_error_retry)
    if previous and previous[-1]["outcome"].get("status") == "received":
        raise ValueError("Earlier recovery is completed; restore its saved response without redispatch")
    request, transport = dispatch["request"], dispatch["transport_config"]
    if transport.get("max_attempts") != 1:
        raise ValueError("Recovery requires one HTTP attempt per durable invocation")
    allowed = {"model", "messages", "temperature", "max_tokens", "stream", "reasoning_effort", "chat_template_kwargs"}
    if set(request) - allowed or request.get("stream") is not False:
        raise ValueError("Unsupported request options; cannot prove exact recovery")
    thinking = request.get("chat_template_kwargs", {})
    if set(thinking) - {"enable_thinking"}:
        raise ValueError("Unsupported chat template options")
    client = client_factory(request["model"], url=dispatch["endpoint"], key_file=key_file,
        timeout=transport["timeout_seconds"], reasoning_effort=request.get("reasoning_effort"),
        enable_thinking=thinking.get("enable_thinking"), max_transport_attempts=1)
    number = len(previous) + 1
    marker = folder / (recovery_prefix + f"{number:03d}.dispatch.json")
    outcome = marker.with_name(marker.name.replace(".dispatch.json", ".outcome.json"))
    version = HTTP500_VERSION if original500 else MIXED_HTTP_VERSION if http500_evidence else HTTP429_VERSION
    prior_unknown = original500 or bool(http500_evidence)
    record = {"version": version, "status": "dispatch_started",
        "original_dispatch_sha256": digest(dispatch), "original_failure_sha256": digest(failure),
        "request_sha256": dispatch["request_sha256"], "request": request,
        "recovery_number": number, "started_utc": datetime.now(timezone.utc).isoformat(),
        "prior_generation_and_usage_unknown": prior_unknown,
        "basis": ("The service returned an explicit HTTP500 error and no final answer; prior generation and usage remain unknown. This is a new bounded invocation of the exact request."
                  if prior_unknown else "All preserved HTTP outcomes were explicit 429 rejections; no generated response was received.")}
    if version == MIXED_HTTP_VERSION:
        record["http500_evidence"] = http500_evidence
    StageRunner._durable_json_new(marker, record)
    try:
        receipt = client.chat(request["messages"], temperature=request["temperature"], max_tokens=request["max_tokens"])
    except Exception as error:
        status = ("rejected_429" if rejected(str(error)) else
                  "failed_http500_usage_unknown" if explicit_http_error(str(error), {500}) else "uncertain")
        StageRunner._durable_json_new(outcome, {"status": status,
            "error": str(error), "dispatch_sha256": digest(record)})
        raise
    # Archive completion first. A crash before envelope installation requires
    # explicit offline restoration, never another inference call.
    StageRunner._durable_json_new(outcome, {"status": "received", "receipt": receipt,
        "dispatch_sha256": digest(record)})
    envelope = {"input_sha256": binding["input_sha256"], "messages_sha256": binding["messages_sha256"],
        "receipt": receipt, "request_guard": {"version": StageRunner.REQUEST_GUARD_VERSION,
            "dispatch_sha256": digest(dispatch), "budget_sha256": digest(budget), "receipt_sha256": digest(receipt)},
        "recovery": {"version": record["version"], "dispatch_file": marker.name,
            "dispatch_sha256": digest(record), "outcome_file": outcome.name,
            "outcome_sha256": digest(read(outcome)),
            ("failed_invocations_before_success" if prior_unknown else "rejected_invocations_before_success"): number,
            "prior_generation_and_usage_unknown": prior_unknown,
            "original_failure_file": failure_path.name, "original_failure_sha256": digest(failure)}}
    if version == MIXED_HTTP_VERSION:
        envelope["recovery"]["http500_evidence"] = http500_evidence
    StageRunner._check_receipted_guard(envelope, binding, dispatch_path, budget_path, require=True)
    validate_recovery(folder, stage, attempt, envelope)
    StageRunner._durable_json_new(target, envelope)
    return {"id": person_id, "stage": stage, "attempt": attempt, "recovery_number": number,
            "status": "response_saved_for_normal_validation", "receipt": str(target)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--person", required=True)
    parser.add_argument("--stage", required=True)
    parser.add_argument("--attempt", type=int, default=1)
    parser.add_argument("--key-file", required=True)
    parser.add_argument("--server-error-retry", action="store_true",
                        help="New bounded invocation after recorded HTTP500; prior usage stays unknown")
    args = parser.parse_args()
    if not args.person.isalnum() or not args.stage.replace("_", "").isalnum() or args.attempt < 1:
        parser.error("Invalid person/stage/attempt")
    print(json.dumps(recover(args.run, args.person, args.stage, args.attempt, args.key_file,
                             server_error_retry=args.server_error_retry)))


if __name__ == "__main__":
    main()
