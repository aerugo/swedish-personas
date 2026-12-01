"""Build the release review register from independently owned, hashed readings.

Original reading registers stay intact. Followups add disjoint findings against
the same original profile; acceptance of each generated revision is verified by
report_delivery separately. Partial review coverage is explicitly reported.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from biography_polish import digest, expected_patch

DEFAULT_SOURCES = (
    "biography-review-pipeline-initial.json",
    "biography-review-pipeline-next.json",
    "biography-review-pipeline-additional.json",
    "biography-review-code-audit.json",
    "biography-review-root.json",
)


def merge(sources, followups, profiles, target_count):
    entries, inputs = {}, []
    for path in [*sources, *followups]:
        raw = path.read_bytes()
        inputs.append({"path": str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path),
                       "sha256": hashlib.sha256(raw).hexdigest(),
                       "role": "followup" if path in followups else "complete_original_reading"})
        for item in json.loads(raw)["profiles"]:
            identifier = item["id"]
            source = profiles / (identifier + ".json")
            original = json.loads(source.read_text())
            if digest(original) != item["source_profile_sha256"]:
                raise ValueError(identifier + ": review is not anchored to the original profile")
            if path in followups:
                if identifier not in entries:
                    raise ValueError(identifier + ": followup has no complete original reading")
                entry = entries[identifier]
                known = {finding["id"] for finding in entry.get("findings", [])}
                if known & {finding["id"] for finding in item.get("findings", [])}:
                    raise ValueError(identifier + ": duplicate finding across review registers")
                entry["findings"].extend(copy.deepcopy(item.get("findings", [])))
                entry.setdefault("life_only_warnings", []).extend(item.get("life_only_warnings", []))
            else:
                if identifier in entries:
                    raise ValueError(identifier + ": duplicate original reading ownership")
                entry = entries[identifier] = copy.deepcopy(item)
            scope = entry.get("read_scope", {})
            if any(scope.get(key) is not True for key in (
                    "all_eleven_final_texts", "both_lists", "complete_life_record", "base_and_assigned_components")):
                raise ValueError(identifier + ": incomplete original reading")
            confirmed = [finding for finding in entry.get("findings", []) if finding.get("status") == "confirmed"]
            if confirmed:
                expected_patch(original, confirmed)
                entry["status"] = "revision_required"
    ordered = sorted(entries.values(), key=lambda entry: entry["id"])
    findings = [finding for entry in ordered for finding in entry.get("findings", [])]
    return {"schema_version": "biography-editorial-review-1", "status": "complete_original_readings" if len(entries) == target_count else "partial_original_readings",
            "reviewer": {"kind": "codex_editorial_review", "name": "Codex review team", "human_review_claimed": False},
            "target_count": target_count, "reviewed_count": len(entries), "inputs": inputs,
            "summary": {"confirmed_findings": sum(f.get("status") == "confirmed" for f in findings),
                        "major_findings": sum(f.get("severity") == "major" for f in findings),
                        "minor_findings": sum(f.get("severity") == "minor" for f in findings)},
            "acceptance_note": "Complete original readings and findings only. Every derived revision layer requires separate verified acceptance before delivery.",
            "profiles": ordered}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, action="append")
    parser.add_argument("--followup", type=Path, action="append", default=[])
    parser.add_argument("--profiles", type=Path, default=ROOT / "artifacts/releases/v4/biographies/profiles")
    parser.add_argument("--output", type=Path, default=ROOT / "reports/release-v4/biography-review.json")
    parser.add_argument("--target-count", type=int, default=100)
    parser.add_argument("--require-complete", action="store_true")
    args = parser.parse_args()
    sources = args.source or [ROOT / "reports/release-v4" / name for name in DEFAULT_SOURCES]
    if args.target_count < 1 or args.output.resolve() in {path.resolve() for path in [*sources, *args.followup]}:
        parser.error("Require a positive target and an output distinct from every reading register")
    result = merge(sources, args.followup, args.profiles, args.target_count)
    if result["reviewed_count"] > args.target_count or (args.require_complete and result["reviewed_count"] != args.target_count):
        raise ValueError("Review count differs from the declared cohort")
    temporary = args.output.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    temporary.replace(args.output)
    print(json.dumps({key: result[key] for key in ("status", "reviewed_count", "target_count", "summary")}))


if __name__ == "__main__":
    main()
