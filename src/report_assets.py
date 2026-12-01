"""Read-only public evidence routes for the local population report.

The repository is not a document root. Named documentation, historical report
snapshots and release evidence are the only paths reachable outside report_v4.
"""
from __future__ import annotations

import html
import json
import mimetypes
import re
from functools import lru_cache
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
DOCUMENTS = frozenset((
    "HISTORICAL_FINDINGS_V4.md", "RELEASE_NOTES_V4.md", "NAME_FAMILY_BIRTHPLACES.md",
    "REPORT_UX.md", "PIPELINE_REPORT_V4.md", "RELEASE_V4_STATUS.md", "RELEASE_V4_POR.md", "RUNNING_ON_SLURM.md",
    "RICH_PERSONAS_POR.md", "POPULATION_ACCEPTANCE_V4.md",
    "EVIDENCE.md", "PR_CLEANUP.md", "CODE_STRUCTURE.md", "RELEASE_FINALIZATION.md", "REVIEWING_V4.md", "FIELD_CLEANUP_V4.md"))
SOURCE_FILES = frozenset(name + ".py" for name in (
    "rich_sampling", "rich_pipeline", "rich_generate", "biography_polish", "rich_believability",
    "rich_temperament", "rich_temperament_aspects", "rich_work", "rich_styleguide",
    "rich_assessment", "rich_model_policy", "population_supplement", "population_fit_cache",
    "rich_birth_chronology", "rich_identity", "rich_migration_joint",
    "rich_reliability", "rich_religious_practice"))
HISTORICAL_SOURCE_ALIASES = {
    "src/rich_personality_items.py": "experiments/archive/rich_personality_items.py",
    "src/rich_measurement_contracts.py": "experiments/archive/rich_measurement_contracts.py",
}
HISTORICAL_REPORTS = frozenset(("pipeline-anatomy-2026-11-30", "name-family-birthplaces-2026-12-01", "review-2026-11-30"))
NESTED_RELEASE_EVIDENCE = frozenset((
    "reports/release-v4/ui-fixture/checks.json",
    "reports/release-v4/browser-acceptance/checks.json",
    "reports/release-v4/historical-findings-inputs/biography-review-at-assessment.json"))
# Individual reader references; their containing folders are not public roots.
EVIDENCE_FILES = frozenset((
    "evidence/index.html", "evidence/properties.json",
    "config/release-v4.json", "config/population-api-evidence.schema.json",
    "experiments/archive/migration.json",
    "research/rich_personas/methods/writer_styleguide_sv_v1.txt",
    "scripts/render_pipeline_report.py"))
PUBLIC_SUFFIXES = frozenset((".html", ".css", ".js", ".json", ".jsonl", ".md", ".txt", ".py",
    ".png", ".jpg", ".svg", ".canvas", ".pdf", ".csv", ".xlsx", ".parquet", ".jinja"))
ARCHIVE = "artifacts/rich/gemma_current30_fresh20_verified/"
HISTORICAL_REPLAY = "reports/pipeline-anatomy-2026-11-30/frozen-replay/"


@lru_cache(maxsize=4)
def historical_replay_links(root):
    """Keep cited source-viewer files, without exposing the replay runtime tree."""
    path = root / "reports/pipeline-anatomy-2026-11-30/report-data.json"
    if not path.is_file() or path.resolve() != path:
        return frozenset()
    report = json.loads(path.read_text())
    paths = {item.get("source", "") for item in report.get("documents", {}).values()}
    paths.update("reports/pipeline-anatomy-2026-11-30/" + item.get("href", "")
        for item in report.get("source_files", []) + report.get("extra_input_files", []))
    # Tokenizers are local reconstruction inputs, not public model responses.
    return frozenset(p for p in paths if isinstance(p, str) and p.startswith(HISTORICAL_REPLAY)
                     and "tokenizer" not in p.split("/"))


def _public_historical_report(report):
    """Label private reconstruction inputs in the served copy; retain originals."""
    for item in report.get("extra_input_files", []):
        href = item.get("href")
        if isinstance(href, str) and href.startswith("frozen-replay/") and "tokenizer" in href.split("/"):
            item.update(href=None, availability="repository_only",
                availability_label="Local reconstruction input (repository only)",
                repository_path="reports/pipeline-anatomy-2026-11-30/" + href)
    return report


