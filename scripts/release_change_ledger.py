"""Produce reviewable source comparisons without staging or changing Git history.

Large source datasets and generated personas are deliberately outside the text
patches. Their independent frozen manifests are the reproducibility record.
"""
import difflib
import hashlib
import json
import subprocess
import tarfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "reports/release-v4"
TEXT = {".py", ".md", ".txt", ".html", ".css", ".js", ".mjs", ".sh", ".sbatch", ".yml", ".yaml"}
FOLDERS = ("src", "tests", "scripts", "docs", "research", "experiments", "report_v4", "slurm", "config")
SKIP = {"__pycache__", ".venv", ".venv-names", ".cache", "node_modules", "pretrained", "raw"}


def sha(content):
    return hashlib.sha256(content).hexdigest() if content is not None else None


def selected(relative):
    path = Path(relative)
    if any(part in SKIP for part in path.parts):
        return False
    if len(path.parts) == 1:
        return path.name in {".gitignore", "README.md", "LICENSE-CODE", "LICENSE-DATA", "Open Population Report.command"} or path.name.startswith("requirements")
    if relative == "experiments/archive/migration.json":
        return True
    return path.parts[0] in FOLDERS and (path.suffix in TEXT or path.parts[0] == "config" and path.suffix == ".json")


def status(before, after):
    return "unchanged" if before == after else "added" if before is None else "removed" if after is None else "modified"


def patch(path, before, after):
    def lines(content):
        # Unified patches count LF-delimited lines. str.splitlines() also splits
        # embedded CR and Unicode separators, which would corrupt hunk counts.
        parts = (content or b"").decode("utf-8").split("\n")
        return [part + "\n" for part in parts[:-1]] + ([parts[-1]] if parts[-1] else [])

    with path.open("w", encoding="utf-8", newline="") as output:
        for relative in sorted(set(before) | set(after)):
            old, new = before.get(relative), after.get(relative)
            if old == new:
                continue
            old_lines, new_lines = lines(old), lines(new)
            for line in difflib.unified_diff(old_lines, new_lines,
                fromfile="a/" + relative if old is not None else "/dev/null",
                tofile="b/" + relative if new is not None else "/dev/null"):
                output.write(line)
                if not line.endswith("\n"):
                    output.write("\n\\ No newline at end of file\n")


def main():
    baseline = json.loads((REPORT / "baseline/manifest.json").read_text())
    commit = baseline["v3_commit"]
    tracked = subprocess.check_output(["git", "ls-tree", "-r", "--name-only", commit], cwd=ROOT).decode().splitlines()
    v3 = {path: subprocess.check_output(["git", "show", commit + ":" + path], cwd=ROOT)
          for path in tracked if selected(path)}
    inherited = dict(v3)
    with tarfile.open(REPORT / "baseline/inherited-source.tar.gz") as archive:
        for item in archive.getmembers():
            if item.isfile() and selected(item.name):
                inherited[item.name] = archive.extractfile(item).read()
    candidate = {}
    for folder in FOLDERS:
        for path in (ROOT / folder).rglob("*"):
            relative = str(path.relative_to(ROOT))
            if path.is_file() and selected(relative):
                candidate[relative] = path.read_bytes()
    for path in ROOT.iterdir():
        if path.is_file() and selected(path.name):
            candidate[path.name] = path.read_bytes()
    entries = []
    inherited_hashes = {}
    for path, content in inherited.items():
        inherited_hashes.setdefault(sha(content), []).append(path)
    for path in sorted(set(v3) | set(inherited) | set(candidate)):
        old, middle, new = v3.get(path), inherited.get(path), candidate.get(path)
        if old == middle == new:
            continue
        entries.append({"path": path, "v3_to_inherited": status(old, middle),
            "campaign": status(middle, new), "cumulative": status(old, new),
            "v3_sha256": sha(old), "inherited_sha256": sha(middle), "candidate_sha256": sha(new),
            "candidate_bytes": len(new) if new is not None else None,
            "exact_inherited_content_at": inherited_hashes.get(sha(new), []) if new is not None and middle != new else []})
    folder = REPORT / "source-diff"
    folder.mkdir(exist_ok=True)
    for name, old, new in (("01-v3-to-inherited.patch", v3, inherited),
                            ("02-inherited-to-candidate.patch", inherited, candidate),
                            ("03-v3-to-candidate.patch", v3, candidate)):
        patch(folder / name, old, new)
    result = {"generated_utc": datetime.now(timezone.utc).isoformat(), "v3_commit": commit,
        "baseline_captured_utc": baseline["captured_utc"],
        "scope": "Code, tests, current documentation, historical notes, UI, configuration and source-review text. Binary/source datasets, generated populations, provider receipts and large report evidence are not source patches; use their independent manifests.",
        "source_file_counts": {"v3": len(v3), "inherited": len(inherited), "candidate": len(candidate)},
        "campaign_counts": dict(Counter(item["campaign"] for item in entries)),
        "patches": {path.name: {"bytes": path.stat().st_size, "sha256": sha(path.read_bytes())} for path in folder.glob("*.patch")},
        "files": entries}
    (folder / "change-ledger.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({key: value for key, value in result.items() if key != "files"}, indent=2))


if __name__ == "__main__":
    main()
