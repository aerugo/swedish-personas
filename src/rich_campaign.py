"""Prepare, run and collect deterministic, independently resumable biography shards.

Preparation is offline. Workers execute the campaign's frozen runtime. A terminal
failure quarantines its original ID; it never draws a replacement person.
"""
from __future__ import annotations

import argparse
import contextlib
import fcntl
import hashlib
import json
import os
import platform
import random
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = "rich-slurm-campaign-1"
DEFAULT_MODEL = "nvidia/moonshotai/kimi-k3.1-pro"


def sha(path):
    result = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(",", ":")).encode()).hexdigest()


def save(path, value):
    """Durable atomic replacement for derived progress only."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".campaign-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        Path(temporary).unlink(missing_ok=True)


def schedule(population_size, count, sample_seed, shard_size):
    if any(type(x) is not int or x < 1 for x in (population_size, count, shard_size)) or count > population_size:
        raise ValueError("Require 0 < count <= population-size and a positive shard-size")
    indices = sorted(random.Random(sample_seed).sample(range(population_size), count))
    return [indices[start:start + shard_size] for start in range(0, count, shard_size)]


def input_inventory(root, seed, name_model):
    """Use the sampler's declared dependencies, not an entire research directory."""
    from rich_sampling import prepare_rich_sampler
    sampler = prepare_rich_sampler(seed, root=root, recipe="rich-swedish-development-0.30",
                                   name_model=name_model, persist_joint_state=True)
    files = dict(sampler.registry["input_hashes"])
    files.update(read(root / "data/grounded_sources/manifest.json")["files"])
    extras = ["data/grounded_sources/manifest.json", "data/taxonomy/task_catalogue_v3.parquet",
              "data/taxonomy/task_catalogue_v3.source.json", "data/taxonomy/ssyk4.json",
              "artifacts/rich/baseline_v1/style_targets.json",
              "artifacts/rich/baseline_v1/v3_reference_subset.json", "requirements.txt",
              "slurm/rich_campaign.sbatch", "slurm/rich_collect.sbatch"]
    extras += [str(p.relative_to(root)) for p in (root / "src").rglob("*.py")]
    for relative in extras:
        files[relative] = sha(root / relative)
    return files


def prepare(directory, *, count=100000, population_size=10000000, seed=2026120101,
            sample_seed=2026120102, shard_size=100, workers=1, model=DEFAULT_MODEL,
            base_url="https://inference-api.nvidia.com/v1", name_model="family-birthplaces",
            root=ROOT, inventory=None):
    if type(workers) is not int or workers < 1:
        raise ValueError("workers must be positive")
    # Validate the endpoint without reading a credential or making a request.
    from inference_client import GroundedClient
    GroundedClient(model, url=base_url, key_file="not-read-during-preparation")
    shards = schedule(population_size, count, sample_seed, shard_size)
    root, directory = Path(root).resolve(), Path(directory).resolve()
    if directory.exists():
        raise ValueError("Campaign already exists; use worker/collect to resume, or a new directory")
    directory.parent.mkdir(parents=True, exist_ok=True)
    staging = directory.with_name(directory.name + ".preparing")
    staging.mkdir(exist_ok=False)
    files = input_inventory(root, seed, name_model) if inventory is None else inventory
    try:
        for relative, expected in files.items():
            source = (root / relative).resolve()
            if not source.is_relative_to(root) or not source.is_file() or sha(source) != expected:
                raise ValueError("Input changed or escaped source root: " + relative)
            target = staging / "runtime" / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
            if sha(target) != expected:
                raise ValueError("Snapshot copy differs: " + relative)
            target.chmod(0o444)
        tasks = []
        for number, indices in enumerate(shards):
            relative = f"indices/{number:06}.json"
            save(staging / relative, indices)
            tasks.append({"task": number, "count": len(indices), "indices": relative,
                          "indices_sha256": sha(staging / relative)})
        plan = {"version": VERSION, "population_size": population_size, "count": count,
                "seed": seed, "sample_seed": sample_seed, "shard_size": shard_size,
                "workers_per_task": workers, "model": model, "review_model": model,
                "endpoint": base_url.rstrip("/"), "name_model": name_model,
                "recipe": "rich-swedish-development-0.30", "automatic_quality": True,
                "transport_attempts": 3, "transport_policy": "safe-rejections",
                "statistical_editor": "off", "files_sha256": files,
                "tasks": tasks, "preparation_python": platform.python_version(),
                "failure_policy": "Bounded stage retries; unresolved/uncertain and quality failures are quarantined. No replacement IDs.",
                "quality_limit": "Automated model assessment is fallible; acceptance is not human validation."}
        save(staging / "campaign.json", plan)
        (staging / "runs").mkdir()
        (staging / "logs").mkdir()
        (staging / "locks").mkdir()
        staging.rename(directory)
    except BaseException:
        # Keep partial evidence for inspection; never silently replace a snapshot.
        raise
    return {"campaign": str(directory), "count": count, "tasks": len(tasks),
            "campaign_sha256": sha(directory / "campaign.json"), "provider_calls": 0}


