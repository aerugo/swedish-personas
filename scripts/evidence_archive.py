"""Build, fetch, verify and restore immutable evidence archives without inference.

Restoration preserves repository-relative paths and refuses existing changed
files. Use a separate directory for historical source trees.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import tarfile
import tempfile

from setup_data import download, sha256, verify_archive

ROOT = Path(__file__).resolve().parents[1]


def safe_path(root, name):
    parts = PurePosixPath(name)
    if not parts.parts or parts.is_absolute() or ".." in parts.parts or "\\" in name or str(parts) != name:
        raise ValueError("Unsafe evidence path: " + name)
    target = Path(root) / name
    if target.is_symlink() or not target.resolve().is_relative_to(Path(root).resolve()):
        raise ValueError("Evidence path escapes destination: " + name)
    return target


def records(manifest):
    result = {}
    for row in manifest["files"]:
        safe_path(ROOT, row["path"])
        if row["path"] in result or type(row["bytes"]) is not int or row["bytes"] < 0:
            raise ValueError("Invalid or duplicate evidence entry")
        if len(row["sha256"]) != 64:
            raise ValueError("Invalid evidence checksum")
        result[row["path"]] = row
    return result


def build(root, manifest, output):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as zipped:
        with tarfile.open(fileobj=zipped, mode="w", format=tarfile.PAX_FORMAT) as archive:
            for name, row in sorted(records(manifest).items()):
                path = safe_path(root, name)
                if path.stat().st_size != row["bytes"] or sha256(path) != row["sha256"]:
                    raise ValueError("Evidence changed before archiving: " + name)
                entry = tarfile.TarInfo(name)
                entry.size, entry.mode, entry.mtime = row["bytes"], row.get("mode", 0o644), 0
                with path.open("rb") as stream:
                    archive.addfile(entry, stream)
    return {"bytes": output.stat().st_size, "sha256": sha256(output)}


def verify(manifest, archive_path, output=None):
    verify_archive(archive_path, manifest["archive"])
    expected = records(manifest)
    # Stage and verify the whole archive before restoring any file.
    with tempfile.TemporaryDirectory(prefix="personas-evidence-") as temporary:
        stage = Path(temporary)
        seen = set()
        with tarfile.open(archive_path, "r:gz") as archive:
            for member in archive:
                name = member.name
                if name in seen or name not in expected or not member.isfile():
                    raise ValueError("Unexpected, duplicate or unsafe archive entry: " + name)
                seen.add(name)
                row = expected[name]
                target = safe_path(stage, name)
                if member.size != row["bytes"]:
                    raise ValueError("Evidence member size mismatch: " + name)
                digest = hashlib.sha256()
                if output:
                    target.parent.mkdir(parents=True, exist_ok=True)
                with archive.extractfile(member) as source:
                    sink = target.open("wb") if output else None
                    try:
                        for chunk in iter(lambda: source.read(1024 * 1024), b""):
                            digest.update(chunk)
                            if sink:
                                sink.write(chunk)
                    finally:
                        if sink:
                            sink.close()
                if digest.hexdigest() != row["sha256"]:
                    raise ValueError("Evidence member checksum mismatch: " + name)
        if seen != set(expected):
            raise ValueError("Archive lacks manifest entries")
        if output:
            for name, row in expected.items():
                target = safe_path(output, name)
                if target.exists() and (not target.is_file() or sha256(target) != row["sha256"]):
                    raise ValueError("Refusing to overwrite changed file: " + name)
            for name, row in expected.items():
                target = safe_path(output, name)
                if not target.exists():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(stage / name, target)
                    target.chmod(row.get("mode", 0o644))
    return len(seen)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", help="Archive ID from evidence/archives.json")
    parser.add_argument("--file", type=Path, help="Verify an offline archive instead of downloading")
    parser.add_argument("--restore", type=Path, help="Restore original paths into this directory")
    parser.add_argument("--build", type=Path, help="Rebuild archive at this filename from --root")
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    index = json.loads((ROOT / "evidence/archives.json").read_text())
    record = {**index["archives"], **index.get("snapshots", {})}[args.archive]
    path = ROOT / record["manifest"]
    if sha256(path) != record["manifest_sha256"]:
        raise ValueError("Evidence manifest checksum mismatch")
    manifest = json.loads(path.read_text())
    if args.build:
        actual = build(args.root, manifest, args.build)
        if any(actual[k] != manifest["archive"][k] for k in actual):
            raise ValueError("Rebuilt archive differs from immutable release")
        print(json.dumps(actual))
        return
    archive_path = args.file or download(manifest, ROOT / ".cache/evidence")
    count = verify(manifest, archive_path, args.restore)
    print(json.dumps({"archive": args.archive, "status": "verified", "files": count,
                      "restored_to": str(args.restore) if args.restore else None}))


if __name__ == "__main__":
    main()
