"""Read-only public evidence routes for the local population report.

The repository is not a document root. Named documentation, source files
and current release evidence are the only paths reachable outside report_v4.
"""
from __future__ import annotations

import mimetypes
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
DOCUMENTS = frozenset((
    "HISTORICAL_FINDINGS_V4.md", "RELEASE_NOTES_V4.md", "NAME_FAMILY_BIRTHPLACES.md",
    "REPORT_UX.md", "PIPELINE_REPORT_V4.md", "RUNNING_ON_SLURM.md",
    "POPULATION_ACCEPTANCE_V4.md",
    "EVIDENCE.md", "PR_CLEANUP.md", "CODE_STRUCTURE.md", "RELEASE_FINALIZATION.md", "REVIEWING_V4.md", "FIELD_CLEANUP_V4.md"))
SOURCE_FILES = frozenset(name + ".py" for name in (
    "rich_sampling", "rich_pipeline", "rich_generate", "biography_polish", "rich_believability",
    "rich_temperament", "rich_temperament_aspects", "rich_work", "rich_styleguide",
    "rich_assessment", "rich_model_policy", "population_supplement", "population_fit_cache",
    "rich_birth_chronology", "rich_identity", "rich_migration_joint",
    "rich_reliability", "rich_religious_practice"))
NESTED_RELEASE_EVIDENCE = frozenset((
    "reports/release-v4/ui-fixture/checks.json",
    "reports/release-v4/browser-acceptance/checks.json",
    "reports/release-v4/current-revision.json"))
# Individual reader references; their containing folders are not public roots.
EVIDENCE_FILES = frozenset((
    "evidence/index.html", "evidence/properties.json",
    "config/release-v4.json", "config/population-api-evidence.schema.json",
    "research/rich_personas/methods/writer_styleguide_sv_v1.txt",
    "scripts/render_pipeline_report.py"))
PUBLIC_SUFFIXES = frozenset((".html", ".css", ".js", ".json", ".jsonl", ".md", ".txt", ".py",
    ".png", ".jpg", ".svg", ".canvas", ".pdf", ".csv", ".xlsx", ".parquet", ".jinja"))
def resolve_public_asset(route, frontend, root=ROOT):
    frontend, root = Path(frontend).resolve(), Path(root).resolve()
    name = unquote(route).lstrip("/") or "index.html"
    if "\\" in name or "%" in name or "\0" in name or any(part in {".", ".."} or part.startswith(".") for part in name.split("/")):
        return None
    if name.startswith("report_v4/"):
        name = name[len("report_v4/"):]
    local = frontend / name
    path = local
    if not local.is_file():
        parts = name.split("/")
        allowed = (len(parts) == 2 and parts[0] == "docs" and parts[1] in DOCUMENTS or
            len(parts) == 2 and parts[0] == "src" and parts[1] in SOURCE_FILES | {"rich_migration_integration.py", "rich_practices.py", "rich_relationships.py"} or
            len(parts) == 3 and parts[:2] == ["reports", "release-v4"] and Path(name).suffix in {".json", ".html", ".md", ".png"} or
            name in NESTED_RELEASE_EVIDENCE or name in EVIDENCE_FILES)
        if not allowed:
            return None
        path = root / name
    if path.suffix not in PUBLIC_SUFFIXES or not path.is_file() or path.resolve() != path:
        return None
    return path


def read_public_asset(route, frontend, root=ROOT):
    path = resolve_public_asset(route, frontend, root)
    if path is None:
        return None
    content = path.read_bytes()
    mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    if path.suffix in {".md", ".py", ".txt", ".jinja"}:
        mime = "text/plain; charset=utf-8"
    elif mime.startswith("text/"):
        mime += "; charset=utf-8"
    return content, mime