@lru_cache(maxsize=4)
def archive_links(root):
    """Only exact archived paths already cited by the public Eva report."""
    path = root / "reports/pipeline-anatomy-2026-11-30/report-data.json"
    if not path.is_file() or path.resolve() != path:
        return frozenset()
    documents = json.loads(path.read_text()).get("documents", {})
    paths = {item.get("source", "") for item in documents.values()}
    paths = {p for p in paths if isinstance(p, str) and p.startswith(ARCHIVE)}
    paths.update((ARCHIVE + "report.html", ARCHIVE + "profiles.jsonl",
                  "artifacts/rich/gemma_item_tendencies4_v1/report.html",
                  "artifacts/rich/gemma_item_tendencies4_v1/profiles.jsonl",
                  "artifacts/rich/gemma_item_tendencies4_v1/development_export/personas.parquet"))
    return frozenset(paths)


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
        allowed = (name == "hub_v3/README.md" or
            len(parts) == 2 and parts[0] == "docs" and parts[1] in DOCUMENTS or
            len(parts) == 2 and parts[0] == "src" and parts[1] in SOURCE_FILES | {"rich_migration_integration.py", "rich_practices.py", "rich_relationships.py"} or
            name in HISTORICAL_SOURCE_ALIASES or
            len(parts) >= 3 and parts[0] == "reports" and parts[1] in HISTORICAL_REPORTS
                and ("frozen-replay" not in parts[2:] or name in historical_replay_links(root))
                and name != "reports/pipeline-anatomy-2026-11-30/report-template.html" or
            len(parts) == 3 and parts[:2] == ["reports", "release-v4"] and Path(name).suffix in {".json", ".html", ".md", ".png"} or
            name in NESTED_RELEASE_EVIDENCE or name in EVIDENCE_FILES or
            name in archive_links(root))
        if not allowed:
            return None
        path = root / HISTORICAL_SOURCE_ALIASES.get(name, name)
    if path.suffix not in PUBLIC_SUFFIXES or not path.is_file() or path.resolve() != path:
        return None
    return path


def read_public_asset(route, frontend, root=ROOT):
    name = unquote(route).strip("/")
    if name == "reports/pipeline-anatomy-2026-11-30/exact-requests":
        links = [f'<li><a href="{stage}/{filename}">{html.escape(stage + " / " + filename)}</a></li>'
                 for stage in ("believability", "work", "temperament", "life", "prose")
                 for filename in ("01-system.txt", "02-user.txt", "request.json", "raw-response.txt", "accepted-stage.json")]
        return ('<!doctype html><meta charset=utf-8><base href="/reports/pipeline-anatomy-2026-11-30/exact-requests/"><title>Historical exact requests</title><h1>Historical prompts and final outputs</h1><ul>' + "".join(links) + "</ul>").encode(), "text/html; charset=utf-8"
    path = resolve_public_asset(route, frontend, root)
    if path is None:
        return None
    content = path.read_bytes()
    if path == Path(root).resolve() / "reports/pipeline-anatomy-2026-11-30/report-data.json":
        content = json.dumps(_public_historical_report(json.loads(content)), ensure_ascii=False, indent=2).encode()
    elif path == Path(root).resolve() / "reports/pipeline-anatomy-2026-11-30/report.html":
        # The historical page embeds the same data and builds its source table
        # dynamically. Project both copies without changing archived source bytes.
        embedded = re.search(rb'(<script id="report-data" type="application/json">)(.*?)(</script>)', content, re.DOTALL)
        anchor = b"a=E('a',f.path);a.href=f.href;td.append(a);"
        if embedded is None or content.count(anchor) != 1:
            raise ValueError("Historical report source-table projection no longer matches")
        data = json.dumps(_public_historical_report(json.loads(embedded[2])), ensure_ascii=False).replace("</", "<\\/").encode()
        content = content[:embedded.start(2)] + data + content[embedded.end(2):]
        content = content.replace(anchor, b"a=E(f.href?'a':'span',f.path);if(f.href){a.href=f.href}else{a.textContent+=' - '+f.availability_label;a.title=f.repository_path}td.append(a);")
    if re.fullmatch(r".+\.attempt\d+\.json", path.name) and ARCHIVE in path.as_posix():
        # A source link may point at an old transport envelope. Expose the same
        # public prompt/final-output fields as the current biography trace.
        envelope = json.loads(content)
        receipt = envelope.get("receipt", {})
        safe = {k: receipt[k] for k in ("model", "endpoint", "text", "usage", "request_sha256", "started_utc", "elapsed_seconds") if k in receipt}
        request = receipt.get("request", {})
        safe["request"] = {k: request[k] for k in ("model", "messages", "temperature", "max_tokens", "stream", "reasoning_effort", "response_format", "top_p", "seed") if k in request}
        content = json.dumps({"input_sha256": envelope.get("input_sha256"), "receipt": safe,
            "scope": "Public request and final answer; provider-internal reasoning and transport fields omitted."}, ensure_ascii=False, indent=2).encode()
    mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    if path.suffix in {".md", ".py", ".txt", ".jinja"}:
        mime = "text/plain; charset=utf-8"
    elif mime.startswith("text/"):
        mime += "; charset=utf-8"
    return content, mime
