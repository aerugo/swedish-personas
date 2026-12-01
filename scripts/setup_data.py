"""Install the exact, hash-verified runtime inputs for a source-only checkout.

No model inference, encoder training or generated population download occurs.
Only files explicitly listed as bundled in the manifest can be installed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import sys
import tarfile
import tempfile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
REFERENCE_INPUTS = frozenset({
    "artifacts/rich/baseline_v1/style_targets.json",
    "artifacts/rich/baseline_v1/v3_reference_subset.json",
})


def sha256(path):
    value = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def destination(root, name):
    parts = PurePosixPath(name)
    if (not parts.parts or parts.is_absolute() or ".." in parts.parts or "\\" in name or
            (parts.parts[0] not in {"data", "research"} and name not in REFERENCE_INPUTS)):
        raise ValueError("Unsafe runtime input path: " + name)
    path = Path(root) / str(parts)
    if path.is_symlink() or not path.resolve().is_relative_to(Path(root).resolve()):
        raise ValueError("Runtime input path escapes the checkout: " + name)
    return path


def load_manifest(path, root):
    manifest = json.loads(Path(path).read_text())
    if manifest.get("schema_version") != 1 or not manifest.get("files"):
        raise ValueError("Unsupported or empty runtime input manifest")
    seen = set()
    for record in manifest["files"]:
        destination(root, record["path"])
        if record["path"] in seen:
            raise ValueError("Duplicate runtime input: " + record["path"])
        seen.add(record["path"])
        if (type(record.get("bytes")) is not int or record["bytes"] < 0 or
                len(record.get("sha256", "")) != 64 or type(record.get("bundled")) is not bool):
            raise ValueError("Invalid runtime input record")
    return manifest


def inspect(root, manifest):
    missing, changed = [], []
    for record in manifest["files"]:
        path = destination(root, record["path"])
        if not path.exists():
            missing.append(record)
        elif not path.is_file() or path.stat().st_size != record["bytes"] or sha256(path) != record["sha256"]:
            changed.append(record)
    return missing, changed


def verify_archive(path, spec):
    if Path(path).stat().st_size != spec["bytes"] or sha256(path) != spec["sha256"]:
        raise ValueError("Runtime archive checksum/size mismatch; no inputs were installed")


def download(manifest, cache):
    spec = manifest["archive"]
    if not spec["url"].startswith("https://"):
        raise ValueError("Runtime asset download requires HTTPS")
    cache.mkdir(parents=True, exist_ok=True)
    target = cache / (spec["sha256"] + ".tar.gz")
    if target.exists():
        verify_archive(target, spec)
        return target
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=cache, suffix=".download", delete=False) as handle:
            temp = Path(handle.name)
            with urlopen(spec["url"], timeout=120) as response:
                received = 0
                while chunk := response.read(1024 * 1024):
                    received += len(chunk)
                    if received > spec["bytes"]:
                        raise ValueError("Runtime archive exceeds its declared size")
                    handle.write(chunk)
        verify_archive(temp, spec)
        temp.replace(target)
        return target
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def install(root, manifest, archive_path, repair=False):
    root = Path(root).resolve()
    missing, changed = inspect(root, manifest)
    tracked_issues = [r["path"] for r in missing + changed if not r["bundled"]]
    if tracked_issues:
        raise ValueError("Version-controlled inputs differ from this manifest; restore the matching checkout: " + ", ".join(tracked_issues))
    if changed and not repair:
        raise ValueError("Local runtime inputs differ; inspect them or use --repair: " + ", ".join(r["path"] for r in changed))
    verify_archive(archive_path, manifest["archive"])
    records = {r["path"]: r for r in manifest["files"] if r["bundled"]}
    wanted = {r["path"] for r in missing + changed}
    cache = root / ".cache/runtime-inputs"
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="install-", dir=cache) as temp:
        stage = Path(temp)
        with tarfile.open(archive_path, "r:gz") as archive:
            members = archive.getmembers()
            names = [entry.name for entry in members]
            if len(names) != len(set(names)) or set(names) != set(records):
                raise ValueError("Runtime archive members do not match the manifest")
            for entry in members:
                destination(root, entry.name)
                record = records[entry.name]
                if not entry.isfile() or entry.size != record["bytes"]:
                    raise ValueError("Invalid runtime archive entry: " + entry.name)
                path = stage / entry.name
                path.parent.mkdir(parents=True, exist_ok=True)
                with archive.extractfile(entry) as source, path.open("wb") as output:
                    shutil.copyfileobj(source, output, length=1024 * 1024)
                if sha256(path) != record["sha256"]:
                    raise ValueError("Runtime input checksum mismatch: " + entry.name)
        # All members are verified before any checkout input is replaced.
        for name in sorted(wanted):
            target = destination(root, name)
            target.parent.mkdir(parents=True, exist_ok=True)
            os.replace(stage / name, target)
    missing, changed = inspect(root, manifest)
    if missing or changed:
        raise ValueError("Runtime input verification failed after installation")
    return len(wanted)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--archive", type=Path, help="Use an already downloaded archive, including on an offline cluster")
    parser.add_argument("--check", action="store_true", help="Verify only; never download or modify inputs")
    parser.add_argument("--repair", action="store_true", help="Replace modified bundled inputs after verification")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    manifest = load_manifest(args.manifest or root / "config/runtime-inputs.json", root)
    missing, changed = inspect(root, manifest)
    if args.check:
        print(json.dumps({"status": "ready" if not missing and not changed else "incomplete",
                          "verified": len(manifest["files"]) - len(missing) - len(changed),
                          "missing": [r["path"] for r in missing], "changed": [r["path"] for r in changed]}, indent=2))
        return int(bool(missing or changed))
    if not missing and not changed:
        print(json.dumps({"status": "ready", "verified": len(manifest["files"]), "installed": 0}))
        return 0
    # Refuse modified source/input files before making a network request.
    if any(not r["bundled"] for r in missing + changed):
        raise ValueError("Version-controlled inputs are missing or modified; restore the matching checkout")
    if changed and not args.repair:
        raise ValueError("Local inputs differ; inspect them or rerun with --repair")
    archive = args.archive or download(manifest, root / ".cache/runtime-inputs")
    count = install(root, manifest, archive, repair=args.repair)
    print(json.dumps({"status": "ready", "verified": len(manifest["files"]), "installed": count}))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, tarfile.TarError) as error:
        print("Runtime setup failed: " + str(error), file=sys.stderr)
        raise SystemExit(1)
