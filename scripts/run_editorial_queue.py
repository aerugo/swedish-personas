"""Run immutable, pre-reviewed editorial jobs using the frozen Kimi runtime.

This does not accept a revision: a separate complete editorial reading is
required. HTTP429/explicit500 recovery retains independent invocation receipts;
ambiguous outcomes and invalid generated patches stop for inspection.
"""
import argparse
import json
from pathlib import Path
import sys
import time

from freeze_review_runtime import verify_runtime

ROOT = Path(__file__).resolve().parents[1]


def eligible_dispatch_error(error, stage, failure, explicit_http_error):
    """Allow only this dispatch's HTTP error or its checked resume marker.

    StageRunner checks the current request binding before raising the exact
    preserved-dispatch error. Input, provenance and validation exceptions must
    never become a reason to recover an older request in the same directory.
    """
    message = str(error)
    if (message == failure.get("error") and
            explicit_http_error(message, {429, 500})):
        return True
    checked_resume = ("Dispatch started without a saved receipt; terminal uncertain, "
                      "do not redispatch. " + str(stage / "narrative_polish.dispatch1.json"))
    return isinstance(error, ValueError) and message == checked_resume


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--jobs", type=Path, required=True)
    parser.add_argument("--key-file", required=True)
    parser.add_argument("--max-recoveries", type=int, default=5)
    parser.add_argument("--backoff-seconds", type=int, default=60)
    args = parser.parse_args()
    if args.max_recoveries < 1 or args.backoff_seconds < 30:
        parser.error("Require positive recovery limit and at least30seconds backoff")
    runtime = args.runtime.resolve()
    verify_runtime(runtime)
    sys.path.insert(0, str(runtime / "src"))
    from biography_polish import revise, verify_revision, digest, KIMI_K31, client_options
    from inference_client import GroundedClient
    from recover_rate_limit import recover
    import recovery_contract
    from recovery_contract import explicit_http_error
    client = GroundedClient(KIMI_K31, key_file=args.key_file,
                            max_transport_attempts=1, **client_options(KIMI_K31))
    jobs = json.loads(args.jobs.read_text())["jobs"]
    for job in jobs:
        original = json.loads(Path(job["profile_path"]).read_text())
        if digest(original) != job["source_profile_sha256"]:
            raise ValueError("Editorial input profile changed")
        output = Path(job["output"])
        folder = output / original["id"]
        if (folder / "revision.json").exists():
            verified = verify_revision(original, output, require_review=False)
            if digest(job["findings"]) != verified["revision"]["findings_sha256"]:
                raise ValueError("Existing revision uses other findings")
            print(json.dumps({"id": original["id"], "status": "existing_revision_verified"}), flush=True)
            continue
        for turn in range(args.max_recoveries + 1):
            try:
                result = revise(original, job["findings"], output, client)
                print(json.dumps({"id": original["id"], "status": "pending_separate_review",
                                  "revision": result}), flush=True)
                break
            except Exception as error:
                stage = folder / "stages" / original["id"]
                failure_path = stage / "narrative_polish.failure1.json"
                receipt_path = stage / "narrative_polish.attempt1.json"
                if receipt_path.exists() or not failure_path.exists():
                    raise  # A response exists or dispatch state is ambiguous.
                failure = json.loads(failure_path.read_text())
                if not eligible_dispatch_error(error, stage, failure, explicit_http_error):
                    raise
                is500 = explicit_http_error(failure.get("error"), {500})
                # The preserved v1 runtime only supports the original500 path.
                # New runtimes advertise the mixed429→500 contract explicitly.
                allow500 = is500 or hasattr(recovery_contract, "MIXED_HTTP_VERSION")
                if not (is500 or explicit_http_error(failure.get("error"), {429})):
                    raise
                if turn == args.max_recoveries:
                    print(json.dumps({"id": original["id"], "status": "capacity_backoff_pass_ended"}), flush=True)
                    return
                print(json.dumps({"id": original["id"], "status": "waiting_before_recorded_recovery",
                                  "seconds": args.backoff_seconds, "recovery_in_this_pass": turn + 1}), flush=True)
                time.sleep(args.backoff_seconds)
                try:
                    recover(folder, original["id"], "narrative_polish", 1,
                            args.key_file, server_error_retry=allow500)
                except Exception as recovery_error:
                    if not (explicit_http_error(str(recovery_error), {429}) or
                            allow500 and explicit_http_error(str(recovery_error), {500})):
                        raise
                    # The next loop still sees immutable original failure and
                    # validates every earlier recovery before another request.
    print(json.dumps({"status": "editorial_queue_finished", "jobs": len(jobs)}), flush=True)


if __name__ == "__main__":
    main()
