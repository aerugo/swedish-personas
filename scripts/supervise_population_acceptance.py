"""Wait for the canonical build, then run bounded sequential acceptance work.

This process never starts, stops, switches or resumes the population builder.
It owns only the supplement/validation/API subprocesses it launches after the
completed-build guards pass. Its implementation and operational inputs are
preserved alongside its launch receipt before it detaches into the wait loop.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import sqlite3
import subprocess
import sys
import time

CONTRACT = "08880a377b6bc26753218515d1dcc2874d528f52c3589c686a298381f9fd13e7"
SIZE = 10_000_000
GATES = {"integrity", "supplement_join", "properties_and_denominators", "declared_margins", "full_replay"}
OPERATIONAL_SOURCES = (
    "scripts/supervise_population_acceptance.py", "scripts/check_population_api.py",
    "src/release_campaign.py", "src/population_supplement.py", "src/population_validate.py",
    "src/population_store.py", "src/report_assets.py", "src/population_fit_cache.py",
    "config/release-v4.json", "config/population-api-evidence.schema.json")


def now():
    return datetime.now(timezone.utc).isoformat()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha(path):
    result = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024*1024), b""):
            result.update(block)
    return result.hexdigest()


def write(path, value):
    path = Path(path)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def check_manifest(path, expected_contract=CONTRACT, expected_size=SIZE):
    manifest = read(path)
    body = {k: v for k, v in manifest.items() if k != "contract_sha256"}
    computed = hashlib.sha256(json.dumps(body, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False).encode()).hexdigest()
    if manifest.get("contract_sha256") != expected_contract or computed != expected_contract:
        raise ValueError("Population manifest changed or its contract digest is invalid")
    if manifest.get("population_size") != expected_size:
        raise ValueError("Population size differs from the authorized canonical size")
    return manifest


def inspect_progress(progress, expected_contract=CONTRACT, expected_size=SIZE):
    status = progress.get("status")
    if status not in {"building", "indexing", "aggregating", "complete"}:
        raise ValueError("Builder status is not a recognized healthy phase: " + str(status))
    count = progress.get("completed_rows")
    if type(count) is not int or not 0 <= count <= expected_size:
        raise ValueError("Invalid builder completed_rows")
    if progress.get("population_size", expected_size) != expected_size:
        raise ValueError("Builder progress population size changed")
    contract = progress.get("population_contract_sha256") or progress.get("last_shard", {}).get("contract_sha256")
    if contract is not None and contract != expected_contract:
        raise ValueError("Builder progress contract changed")
    if status != "complete":
        return "waiting"
    if (count != expected_size or progress.get("unique_ids") != expected_size or
            progress.get("population_contract_sha256") != expected_contract or not progress.get("identity_index_sha256")):
        raise ValueError("Complete status lacks exact population/identity coverage evidence")
    return "complete"


def builder_identity(pid):
    result = subprocess.run(["ps", "-p", str(pid), "-o", "lstart=,stat=,command="],
                            capture_output=True, text=True, timeout=10)
    if result.returncode or not result.stdout.strip():
        return None
    parts = result.stdout.strip().split(maxsplit=6)
    if len(parts) != 7 or "Z" in parts[5]:
        return None
    return {"pid": pid, "started": " ".join(parts[:5]), "command": parts[6]}


def require_builder_identity(actual, expected):
    if actual is None:
        raise RuntimeError("Bound population builder is no longer alive before complete status")
    if actual != expected:
        raise RuntimeError("Builder PID identity changed; refusing a reused or replacement process")


def verify_frozen_inputs(data, manifest):
    replay = (Path(data) / "replay").resolve()
    started, total_bytes = time.monotonic(), 0
    inputs = {**manifest["source_code_hashes"], **manifest["source_input_hashes"],
              **manifest.get("supplemental_generation_inputs", {})}
    for relative, expected in inputs.items():
        path = replay / relative
        if not path.resolve().is_relative_to(replay) or not path.is_file() or sha(path) != expected:
            raise ValueError("Frozen replay input changed: " + relative)
        total_bytes += path.stat().st_size
    return {"files": len(inputs), "bytes": total_bytes, "seconds": round(time.monotonic()-started, 3), "verified_utc": now()}


def completion_evidence(data, manifest):
    """Verify finished artifacts without running a sampler or writing population files."""
    import pyarrow.parquet as parquet
    data = Path(data)
    size, contract = manifest["population_size"], manifest["contract_sha256"]
    progress = read(data / "progress.json")
    if inspect_progress(progress, contract, size) != "complete":
        raise ValueError("Population is still building/indexing/aggregating")
    summary, catalog = read(data / "summary.json"), read(data / "properties.json")
    if summary.get("population_size") != size:
        raise ValueError("Final base summary population size differs")
    expected_properties = {p for p, d in catalog.items() if d.get("role") != "identifier"}
    if not expected_properties <= set(summary.get("properties", {})):
        raise ValueError("Final base summary is missing catalog properties")
    for ident in expected_properties:
        item = summary["properties"][ident]
        if item.get("total") != size or item.get("assigned", -1) + item.get("missing", -1) != size:
            raise ValueError("Final summary denominator is incomplete: " + ident)
    rows = 0
    paths = sorted((data / "shards").glob("part-*.parquet"))
    for path in paths:
        receipt = read(path.with_suffix(".json"))
        count = parquet.ParquetFile(path).metadata.num_rows
        if (receipt.get("contract_sha256") != contract or receipt.get("start") != rows or
                receipt.get("rows") != count or receipt.get("stop") != rows+count):
            raise ValueError("Original shard range/count/contract mismatch: " + path.name)
        rows += count
    if rows != size:
        raise ValueError("Actual materialized original Parquet rows do not equal canonical size")
    index = data / "identity.sqlite"
    if not index.is_file() or index.with_suffix(".sqlite.tmp").exists():
        raise ValueError("Identity index is absent or still being replaced")
    actual_index_sha = sha(index)
    if actual_index_sha != progress["identity_index_sha256"]:
        raise ValueError("Final identity index digest does not match builder completion")
    connection = sqlite3.connect("file:" + str(index) + "?mode=ro", uri=True)
    try:
        index_coverage = connection.execute('SELECT count(*), min("index"), max("index") FROM people').fetchone()
    finally:
        connection.close()
    if index_coverage != (size, 0, size-1):
        raise ValueError("Final identity index does not cover the whole population")
    sample = read(data / "biography-sample.json")
    expected_indices = manifest["biography_sample"]["indices"]
    people = sample.get("people", [])
    if (sample.get("indices") != expected_indices or [p["index"] for p in people] != expected_indices or
            len({p["uuid"] for p in people}) != len(expected_indices)):
        raise ValueError("Final biography identity linkage is missing or different")
    return {"verified_utc": now(), "materialized_rows": rows, "shards": len(paths),
            "base_summary_properties": len(expected_properties), "summary_sha256": sha(data / "summary.json"),
            "identity_index_sha256": actual_index_sha, "identity_index_coverage": list(index_coverage),
            "biography_sample_count": len(people), "progress": progress}


def verify_population_acceptance(receipt, manifest):
    expected = manifest["biography_sample"]["indices"]
    checks = receipt.get("checks", {})
    if (receipt.get("status") != "passed" or receipt.get("population_contract_sha256") != manifest["contract_sha256"] or
            receipt.get("population_size") != manifest["population_size"] or set(checks) != GATES or
            any(check.get("status") != "passed" for check in checks.values()) or
            checks["full_replay"].get("records_checked") != len(expected) or
            checks["full_replay"].get("indices") != expected):
        raise ValueError("Population acceptance lacks the five passed gates and exact canonical full-replay sample")


class Supervisor:
    def __init__(self, launch_path):
        self.launch_path, self.launch = Path(launch_path), read(launch_path)
        self.run_dir = self.launch_path.parent
        self.root, self.output = Path(self.launch["root"]), Path(self.launch["output"])
        self.data = self.output / "population"
        self.status = {"version": "population-acceptance-supervisor-1", "pid": os.getpid(),
            "launch_sha256": sha(launch_path), "state": "starting", "started_utc": now(), "stages": []}

    def event(self, state, **details):
        self.status.update(state=state, updated_utc=now(), **details)
        write(self.run_dir / "status.json", self.status)
        event = {"utc": now(), "state": state, **details}
        with (self.run_dir / "events.jsonl").open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(event, ensure_ascii=False, allow_nan=False) + "\n")
        print(json.dumps(event, ensure_ascii=False, allow_nan=False), flush=True)

    def remaining(self):
        remaining = self.launch["deadline_unix"] - time.time()
        if remaining <= 0:
            raise TimeoutError("Six-hour supervisor deadline expired; no further stage may start")
        return remaining

    def guards(self):
        self.remaining()
        manifest = check_manifest(self.data / "manifest.json")
        if sha(self.data / "manifest.json") != self.launch["population_manifest_sha256"]:
            raise ValueError("Frozen population manifest bytes changed after supervisor launch")
        for relative, expected in self.launch["operational_source_sha256"].items():
            if sha(self.root / relative) != expected or sha(self.run_dir / "implementation" / relative) != expected:
                raise ValueError("Operational source changed after supervisor launch: " + relative)
        return manifest

    def wait_for_build(self):
        while True:
            manifest = self.guards()
            progress = read(self.data / "progress.json")
            phase = inspect_progress(progress)
            if phase == "complete":
                evidence = completion_evidence(self.data, manifest)
                self.event("builder_complete_verified", completion=evidence)
                return manifest
            actual = builder_identity(self.launch["builder_identity"]["pid"])
            if actual != self.launch["builder_identity"]:
                # Completion may have been atomically committed during ps.
                progress = read(self.data / "progress.json")
                if inspect_progress(progress) == "complete":
                    continue
                require_builder_identity(actual, self.launch["builder_identity"])
            self.event("waiting_for_builder", builder_status=progress["status"],
                       completed_rows=progress["completed_rows"], builder_pid=actual["pid"])
            time.sleep(min(self.launch["poll_seconds"], self.remaining()))

    @staticmethod
    def stop_owned_process(process):
        if process.poll() is not None:
            return
        os.killpg(process.pid, signal.SIGTERM)
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait(timeout=10)

    def stage(self, name, command):
        manifest = self.guards()
        frozen = verify_frozen_inputs(self.data, manifest)
        self.remaining()
        log_path = self.run_dir / (name + ".log")
        stage = {"name": name, "command": [str(x) for x in command], "log": str(log_path), "started_utc": now(),
                 "status": "running", "frozen_inputs": frozen}
        started = time.monotonic()
        with log_path.open("w", encoding="utf-8") as log:
            process = subprocess.Popen(stage["command"], cwd=self.root, stdin=subprocess.DEVNULL,
                stdout=log, stderr=subprocess.STDOUT, start_new_session=True,
                env={**os.environ, "PYTHONUNBUFFERED": "1"})
            stage["pid"] = process.pid
            self.status["stages"].append(stage)
            self.event(name + "_running", current_stage=name)
            try:
                while True:
                    try:
                        code = process.wait(timeout=min(60, self.remaining()))
                        break
                    except subprocess.TimeoutExpired:
                        self.guards()
                stage.update(returncode=code, status="passed" if code == 0 else "failed")
                if code:
                    raise RuntimeError(f"{name} exited with status {code}; see {log_path}")
                self.guards()
            except BaseException:
                self.stop_owned_process(process)
                stage["status"] = "failed"
                raise
            finally:
                stage.update(finished_utc=now(), seconds=round(time.monotonic()-started, 3), log_sha256=sha(log_path))
        self.event(name + "_finished", current_stage=name)

    def run(self):
        try:
            manifest = self.wait_for_build()
            python, campaign = self.launch["python"], self.root / "src/release_campaign.py"
            self.stage("supplement", [python, campaign, "supplement", "--output", self.output, "--workers", "6"])
            supplemented = read(self.data / "supplement/progress.json")
            if supplemented.get("status") != "complete" or supplemented.get("rows") != SIZE or supplemented.get("population_contract_sha256") != CONTRACT:
                raise ValueError("Supplement command did not leave matching complete population progress")
            self.stage("validate_population", [python, campaign, "validate-population", "--output", self.output])
            acceptance = self.output / "population-acceptance.json"
            verify_population_acceptance(read(acceptance), manifest)
            self.guards()
            target = self.root / "reports/release-v4/population-acceptance.json"
            content = acceptance.read_bytes()
            temporary = target.with_suffix(target.suffix + ".tmp")
            temporary.write_bytes(content)
            temporary.replace(target)
            if target.read_bytes() != content or acceptance.read_bytes() != content:
                raise RuntimeError("Acceptance receipt changed during byte-identical publication")
            self.event("population_acceptance_verified", acceptance={"artifact": str(acceptance), "report": str(target),
                "sha256": hashlib.sha256(content).hexdigest(), "gates": sorted(GATES), "records_replayed": 100, "byte_identical": True})
            api_report = self.root / "reports/release-v4/population-api-acceptance.json"
            self.stage("api_acceptance", [python, self.root / "scripts/check_population_api.py", "--data", self.data,
                "--serve", "--output", api_report])
            api = read(api_report)
            if (api.get("passed") is not True or api.get("canonical_acceptance") != "passed" or
                    api.get("scope") != "canonical_10000000" or api.get("contract_sha256") != CONTRACT or
                    api.get("population_size") != SIZE or not api.get("checks") or any(c.get("passed") is not True for c in api["checks"])):
                raise ValueError("Canonical API receipt is not a complete passing acceptance")
            self.event("complete", current_stage=None, api_acceptance={"report": str(api_report), "sha256": sha(api_report),
                "checks": len(api["checks"]), "requests": len(api["requests"]), "latency": api["latency"]})
            return 0
        except BaseException as error:
            self.event("failed", error={"type": type(error).__name__, "message": str(error)},
                       policy="No further stage launched; original builder was never started/stopped/changed by this supervisor.")
            return 1


def initialize(args):
    root, output, directory = args.root.resolve(), args.output.resolve(), args.run_dir.resolve()
    manifest = check_manifest(output / "population/manifest.json")
    if len(manifest["biography_sample"]["indices"]) != 100:
        raise ValueError("Canonical manifest must declare exactly 100 replay indices")
    progress = read(output / "population/progress.json")
    inspect_progress(progress)
    identity = builder_identity(args.builder_pid)
    if identity is None or str(root / "src/population_fit_cache.py") + " run --data " + str(output / "population") not in identity["command"]:
        raise ValueError("Expected canonical cached population builder is not alive with the expected command")
    frozen = verify_frozen_inputs(output / "population", manifest)
    directory.mkdir(parents=True, exist_ok=False)
    hashes = {}
    for relative in OPERATIONAL_SOURCES:
        source, target = root / relative, directory / "implementation" / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        hashes[relative] = sha(source)
        if sha(target) != hashes[relative]:
            raise ValueError("Operational implementation changed during capture")
        target.chmod(0o444)
    launch = {"version": "population-acceptance-supervisor-1", "created_utc": now(), "root": str(root), "output": str(output),
        "python": sys.executable, "expected_contract_sha256": CONTRACT, "expected_population_size": SIZE,
        "deadline_unix": time.time()+6*60*60, "deadline_hours": 6, "poll_seconds": 60,
        "builder_identity": identity, "frozen_inputs": frozen, "population_manifest_sha256": sha(output / "population/manifest.json"),
        "operational_source_sha256": hashes, "policy": "Wait for completed original population; supplement six workers, validate exactly canonical100, copy acceptance, verify API. Never control base builder."}
    path = directory / "launch.json"
    write(path, launch)
    path.chmod(0o444)
    frozen = directory / "implementation/scripts/supervise_population_acceptance.py"
    os.execv(sys.executable, [sys.executable, str(frozen), "--launch", str(path)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--run-dir", type=Path)
    parser.add_argument("--builder-pid", type=int)
    parser.add_argument("--launch", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.launch:
        def interrupted(signum, frame):
            raise InterruptedError("Supervisor received signal " + str(signum))
        signal.signal(signal.SIGTERM, interrupted)
        signal.signal(signal.SIGINT, interrupted)
        return Supervisor(args.launch).run()
    if not all((args.root, args.output, args.run_dir, args.builder_pid)):
        parser.error("--root, --output, --run-dir and --builder-pid are required")
    initialize(args)


if __name__ == "__main__":
    raise SystemExit(main())
