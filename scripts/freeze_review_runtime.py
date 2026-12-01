"""Freeze or verify the source used by the separately recorded editorial layer."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_runtime(destination):
    """Verify an existing runtime without creating or changing any evidence."""
    destination = Path(destination).resolve()
    manifest_path = destination / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    if (manifest.get("version") != "editorial-runtime-1" or
            not isinstance(manifest.get("files"), dict) or not manifest["files"]):
        raise ValueError("Invalid editorial runtime manifest")
    actual = {str(path.relative_to(destination)) for path in (destination / "src").rglob("*.py")}
    if actual != set(manifest["files"]):
        raise ValueError("Unexpected or missing source in frozen editorial runtime")
    for relative, expected in manifest["files"].items():
        path = destination / relative
        if not path.is_file() or sha(path) != expected:
            raise ValueError("Frozen editorial runtime changed: " + relative)
    return {"status": "verified", "runtime": str(destination), "source_files": len(actual),
            "manifest_sha256": sha(manifest_path)}


def freeze(destination):
    destination = destination.resolve()
    manifest_path = destination / "manifest.json"
    if not manifest_path.exists():
        if destination.exists():
            raise ValueError("An incomplete runtime already exists; inspect it before proceeding")
        temporary = destination.with_name(destination.name + ".preparing")
        temporary.mkdir(parents=True, exist_ok=False)
        files = {}
        for source in sorted((ROOT / "src").rglob("*.py")):
            relative = source.relative_to(ROOT)
            target = temporary / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
            files[str(relative)] = sha(target)
        manifest = {"version": "editorial-runtime-1", "source_root": str(ROOT),
                    "files": files,
                    "scope": "Python source for Kimi editorial corrections; original generation runtime remains separate."}
        (temporary / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        temporary.rename(destination)
    return verify_runtime(destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/releases/v4/review-runtime")
    print(json.dumps(freeze(parser.parse_args().output)))