def verify(directory, task=None):
    directory = Path(directory).resolve()
    plan = read(directory / "campaign.json")
    if plan.get("version") != VERSION:
        raise ValueError("Unsupported campaign")
    if task is not None and (type(task) is not int or not 0 <= task < len(plan["tasks"])):
        raise ValueError("Task index is outside the campaign")
    if [x["task"] for x in plan["tasks"]] != list(range(len(plan["tasks"]))):
        raise ValueError("Task numbering changed")
    if sum(x["count"] for x in plan["tasks"]) != plan["count"]:
        raise ValueError("Task counts differ from the campaign")
    actual_python = {str(p.relative_to(directory / "runtime"))
                     for p in (directory / "runtime/src").rglob("*.py")}
    expected_python = {p for p in plan["files_sha256"] if p.startswith("src/") and p.endswith(".py")}
    if actual_python != expected_python:
        raise ValueError("Frozen Python file membership changed")
    for relative, expected in plan["files_sha256"].items():
        path = (directory / "runtime" / relative).resolve()
        if not path.is_relative_to(directory / "runtime") or sha(path) != expected:
            raise ValueError("Frozen runtime/input changed: " + relative)
    scheduled = schedule(plan["population_size"], plan["count"], plan["sample_seed"], plan["shard_size"])
    if len(scheduled) != len(plan["tasks"]):
        raise ValueError("Fixed schedule partition differs")
    tasks = plan["tasks"] if task is None else [plan["tasks"][task]]
    for entry in tasks:
        path = (directory / entry["indices"]).resolve()
        if not path.is_relative_to(directory / "indices") or sha(path) != entry["indices_sha256"]:
            raise ValueError("Fixed population indices changed")
        indices = read(path)
        if (len(indices) != entry["count"] or len(set(indices)) != len(indices) or
                any(type(i) is not int or not 0 <= i < plan["population_size"] for i in indices)):
            raise ValueError("Malformed shard indices")
        if indices != scheduled[entry["task"]]:
            raise ValueError("Shard indices differ from the deterministic campaign draw")
    return plan


