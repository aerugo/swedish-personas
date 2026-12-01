"""Check real name generation, statistical draws and CLI freezing without inference."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/setup-acceptance")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, str(ROOT / "scripts/setup_data.py"), "--check"], check=True)
    from rich_sampling import prepare_rich_sampler
    from rich_pipeline import component_constraints
    from population_store import PopulationStore
    sampler = prepare_rich_sampler(2026120101, root=ROOT, recipe="rich-swedish-development-0.30",
                                   name_model="family-birthplaces", persist_joint_state=True,
                                   compact_identity=True)
    indices = [0, 1, 2, 3, 5, 15, 20, 33, 50, 80, 100, 150]
    rows = [sampler.sample_one(i) for i in indices]
    # A new prepared sampler must reproduce the same prefix and values.
    repeated = prepare_rich_sampler(2026120101, root=ROOT, recipe="rich-swedish-development-0.30",
                                    name_model="family-birthplaces", persist_joint_state=True,
                                    compact_identity=True)
    if rows[:4] != [repeated.sample_one(i) for i in indices[:4]]:
        raise ValueError("Statistical/name replay changed")
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate sampled identities")
    for row in rows:
        if not row["base"]["name"].strip() or not row["base"].get("family_birthplace_receipt"):
            raise ValueError("Missing name or family-birthplace provenance")
        if component_constraints(row["components"]["assignments"]):
            raise ValueError("Invalid statistical assignments")
    migration = prepare_rich_sampler(2026120101, root=ROOT, recipe="rich-swedish-development-0.30",
                                     name_model="family-birthplaces", migration_scenario="reference",
                                     compact_identity=True)
    if migration.sample_one(0)["id"] != rows[0]["id"]:
        raise ValueError("Migration scenario changed the sampled identity")
    environment = {**os.environ, "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"}
    with tempfile.TemporaryDirectory(prefix="personas-setup-") as temporary:
        temp = Path(temporary)
        subprocess.run([sys.executable, str(ROOT / "src/rich_generate.py"),
            "--output", str(temp / "sample"), "--size", "4", "--seed", "20261201",
            "--religious-practice", "--name-model", "family-birthplaces", "--sample-only",
            "--writer-style", "swedish-guide-v1", "--work-before-life", "--birth-chronology",
            "--persist-joint-state"], check=True, cwd=ROOT, env=environment)
        sampled = json.loads((temp / "sample/sampled.json").read_text())
        if len(sampled) != 4:
            raise ValueError("CLI did not retain the complete statistical sample")
        subprocess.run([sys.executable, str(ROOT / "src/population_build.py"),
            "--output", str(temp / "population"), "--size", "32", "--sample-count", "4",
            "--workers", "1", "--shard-size", "16", "--name-model", "family-birthplaces",
            "--recipe", "rich-swedish-development-0.30"], check=True, cwd=ROOT, env=environment)
        store = PopulationStore(temp / "population")
        try:
            if store.count() != 32 or store.search("")["total"] != 32:
                raise ValueError("Population query/index coverage failed")
            for index in (0, 15, 31):
                if not store.person(index)["name"]:
                    raise ValueError("Population lookup is missing a generated name")
        finally:
            store.close()
    evidence = {"status": "passed", "sampled_people": len(rows), "repeatable_prefix": 4,
                "full_writer_cli_sampled_people": 4, "materialized_population": 32,
                "name_model": "family-birthplaces", "recipe": "rich-swedish-development-0.30",
                "name_and_family_provenance": True, "provider_calls": 0,
                "regional_migration_inputs": True,
                "scope": "Fresh-install runtime check; no historical large-run fixtures required."}
    (args.output / "checks.json").write_text(json.dumps(evidence, indent=2) + "\n")
    print(json.dumps(evidence, indent=2))


if __name__ == "__main__":
    main()
