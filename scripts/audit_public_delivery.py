"""Inspect the final locally served report without publishing or saving secrets.

Static inventory uses the finalizer's exact route policy. Dynamic checks fetch
the complete biography bundle, every public trace and the 100 sampled records
from an already running loopback server. This is a bounded content audit, not
an exhaustive detector or a scan of every population row.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import html
import io
import json
import re
import sys
import zipfile
import zlib
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import build_opener, ProxyHandler, HTTPRedirectHandler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from report_assets import read_public_asset
from finalize_release import public_asset_inventory, AUDIT_EXCLUSIONS, CONTRACT

PATTERNS = {
    "private_key_pem": rb"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----",
    "provider_api_key_prefix": rb"\b(?:sk-[A-Za-z0-9_-]{20,}|nvapi-[A-Za-z0-9_-]{20,})\b",
    "aws_access_key_id": rb"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b",
    "github_token": rb"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})\b",
    "slack_token": rb"\bxox[baprs]-[A-Za-z0-9-]{20,}\b",
    "literal_bearer_token": rb"(?i)\bBearer\s+[A-Za-z0-9._~+/-]{24,}",
    "literal_secret_assignment": rb"(?i)[\"']?(?:api[_-]?key|client[_-]?secret|access[_-]?token|password)[\"']?\s*[:=]\s*[\"']([A-Za-z0-9_./+\-=]{24,})[\"']",
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Inspection:
    def __init__(self, credential):
        if not credential:
            raise ValueError("A nonempty credential is required for the exact-byte check")
        self.credential = credential
        self.findings, self.reasoning, self.parse_errors = [], [], []

    def bytes(self, data, route, scope="served_bytes"):
        counts = {"configured_credential_exact_match": data.count(self.credential)}
        counts.update({kind: sum(1 for _ in re.finditer(pattern, data)) for kind, pattern in PATTERNS.items()})
        self.findings.extend({"route": route, "kind": kind, "count": count,
                              "scope": scope, "served_sha256": sha(data)}
                             for kind, count in counts.items() if count)

    def value(self, value, route, parts=()):
        if isinstance(value, dict):
            for key, child in value.items():
                self.bytes(key.encode(), route, "decoded_object_key")
                location = (*parts, key)
                if key in {"reasoning_content", "reasoning", "thinking", "analysis"} and child:
                    provider = key == "reasoning_content" or (
                        any(p in parts for p in ("response", "choices", "raw_response", "message"))
                        and not any(p in parts for p in ("request", "messages")))
                    text = child if isinstance(child, str) else json.dumps(child, ensure_ascii=False, sort_keys=True)
                    self.reasoning.append({"route": route, "json_pointer": "/" + "/".join(
                        str(p).replace("~", "~0").replace("/", "~1") for p in location),
                        "field": key, "value_type": type(child).__name__, "text_character_count": len(text),
                        "provider_context_candidate": provider, "value_sha256": sha(text.encode())})
                self.value(child, route, location)
        elif isinstance(value, list):
            for index, child in enumerate(value):
                self.value(child, route, (*parts, index))
        elif isinstance(value, str):
            self.bytes(value.encode(), route, "decoded_string_value")
            if value.lstrip().startswith(("{", "[")):
                try:
                    embedded = json.loads(value)
                except ValueError:
                    pass
                else:
                    self.value(embedded, route, (*parts, "<embedded-json>"))

    def content(self, data, route, suffix):
        self.bytes(data, route)
        try:
            if suffix == ".json":
                self.value(json.loads(data), route)
            elif suffix == ".jsonl":
                for index, line in enumerate(data.splitlines()):
                    if line.strip():
                        self.value(json.loads(line), route, (index,))
            elif suffix == ".html":
                self.bytes(html.unescape(data.decode("utf-8", errors="replace")).encode(), route, "decoded_html_entities")
                blocks = re.findall(rb"<script\b[^>]*type=[\"']application/json[\"'][^>]*>(.*?)</script>", data, re.S | re.I)
                for index, block in enumerate(blocks):
                    self.value(json.loads(block), route, ("html_json_script", index))
        except (ValueError, UnicodeDecodeError) as error:
            self.parse_errors.append({"route": route, "error_type": type(error).__name__})

    def binary(self, data, route, suffix):
        chunks, count = [], 0
        if suffix == ".parquet":
            import pyarrow.parquet as pq
            table = pq.read_table(io.BytesIO(data))
            rows = table.to_pylist()
            self.value(rows, route, ("decoded_parquet",))
            chunks, count = [json.dumps(rows, ensure_ascii=False, default=str).encode()], table.num_rows
            kind = "decoded_parquet_rows"
        elif suffix == ".xlsx":
            with zipfile.ZipFile(io.BytesIO(data)) as book:
                chunks = [book.read(name) for name in book.namelist() if name.endswith(".xml")]
            for chunk in chunks:
                for node in ET.fromstring(chunk).iter():
                    self.value(node.text, route, ("decoded_xlsx",))
                    self.value(node.tail, route, ("decoded_xlsx",))
                    self.value(node.attrib, route, ("decoded_xlsx",))
            count, kind = len(chunks), "decompressed_xlsx_xml_parts"
        elif suffix == ".pdf":
            for stream in re.findall(rb"stream\r?\n(.*?)\r?\nendstream", data, re.S):
                try:
                    chunks.append(zlib.decompress(stream))
                except zlib.error:
                    pass
            count, kind = len(chunks), "decompressed_pdf_deflate_streams_not_complete_text_or_ocr"
        else:
            return None
        for chunk in chunks:
            self.bytes(chunk, route, kind)
        return {"route": route, "kind": kind, "units_decoded": count,
                "decoded_bytes_scanned": sum(map(len, chunks)), "source_sha256": sha(data)}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError("Audit endpoints must not redirect")


def loopback_opener(base_url):
    parsed = urlparse(base_url)
    if (parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "::1"}
            or parsed.username or parsed.password or parsed.path not in {"", "/"}
            or parsed.query or parsed.fragment):
        raise ValueError("Use an HTTP loopback origin without credentials or path")
    return build_opener(ProxyHandler({}), NoRedirect())


def serialized_result(result, credential):
    data = (json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode()
    if credential in data:
        raise ValueError("Refusing to output an audit containing the configured credential")
    return data


def validate_public_trace(trace):
    """Receipt containers have an explicit allowlist, including rejected attempts."""
    allowed = {"model", "endpoint", "text", "usage", "request_sha256", "started_utc", "elapsed_seconds",
               "request", "finish_reason", "response_model"}
    request_keys = {"model", "messages", "temperature", "max_tokens", "stream", "reasoning_effort",
                    "response_format", "top_p", "seed"}
    stage_keys = {"stage", "stage_name", "attempt", "status", "validation", "receipt", "input_sha256",
                  "original_receipt_sha256", "recovery", "accepted_result", "editorial_layer"}
    if set(trace) - {"id", "stages", "scope", "editorial_revision"} or not trace.get("stages"):
        raise ValueError("Unexpected public trace envelope")
    for stage in trace["stages"]:
        receipt = stage["receipt"]
        request = receipt["request"]
        if set(stage) - stage_keys or set(receipt) - allowed or set(request) - request_keys:
            raise ValueError("Public trace contains a non-allowlisted provider container field")
        if any(set(message) != {"role", "content"} or not isinstance(message["content"], str)
               for message in request["messages"]):
            raise ValueError("Unexpected provider message in public trace")


def audit(root, credential, base_url):
    root = Path(root).resolve()
    scan, assets, binary = Inspection(credential), [], []
    inventory = public_asset_inventory(root)
    for route, relative in inventory.items():
        content, mime = read_public_asset(route, root / "report_v4", root)
        source = (root / relative).read_bytes() if relative else None
        suffix = Path(relative).suffix if relative else ".html"
        scan.content(content, route, suffix)
        check = scan.binary(content, route, suffix)
        if check:
            binary.append(check)
        assets.append({"route": route, "source_path": relative, "served_bytes": len(content),
                       "served_sha256": sha(content), "mime": mime,
                       **({"source_sha256": sha(source), "sanitized": content != source} if source is not None else {})})
    builder = root / "reports/pipeline-anatomy-2026-11-30/build_report.py"
    constants = {sha(n.value.encode()) for n in ast.walk(ast.parse(builder.read_text()))
                 if isinstance(n, ast.Constant) and isinstance(n.value, str)}
    for candidate in scan.reasoning:
        if (candidate["field"] == "analysis" and "/categories/C" in candidate["json_pointer"]
                and candidate["value_sha256"] in constants and not candidate["provider_context_candidate"]):
            candidate["classification"] = "authored_historical_report_annotation"
            candidate["origin_evidence"] = {"path": str(builder.relative_to(root)),
                "sha256": sha(builder.read_bytes()), "exact_builder_string_constant_match": True}

    population = root / "artifacts/releases/v4/population"
    bundle = json.loads((population / "biographies.json").read_bytes())
    ids = {item["id"] for item in bundle["items"]}
    traces = {path.stem: path for path in (population / "biography-traces").glob("*.json")}
    manifest = json.loads((population / "manifest.json").read_bytes())
    if len(bundle["items"]) != 100 or len(ids) != 100 or ids != set(traces) or manifest["contract_sha256"] != CONTRACT:
        raise ValueError("The complete canonical 100-biography delivery is required")
    opener, dynamic = loopback_opener(base_url), []

    def fetch(route, expected=None):
        with opener.open(base_url.rstrip("/") + route, timeout=120) as response:
            if response.status != 200 or "application/json" not in response.headers.get("Content-Type", ""):
                raise ValueError("Unexpected audit response: " + route)
            data = response.read(64 * 1024 * 1024 + 1)
        if len(data) > 64 * 1024 * 1024:
            raise ValueError("Audit response too large: " + route)
        value = json.loads(data)
        if expected is not None and value != expected:
            raise ValueError("Served JSON differs from exact delivered file: " + route)
        scan.content(data, route, ".json")
        dynamic.append({"route": route, "served_sha256": sha(data), "served_bytes": len(data)})
        return value

    metadata = fetch("/api/metadata")
    if metadata.get("contract_sha256") != CONTRACT or metadata.get("population_size") != 10_000_000:
        raise ValueError("Server is not the canonical 10M population")
    fetch("/api/properties")
    fetch("/api/summary")
    fetch("/api/biographies", bundle)
    for identifier in sorted(ids):
        trace = fetch("/api/trace/" + identifier, json.loads(traces[identifier].read_bytes()))
        validate_public_trace(trace)
        person = fetch("/api/person/" + identifier)
        if not isinstance(person, dict) or person.get("uuid") != identifier:
            raise ValueError("Server returned a different sampled person")
    failures = bool(scan.findings or scan.parse_errors or any(
        item["provider_context_candidate"] or "classification" not in item for item in scan.reasoning))
    return {"schema_version": "public-artifact-audit-1", "assessed_utc": datetime.now(timezone.utc).isoformat(),
        "status": "review_candidates_found" if failures else "passed_final_public_delivery",
        "population_contract_sha256": CONTRACT,
        "scope": "Exact static public routes plus actual loopback responses for the canonical 100-biography delivery. No publication.",
        "dynamic_scope": "Fetched and inspected metadata, property catalog, summary, full biography bundle, all100 public traces and all100 sampled statistical person records. Trace and biography JSON equals its delivered file. This does not scan all10M person rows or every possible query result; canonical API acceptance separately checks query correctness and scope.",
        "credential_check": {"configured_file_read": True, "exact_credential_written_or_printed": False,
            "matches": sum(f["count"] for f in scan.findings if f["kind"] == "configured_credential_exact_match")},
        "implementation_sha256": sha(Path(__file__).read_bytes()),
        "serving_implementation": {"path": "src/report_assets.py", "sha256": sha((root / "src/report_assets.py").read_bytes())},
        "inventory_exclusions": sorted(AUDIT_EXCLUSIONS), "assets": assets,
        "secret_pattern_findings": scan.findings, "reasoning_text_candidates": scan.reasoning,
        "json_parse_errors": scan.parse_errors, "binary_container_checks": binary, "dynamic_responses": dynamic,
        "canonical_public_trace_count_at_assessment": len(traces),
        "canonical_public_trace_sha256": {str(path.relative_to(root)): sha(path.read_bytes()) for path in traces.values()},
        "pending_final_checks": ["Resolve flagged content before acceptance."] if failures else [],
        "limitations": ["No image OCR or complete font-aware PDF extraction. PDF Deflate streams, workbook XML and decoded Parquet rows are inspected.",
            "A bounded pattern scan cannot prove the absence of every possible secret. Authored historical analysis is classified by exact builder constants.",
            "Control receipts listed in inventory_exclusions must be scanned separately at seal because their hashes depend on this audit."],
        "summary": {"served_routes": len(assets), "served_bytes": sum(a["served_bytes"] for a in assets),
            "dynamic_responses": len(dynamic), "secret_pattern_candidates": len(scan.findings),
            "json_parse_errors": len(scan.parse_errors), "reasoning_named_text_fields": len(scan.reasoning)}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--key-file", type=Path, required=True)
    parser.add_argument("--base-url")
    parser.add_argument("--check-controls", action="store_true",
                        help="Inspect excluded control receipts locally; print a result without writing another receipt")
    args = parser.parse_args()
    credential = args.key_file.read_bytes().strip()
    if args.check_controls:
        scan = Inspection(credential)
        checked = {}
        for relative in sorted(AUDIT_EXCLUSIONS):
            path = ROOT / relative
            if path.exists():
                data = path.read_bytes()
                scan.content(data, "/" + relative, ".json")
                checked[relative] = sha(data)
        passed = bool(checked) and not (scan.findings or scan.parse_errors or scan.reasoning)
        result = {"status": "passed_control_receipt_scan" if passed else "review_candidates_found",
                  "files_sha256": checked, "findings": scan.findings,
                  "json_parse_errors": scan.parse_errors, "reasoning_text_candidates": scan.reasoning}
        print(serialized_result(result, credential).decode())
        return 0 if passed else 1
    if not args.base_url:
        parser.error("--base-url is required unless --check-controls is used")
    loopback_opener(args.base_url)
    result = audit(ROOT, credential, args.base_url)
    data = serialized_result(result, credential)
    target = ROOT / "reports/release-v4/public-artifact-audit-final.json"
    target.write_bytes(data)
    print(json.dumps({"status": result["status"], "summary": result["summary"]}))
    return 0 if result["status"] == "passed_final_public_delivery" else 1


if __name__ == "__main__":
    raise SystemExit(main())
