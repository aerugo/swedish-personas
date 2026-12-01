"""Reproducible sampler checks, separate from prose and release approval."""
import argparse
import hashlib
import json
from pathlib import Path

from grounded_population import sample_population, audit_population
from grounded_ulf import enrich_population, audit_ulf

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, default=10000)
    parser.add_argument("--seed", type=int, default=2026112899)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.size < 1 or args.out.exists():
        parser.error("Require positive size and a new output path")
    rows = enrich_population(sample_population(args.size, args.seed), args.seed)
    base = audit_population(rows)
    ulf = audit_ulf(rows)
    checks = list(base["groups"].values())
    for section in ("base_marginals", "conditional_marginals"):
        checks.extend(item for categories in base[section].values() for item in categories.values())
    evaluated = [c for c in checks if c["large_sample_smoke_pass"] is not None]
    result = {
        "seed": args.seed, "size": args.size,
        "cohort_sha256": hashlib.sha256(json.dumps(rows, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest(),
        "source_sha256": {str(path): hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in (
            "src/grounded_population.py", "src/grounded_ulf.py",
            "data/grounded_sources/manifest.json", "data/grounded_ulf/manifest.json")},
        "population": base, "ulf": ulf,
        "summary": {"evaluated_base_checks": len(evaluated),
                    "failed_base_checks": sum(not c["large_sample_smoke_pass"] for c in evaluated),
                    "ulf_checks": len(ulf["observations"]),
                    "ulf_pass": ulf["all_within_simulation_tolerance"],
                    "release_approved": False},
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result["summary"]))
    return int(result["summary"]["failed_base_checks"] > 0 or ulf["all_within_simulation_tolerance"] is not True)


if __name__ == "__main__":
    raise SystemExit(main())
