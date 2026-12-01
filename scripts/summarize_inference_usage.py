"""Count durable HTTP invocations once, keeping unknown usage explicit.

A recovered answer occurs in both an outcome and an installed attempt envelope.
Only its recovery dispatch contributes usage. This is provider-reported token
accounting, not a price estimate or a claim that failed HTTP500 work cost zero.
"""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from recovery_contract import digest, explicit_http_error


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def classify(error):
    if explicit_http_error(error, {429}):
        return "rejected_http429"
    if explicit_http_error(error, {500}):
        return "failed_http500_usage_unknown"
    return "unknown_outcome"


def summarize(roots):
    invocations = []
    seen = set()
    for root in roots:
        for path in sorted(root.glob("**/stages/*/*.dispatch*.json")):
            path = path.resolve()
            if path in seen:
                continue
            seen.add(path)
            match = re.fullmatch(r"(.+)\.dispatch(\d+)\.json", path.name)
            recovery = re.fullmatch(r"(.+)\.recovery-for-attempt(\d+)-(\d+)\.dispatch\.json", path.name)
            if not (match or recovery):
                raise ValueError("Unrecognized dispatch filename: " + str(path))
            dispatch = read(path)
            receipt = None
            if recovery:
                stage, attempt, number = recovery.groups()
                outcome_path = path.with_name(path.name.replace(".dispatch.json", ".outcome.json"))
                if outcome_path.exists():
                    outcome = read(outcome_path)
                    if outcome.get("dispatch_sha256") != digest(dispatch):
                        raise ValueError("Outcome/dispatch hash mismatch: " + str(path))
                    if outcome.get("status") == "received":
                        receipt = outcome["receipt"]
                        status = "response_received"
                        installed = path.with_name(f"{stage}.attempt{attempt}.json")
                        if installed.exists() and read(installed).get("receipt") != receipt:
                            raise ValueError("Installed recovery answer differs from outcome")
                    else:
                        status = classify(outcome.get("error"))
                else:
                    status = "dispatch_without_outcome"
                kind = "recorded_recovery"
            else:
                stage, attempt = match.groups()
                envelope_path = path.with_name(f"{stage}.attempt{attempt}.json")
                failure_path = path.with_name(f"{stage}.failure{attempt}.json")
                envelope = read(envelope_path) if envelope_path.exists() else None
                if envelope is not None and not envelope.get("recovery"):
                    if failure_path.exists():
                        raise ValueError("Response and failure have no recovery contract")
                    receipt = envelope["receipt"]
                    status = "response_received"
                elif failure_path.exists():
                    status = classify(read(failure_path).get("error"))
                else:
                    status = "dispatch_without_outcome"
                kind = "original_stage_attempt"
            usage = receipt.get("usage") if receipt else None
            if usage is not None and not isinstance(usage, dict):
                raise ValueError("Unexpected provider usage shape")
            tokens = {}
            for key in ("prompt_tokens", "completion_tokens", "total_tokens"):
                value = usage.get(key) if usage else None
                if value is not None and (type(value) is not int or value < 0):
                    raise ValueError("Invalid provider token count")
                tokens[key] = value
            request = dispatch.get("request", {})
            if receipt is not None and receipt.get("request") != request:
                raise ValueError("Received answer request differs from dispatch")
            invocations.append({
                "dispatch_path": str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path),
                "dispatch_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "kind": kind, "stage": stage, "attempt": int(attempt),
                "recovery_number": int(number) if recovery else None,
                "person_id": path.parent.name, "model": request.get("model"),
                "request_sha256": dispatch.get("request_sha256"),
                "started_utc": dispatch.get("started_utc"), "status": status,
                "provider_reported_usage": tokens,
                "elapsed_seconds": receipt.get("elapsed_seconds") if receipt else None,
            })
    statuses = Counter(x["status"] for x in invocations)
    totals = {key: sum(x["provider_reported_usage"][key] or 0 for x in invocations)
              for key in ("prompt_tokens", "completion_tokens", "total_tokens")}
    missing = {key: sum(x["status"] == "response_received" and x["provider_reported_usage"][key] is None
                       for x in invocations) for key in totals}
    stage_counts = defaultdict(Counter)
    for item in invocations:
        stage_counts[item["stage"]][item["status"]] += 1
    return {"schema_version": "inference-usage-accounting-1",
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "invocation_count": len(invocations), "status_counts": dict(statuses),
            "provider_reported_token_totals": totals,
            "successful_responses_missing_usage": missing,
            "stage_counts": dict(stage_counts),
            "accounting_scope": "Each durable HTTP dispatch counted once; recovered answer copies are not counted twice. Token subtype details are not summed into totals.",
            "limitations": ["HTTP500 prior generation and usage remain unknown; token totals are only the sums actually reported by successful responses.",
                            "No monetary cost is inferred. HTTP429 outcomes are retained as explicit rejections, not invented usage receipts.",
                            "This inventory does not replace request-guard, recovery-chain, model, content or final-cohort acceptance checks."],
            "invocations": invocations}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, action="append")
    parser.add_argument("--output", type=Path, default=ROOT / "reports/release-v4/inference-usage.json")
    parser.add_argument("--require-idle", action="store_true")
    args = parser.parse_args()
    roots = args.root or [ROOT / "artifacts/releases/v4/biographies", ROOT / "artifacts/releases/v4/reviewed-biographies"]
    report = summarize(roots)
    if args.require_idle and any(report["status_counts"].get(x, 0) for x in ("unknown_outcome", "dispatch_without_outcome")):
        raise ValueError("Pending or ambiguous invocations remain")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({key: report[key] for key in ("invocation_count", "status_counts", "provider_reported_token_totals", "successful_responses_missing_usage")}))


if __name__ == "__main__":
    main()
