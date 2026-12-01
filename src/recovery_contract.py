"""Authenticate explicit rate-limit recovery without changing original evidence."""
import hashlib
import json
from pathlib import Path

HTTP429_VERSION = "explicit-429-recovery-1"
HTTP500_VERSION = "explicit-500-new-invocation-1"
MIXED_HTTP_VERSION = "explicit-mixed-http-new-invocation-1"


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(",", ":")).encode()).hexdigest()


def rejected(error):
    return explicit_http_error(error, {429})


def explicit_http_error(error, statuses):
    prefix = "Inference failed: "
    if not isinstance(error, str) or not error.startswith(prefix):
        return False
    try:
        events = json.loads(error[len(prefix):])
    except ValueError:
        return False
    return isinstance(events, list) and bool(events) and all(isinstance(item, dict) and item.get("status") in statuses for item in events)


def recovery_history(folder, stage, attempt, original, failure, *, allow_explicit500=False):
    """Authenticate every earlier invocation before any new request is allowed.

    Old429 code recorded a subsequent explicit500 as ``uncertain``. Only that
    exact all500 error proof can be carried into the opted-in mixed contract;
    the old record is retained and its original classification stays visible.
    """
    folder = Path(folder)
    original500 = explicit_http_error(failure.get("error"), {500})
    # Historical read-only envelopes did not require a failure status field.
    # The dispatch primitive separately requires the explicit status before it
    # can construct a client; keep that stronger precondition at the boundary.
    if (failure.get("status", "dispatch_exception") != "dispatch_exception" or
            failure.get("received_response") is not False or failure.get("receipt_persisted") is not False or
            not (rejected(failure.get("error")) or original500 and allow_explicit500)):
        raise ValueError("Only an explicit HTTP 429 rejection or opted-in HTTP500 permits recovery")
    prefix = f"{stage}.recovery-for-attempt{attempt}-"
    markers = sorted(folder.glob(prefix + "*.dispatch.json"))
    outcomes = set(folder.glob(prefix + "*.outcome.json"))
    expected_markers = [folder / (prefix + f"{i:03d}.dispatch.json") for i in range(1, len(markers) + 1)]
    expected_outcomes = {p.with_name(p.name.replace(".dispatch.json", ".outcome.json")) for p in markers}
    if markers != expected_markers or outcomes != expected_outcomes:
        raise ValueError("Earlier recovery has missing, orphan or noncontiguous evidence; state is uncertain")
    entries, http500_evidence = [], []
    for index, marker_path in enumerate(markers, 1):
        outcome_path = marker_path.with_name(marker_path.name.replace(".dispatch.json", ".outcome.json"))
        marker, outcome = (json.loads(p.read_text()) for p in (marker_path, outcome_path))
        expected_version = HTTP500_VERSION if original500 else MIXED_HTTP_VERSION if http500_evidence else HTTP429_VERSION
        unknown = original500 or bool(http500_evidence)
        if (marker.get("version") != expected_version or marker.get("recovery_number") != index or
                marker.get("original_dispatch_sha256") != digest(original) or
                marker.get("original_failure_sha256") != digest(failure) or
                marker.get("request") != original["request"] or
                marker.get("request_sha256") != original["request_sha256"] or
                marker.get("prior_generation_and_usage_unknown", False) is not unknown or
                outcome.get("dispatch_sha256") != digest(marker) or
                expected_version == MIXED_HTTP_VERSION and marker.get("http500_evidence") != http500_evidence):
            raise ValueError("Recovery marker/outcome differs from the original request or HTTP history")
        entries.append({"marker_path": marker_path, "outcome_path": outcome_path,
                        "marker": marker, "outcome": outcome,
                        "http500_evidence_before": list(http500_evidence)})
        if outcome.get("status") == "received":
            if index != len(markers):
                raise ValueError("Completed recovery cannot be followed by another invocation")
        elif outcome.get("status") == "rejected_429" and rejected(outcome.get("error")):
            pass
        elif (allow_explicit500 and explicit_http_error(outcome.get("error"), {500}) and
                (outcome.get("status") == "failed_http500_usage_unknown" or
                 outcome.get("status") == "uncertain" and marker["version"] == HTTP429_VERSION)):
            http500_evidence.append({"outcome_file": outcome_path.name,
                "outcome_sha256": digest(outcome), "recorded_status": outcome["status"]})
        else:
            raise ValueError("Earlier recovery is completed or uncertain; no redispatch")
    return entries, http500_evidence


def validate_recovery(folder, stage, attempt, envelope):
    folder = Path(folder)
    failure_path = folder / f"{stage}.failure{attempt}.json"
    recovery = envelope.get("recovery")
    if recovery is None:
        if failure_path.exists():
            raise ValueError("A failed dispatch and a receipt require explicit recovery evidence")
        return
    if not isinstance(recovery, dict) or recovery.get("version") not in {HTTP429_VERSION, HTTP500_VERSION, MIXED_HTTP_VERSION}:
        raise ValueError("Unsupported recovery contract")
    server_error = recovery["version"] != HTTP429_VERSION
    original = json.loads((folder / f"{stage}.dispatch{attempt}.json").read_text())
    failure = json.loads(failure_path.read_text())
    if (recovery.get("original_failure_file") != failure_path.name or
            recovery.get("original_failure_sha256") != digest(failure)):
        raise ValueError("Recovery does not prove the declared original HTTP error")
    if recovery.get("prior_generation_and_usage_unknown", False) is not server_error:
        raise ValueError("HTTP500 recovery must retain unknown prior generation and usage")
    number = recovery.get("failed_invocations_before_success" if server_error else "rejected_invocations_before_success")
    if type(number) is not int or number < 1:
        raise ValueError("Invalid recovery invocation count")
    entries, _ = recovery_history(folder, stage, attempt, original, failure, allow_explicit500=server_error)
    if len(entries) != number:
        raise ValueError("Recovery invocation count differs from preserved history")
    final = entries[-1]
    marker, outcome = final["marker"], final["outcome"]
    if (marker["version"] != recovery["version"] or
            recovery["version"] == MIXED_HTTP_VERSION and recovery.get("http500_evidence") != final["http500_evidence_before"] or
            outcome.get("status") != "received" or outcome.get("receipt") != envelope["receipt"] or
            recovery.get("dispatch_file") != final["marker_path"].name or recovery.get("dispatch_sha256") != digest(marker) or
            recovery.get("outcome_file") != final["outcome_path"].name or recovery.get("outcome_sha256") != digest(outcome)):
        raise ValueError("Successful recovery receipt differs from its authenticated outcome")