@contextlib.contextmanager
def task_lock(path):
    """POSIX shared-filesystem advisory lock, automatically released on process exit."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as stream:
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise RuntimeError("Another worker owns this shard") from error
        try:
            yield
        finally:
            fcntl.flock(stream, fcntl.LOCK_UN)


def command(directory, plan, task, *, sample_only=False):
    directory = Path(directory).resolve()
    entry = plan["tasks"][task]
    run = directory / "runs" / f"{task:06}"
    result = [sys.executable, str(directory / "runtime/src/rich_generate.py"),
              "--output", str(run), "--size", str(entry["count"]),
              "--seed", str(plan["seed"]), "--population-size", str(plan["population_size"]),
              "--population-indices-file", str(directory / entry["indices"]),
              "--model", plan["model"], "--review-model", plan["review_model"],
              "--base-url", plan["endpoint"], "--workers", str(plan["workers_per_task"]),
              "--name-model", plan["name_model"], "--religious-practice", "--persist-joint-state",
              "--work-before-life", "--birth-chronology", "--writer-style", "swedish-guide-v1",
              "--life-material", "concrete-notes", "--editor", "off", "--cohort-role", "validation",
              "--transport-attempts", str(plan["transport_attempts"]),
              "--transport-policy", plan["transport_policy"], "--automatic-quality"]
    if sample_only:
        result.append("--sample-only")
    return result


def link_shared_inputs(directory, plan, run):
    """Share immutable source bytes when supported; cross-device fallback copies."""
    for relative, expected in plan["files_sha256"].items():
        if relative.startswith("src/") or relative == "requirements.txt":
            continue
        source, target = directory / "runtime" / relative, run / "source_inputs" / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            try:
                os.link(source, target)
            except OSError as error:
                import errno
                if error.errno != errno.EXDEV:
                    raise
                shutil.copyfile(source, target)
        if sha(target) != expected:
            raise ValueError("Shard frozen input changed: " + relative)


def worker(directory, task, *, sample_only=False):
    directory = Path(directory).resolve()
    with task_lock(directory / "locks" / f"{task:06}.lock"):
        plan = verify(directory, task)
        run = directory / "runs" / f"{task:06}"
        link_shared_inputs(directory, plan, run)
        args = command(directory, plan, task, sample_only=sample_only)
        environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", OMP_NUM_THREADS="1",
                           OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1")
        old_handlers = {}
        child = None
        draining = False
        def drain(_signum, _frame):
            nonlocal draining
            draining = True
            if child is not None and child.poll() is None:
                child.send_signal(signal.SIGUSR1)
        try:
            for name in (signal.SIGUSR1, signal.SIGTERM):
                old_handlers[name] = signal.signal(name, drain)
            if draining:
                result = 75
            else:
                child = subprocess.Popen(args, cwd=directory / "runtime", env=environment)
                if draining:
                    child.send_signal(signal.SIGUSR1)
                result = child.wait()
                # A signal can arrive before the child installs its handlers.
                # Its durable stage guards make restarting that early exit safe.
                if draining and result in (-signal.SIGUSR1, -signal.SIGTERM):
                    result = 75
        finally:
            for name, old in old_handlers.items():
                signal.signal(name, old)
        save(run / "worker-result.json", {"task": task, "exit_code": result,
             "campaign_sha256": sha(directory / "campaign.json"), "sample_only": sample_only,
             "slurm_job_id": os.environ.get("SLURM_ARRAY_JOB_ID", os.environ.get("SLURM_JOB_ID")),
             "slurm_restart_count": os.environ.get("SLURM_RESTART_COUNT", "0")})
        return result


def validate_profile(profile, row, run, plan):
    """Authenticate quality evidence and the unchanged statistical draw."""
    from rich_quality import verify_automatic_quality
    if (profile.get("id") != row["id"] or profile.get("base") != row["base"] or
            profile.get("initial_components") != row["components"]["assignments"] or
            profile.get("selected_components") != row["components"]["assignments"]):
        raise ValueError("Collected profile differs from its fixed statistical draw")
    quality = profile.get("automatic_quality", {})
    if quality.get("writer_model") != plan["model"] or quality.get("reviewer_model") != plan["review_model"]:
        raise ValueError("Collected profile uses different quality models")
    verify_automatic_quality(profile, run)


def validate_run(run, sampled, indices, plan, entry):
    """Reject a valid biography transplanted from a different campaign."""
    from rich_quality import quality_contract
    manifest = read(run / "manifest.json")
    expected_source = {p: h for p, h in plan["files_sha256"].items() if p.startswith("src/") and p.endswith(".py")}
    selection = {"method": "explicit_population_indices", "population_size": plan["population_size"],
                 "indices": indices, "indices_file_sha256": entry["indices_sha256"], "replacement_policy": "none"}
    checks = {"source_code_hashes": expected_source, "sample_sha256": digest(sampled),
              "model": plan["model"], "review_model": plan["review_model"], "editor": "off",
              "seed": plan["seed"], "n": entry["count"], "recipe": plan["recipe"],
              "population_selection": selection, "automatic_quality": quality_contract()}
    if any(manifest.get(k) != v for k, v in checks.items()):
        raise ValueError("Shard manifest differs from campaign or sampled evidence")
    if manifest.get("endpoint", "https://inference-api.nvidia.com/v1") != plan["endpoint"]:
        raise ValueError("Shard endpoint differs from campaign")
    if manifest.get("transport_config", {}).get("retry_policy") != plan["transport_policy"]:
        raise ValueError("Shard transport policy differs from campaign")
    if manifest["transport_config"].get("max_attempts") != plan["transport_attempts"]:
        raise ValueError("Shard transport budget differs from campaign")


def collect(directory):
    """Stream accepted records and quarantine diagnostics without loading 100k biographies."""
    directory = Path(directory).resolve()
    plan = verify(directory)
    destination = directory / "collection"
    destination.mkdir(exist_ok=True)
    counts = {"accepted": 0, "quarantined": 0, "pending": 0}
    seen = set()
    with task_lock(directory / "locks/collection.lock"), contextlib.ExitStack() as stack:
        streams = {key: stack.enter_context((destination / (key + ".jsonl.tmp")).open("w", encoding="utf-8"))
                   for key in counts}
        for entry in plan["tasks"]:
            run = directory / "runs" / f"{entry['task']:06}"
            sampled_path = run / "sampled.json"
            if not sampled_path.exists():
                for index in read(directory / entry["indices"]):
                    streams["pending"].write(json.dumps({"index": index, "task": entry["task"], "reason": "not_sampled"}) + "\n")
                    counts["pending"] += 1
                continue
            sampled = read(sampled_path)
            expected = read(directory / entry["indices"])
            if [r["index"] for r in sampled] != expected:
                raise ValueError("Shard sampled indices differ from campaign")
            validate_run(run, sampled, expected, plan, entry)
            failures = {x["id"]: x for x in read(run / "failures.json")} if (run / "failures.json").exists() else {}
            for row in sampled:
                ident = row["id"]
                if ident in seen:
                    raise ValueError("Duplicate person ID across shards")
                seen.add(ident)
                path = run / "profiles" / (ident + ".json")
                profile = read(path) if path.exists() else None
                quality = profile.get("automatic_quality", {}) if profile else {}
                if quality:
                    validate_profile(profile, row, run, plan)
                if quality.get("status") == "accepted" and ident not in failures:
                    state, record = "accepted", profile
                elif ident in failures or quality.get("status") == "quarantined":
                    state, record = "quarantined", {"id": ident, "index": row["index"], "task": entry["task"],
                        "failure": failures.get(ident), "quality": quality, "profile_available": bool(profile)}
                else:
                    state, record = "pending", {"id": ident, "index": row["index"], "task": entry["task"], "reason": "unfinished"}
                streams[state].write(json.dumps(record, ensure_ascii=False, allow_nan=False) + "\n")
                counts[state] += 1
        for stream in streams.values():
            stream.flush()
            os.fsync(stream.fileno())
        if sum(counts.values()) != plan["count"]:
            raise ValueError("Campaign accounting is incomplete")
        for key in counts:
            (destination / (key + ".jsonl.tmp")).replace(destination / (key + ".jsonl"))
        result = {"version": VERSION, "campaign_sha256": sha(directory / "campaign.json"),
                  "requested": plan["count"], **counts, "all_ids_accounted_for": True,
                  "complete": counts["pending"] == 0, "all_accepted": counts["accepted"] == plan["count"],
                  "provider_calls": 0, "files_sha256": {key + ".jsonl": sha(destination / (key + ".jsonl")) for key in counts},
                  "quality_limit": plan["quality_limit"]}
        save(destination / "summary.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    prepare_parser = commands.add_parser("prepare")
    prepare_parser.add_argument("--campaign", type=Path, required=True)
    for key, default in (("count", 100000), ("population-size", 10000000), ("seed", 2026120101),
                         ("sample-seed", 2026120102), ("shard-size", 100), ("workers", 1)):
        prepare_parser.add_argument("--" + key, type=int, default=default)
    prepare_parser.add_argument("--model", default=DEFAULT_MODEL)
    prepare_parser.add_argument("--base-url", default="https://inference-api.nvidia.com/v1")
    prepare_parser.add_argument("--name-model", choices=("family-birthplaces", "dependent", "independent"), default="family-birthplaces")
    worker_parser = commands.add_parser("worker")
    worker_parser.add_argument("--campaign", type=Path, required=True)
    worker_parser.add_argument("--task", type=int, required=True)
    worker_parser.add_argument("--sample-only", action="store_true")
    for name in ("collect", "verify"):
        item = commands.add_parser(name)
        item.add_argument("--campaign", type=Path, required=True)
    args = vars(parser.parse_args())
    action, campaign = args.pop("action"), args.pop("campaign")
    if action == "worker":
        raise SystemExit(worker(campaign, **args))
    result = prepare(campaign, **args) if action == "prepare" else collect(campaign) if action == "collect" else {
        "status": "verified", "tasks": len(verify(campaign)["tasks"]), "provider_calls": 0}
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
