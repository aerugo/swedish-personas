"""One entry point for the frozen v4 population, biographies and local report."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "artifacts/releases/v4"


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def run(command):
    subprocess.run([str(x) for x in command], check=True, cwd=ROOT)


def biography_command(config, population, biographies, key_file, workers, limit=None):
    runtime = population / "replay/src/rich_generate.py"
    if not runtime.is_file():
        raise ValueError("Build/freeze the statistical population before generating biographies")
    command = [sys.executable, runtime, "--output", biographies,
        "--size", str(config["biography_count"]), "--seed", str(config["population_seed"]),
        "--population-size", str(config["population_size"]),
        "--population-sample-seed", str(config["biography_sample_seed"]),
        "--model", config["model"], "--name-model", config["name_model"],
        "--writer-style", config["writer_style"], "--writer-brief", config["writer_brief"],
        "--life-material", config["life_material"], "--editor", config["editor"],
        "--cohort-role", config["cohort_role"], "--workers", str(workers),
        "--narrative-seed", str(config["narrative_seed"]),
        "--transport-attempts", str(config["transport_attempts"]),
        "--resource-strength", str(config["resource_strength"]), "--religious-practice"]
    for key, flag in (("persist_joint_state", "--persist-joint-state"),
                      ("work_before_life", "--work-before-life"),
                      ("birth_chronology", "--birth-chronology")):
        if config[key]:
            command.append(flag)
    if key_file:
        command.extend(["--key-file", key_file])
    if limit is not None:
        command.extend(["--limit-new-profiles", str(limit)])
    return command


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("population", "supplement", "validate-population", "prepare-bios", "bios", "export-bios", "attach-report", "serve"))
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--config", type=Path, default=ROOT / "config/release-v4.json")
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--shard-size", type=int, default=10000)
    parser.add_argument("--key-file")
    parser.add_argument("--limit-new-profiles", type=int)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    config = read(args.config)
    output = args.output.resolve()
    population, biographies = output / "population", output / "biographies"
    if args.action == "population":
        run([sys.executable, ROOT / "src/population_build.py", "--output", population,
            "--size", config["population_size"], "--seed", config["population_seed"],
            "--sample-count", config["biography_count"], "--sample-seed", config["biography_sample_seed"],
            "--name-model", config["name_model"], "--workers", args.workers, "--shard-size", args.shard_size])
    elif args.action in {"prepare-bios", "bios"}:
        # A later working-tree config may not silently change a frozen campaign.
        frozen_config = population / "replay/config/release-v4.json"
        if not frozen_config.is_file() or read(frozen_config) != config:
            raise ValueError("Campaign configuration differs from the frozen population")
        command = biography_command(config, population, biographies, args.key_file,
                                    args.workers, args.limit_new_profiles)
        if args.action == "prepare-bios":
            command.append("--sample-only")
        run(command)
    elif args.action == "export-bios":
        run([sys.executable, population / "replay/src/rich_export.py", "export",
             "--run", biographies, "--out", output / "biography-export", "--allow-development"])
    elif args.action == "supplement":
        run([sys.executable, ROOT / "src/population_supplement.py", "--data", population,
             "--workers", args.workers])
    elif args.action == "validate-population":
        run([sys.executable, ROOT / "src/population_validate.py", "--data", population,
             "--output", output / "population-acceptance.json", "--replay-count", 100])
    elif args.action == "attach-report":
        run([sys.executable, ROOT / "src/report_delivery.py", "--output", output])
    else:
        from population_projection import current_directory
        population = current_directory(population)
        run([sys.executable, ROOT / "src/population_store.py", "--data", population,
             "--frontend", ROOT / "report_v4", "--port", args.port])


if __name__ == "__main__":
    main()
