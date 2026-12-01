"""Serial, bounded recovery of explicitly rejected requests from an idle batch.

Each new invocation is recorded by recover_rate_limit. Unknown transport
outcomes are refused. This helper never clears a failure or validates a model
answer; the frozen generator still performs normal validation on resume.
"""
import argparse
import json
from pathlib import Path
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from recover_rate_limit import recover
from recovery_contract import explicit_http_error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--key-file", required=True)
    parser.add_argument("--max-invocations-per-request", type=int, default=5)
    parser.add_argument("--backoff-seconds", type=int, default=60)
    parser.add_argument("--allow-explicit-500", action="store_true")
    args = parser.parse_args()
    if args.max_invocations_per_request < 1 or args.backoff_seconds < 30:
        parser.error("Require at least one invocation and at least30seconds backoff")
    # Snapshot terminal failures once. Newly failing requests belong to the next
    # recovery pass; never chase a concurrently progressing person.
    pending = sorted(args.run.glob("stages/*/*.failure*.json"))
    completed = blocked = 0
    for path in pending:
        match = re.fullmatch(r"(.+)\.failure(\d+)\.json", path.name)
        if match is None:
            continue
        stage, attempt = match.group(1), int(match.group(2))
        target = path.with_name(f"{stage}.attempt{attempt}.json")
        if target.exists():
            continue
        failure = json.loads(path.read_text())
        is500 = explicit_http_error(failure.get("error"), {500})
        if not (explicit_http_error(failure.get("error"), {429}) or
                is500 and args.allow_explicit_500):
            print(json.dumps({"id": path.parent.name, "stage": stage, "status": "ineligible_failure"}), flush=True)
            blocked += 1
            continue
        for invocation in range(args.max_invocations_per_request):
            try:
                result = recover(args.run, path.parent.name, stage, attempt,
                                 args.key_file, server_error_retry=args.allow_explicit_500)
                print(json.dumps(result), flush=True)
                completed += 1
                break
            except Exception as error:
                retryable = (explicit_http_error(str(error), {429}) or
                             args.allow_explicit_500 and explicit_http_error(str(error), {500}))
                print(json.dumps({"id": path.parent.name, "stage": stage,
                    "status": "explicit_rejection" if retryable else "stopped_uncertain_or_invalid",
                    "pass_invocation": invocation + 1, "error": str(error)}), flush=True)
                if not retryable:
                    blocked += 1
                    break
                if invocation + 1 == args.max_invocations_per_request:
                    # Global saturation: stop this pass rather than dispatching
                    # the same likely rejection against every remaining person.
                    print(json.dumps({"status": "capacity_backoff_pass_ended",
                                      "completed": completed, "blocked": blocked}), flush=True)
                    return
                time.sleep(args.backoff_seconds)
    print(json.dumps({"status": "recovery_pass_finished", "completed": completed,
                      "blocked": blocked}), flush=True)


if __name__ == "__main__":
    main()
