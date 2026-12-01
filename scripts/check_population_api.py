"""Bounded HTTP acceptance against independent, read-only DuckDB queries.

Run after population generation, identity indexing and the foundation supplement:
  .venv-names/bin/python scripts/check_population_api.py --data PATH \
      --serve --output reports/release-v4/population-api-acceptance.json

For an already running report use --url http://127.0.0.1:8765 instead.
--fixture labels development evidence; it never accepts the canonical 10M release.
This checks the JSON feeding CSV export. Real browser downloads remain a separate
check in check_report_browser.mjs. No statistical sampler or model is invoked.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
import time
import unicodedata
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
VERSION = "population-api-acceptance-1"


def key(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def quoted(identifier):
    return '"' + identifier.replace('"', '""') + '"'


def folded(value):
    decomposed = unicodedata.normalize("NFKD", value).casefold()
    return " ".join("".join(c for c in decomposed if not unicodedata.combining(c)).split())


def typed(value, descriptor):
    if value is None:
        return None
    return json.loads(value) if descriptor["type"] in {"number", "boolean", "json"} else value


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@contextmanager
def report_server(args, evidence):
    if args.url:
        yield args.url.rstrip("/")
        return
    log_path = args.output.with_suffix(".server.log")
    with log_path.open("w", encoding="utf-8") as log:
        process = subprocess.Popen([sys.executable, str(ROOT / "src/population_store.py"),
            "--data", str(args.data), "--frontend", str(ROOT / "report_v4"), "--port", "0"],
            cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
        evidence["temporary_server"] = {"pid": process.pid, "log": str(log_path), "terminated": False}
        try:
            deadline = time.monotonic() + min(60, args.budget_seconds)
            while time.monotonic() < deadline:
                text = log_path.read_text(encoding="utf-8")
                match = re.search(r"Population report: (http://127\.0\.0\.1:\d+)", text)
                if match:
                    yield match[1]
                    break
                if process.poll() is not None:
                    raise RuntimeError("Temporary report server failed: " + text[-2000:])
                time.sleep(0.1)
            else:
                raise TimeoutError("Report server did not start within 60 seconds")
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=10)
            evidence["temporary_server"]["terminated"] = True


class Acceptance:
    def __init__(self, args, evidence, url):
        import duckdb
        self.args, self.evidence, self.url = args, evidence, url
        self.deadline = time.monotonic() + args.budget_seconds
        self.temporary = tempfile.TemporaryDirectory(prefix="population-api-oracle-")
        self.db = duckdb.connect(config={"threads": 2, "memory_limit": "2GB",
            "temp_directory": self.temporary.name, "max_temp_directory_size": "8GB"})
        shard_dir = args.data / "supplement/shards" if (args.data / "supplement/manifest.json").exists() else args.data / "shards"
        self.db.read_parquet(str(shard_dir / "*.parquet"), union_by_name=True).create_view("population")
        self.columns = {row[0] for row in self.sql("DESCRIBE population")}
        self.catalog = {}
        self.counts = {}

    def remaining(self):
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("Acceptance time budget exhausted")
        return remaining

    def sql(self, query, parameters=None):
        timeout = min(self.args.query_timeout, self.remaining())
        timer = threading.Timer(timeout, self.db.interrupt)
        timer.daemon = True
        started = time.monotonic()
        timer.start()
        try:
            rows = self.db.execute(query, parameters or []).fetchall()
        finally:
            timer.cancel()
        self.evidence["oracle_queries"].append({"seconds": round(time.monotonic()-started, 6),
            "sql": query, "parameters": parameters or [], "result_rows": len(rows)})
        return rows

    def request(self, route, *, expected_status=200, **parameters):
        requests = self.evidence["requests"]
        if len(requests) >= self.args.max_requests:
            raise RuntimeError("Acceptance request budget exhausted")
        params = {name: key(value) if isinstance(value, dict) else value for name, value in parameters.items()}
        address = self.url + route + ("?" + urlencode(params) if params else "")
        started = time.monotonic()
        status = None
        try:
            with urlopen(address, timeout=min(self.args.query_timeout, self.remaining())) as response:
                status, raw = response.status, response.read()
                mime = response.headers.get("Content-Type", "")
        except HTTPError as error:
            status, raw, mime = error.code, error.read(), error.headers.get("Content-Type", "")
        except Exception as error:
            requests.append({"route": route, "parameters": parameters, "seconds": round(time.monotonic()-started, 6),
                             "status": status, "error": str(error)})
            raise
        requests.append({"route": route, "parameters": parameters, "seconds": round(time.monotonic()-started, 6),
                         "status": status, "bytes": len(raw)})
        if status != expected_status or "application/json" not in mime:
            raise AssertionError(f"HTTP {status}, MIME {mime}; expected JSON {expected_status}: {route}")
        return json.loads(raw)

    def check(self, name, actual, expected, **details):
        passed = actual == expected
        self.evidence["checks"].append({"name": name, "passed": passed, "actual": actual,
                                         "expected": expected, **details})
        return passed

    def column(self, ident):
        return quoted(ident) if ident in self.columns else "NULL"

    def count_check(self, name, filters, predicate, parameters=None):
        expected = self.sql("SELECT count(*) FROM population WHERE " + predicate, parameters)[0][0]
        actual = self.request("/api/count", filters=filters)["count"]
        self.check(name, actual, expected, filters=filters)
        return expected

    def distribution(self, ident, limit=1000, filters=None, predicate="TRUE", parameters=None):
        descriptor = self.catalog[ident]
        column, parameters = self.column(ident), parameters or []
        actual = self.request("/api/distribution", property=ident, limit=limit, filters=filters or {})
        total, assigned = self.sql(f"SELECT count(*), count({column}) FROM population WHERE {predicate}", parameters)[0]
        self.check("distribution.denominators." + ident, [actual["total"], actual["assigned"], actual["missing"]],
                   [total, assigned, total-assigned], filters=filters or {})
        if descriptor["type"] == "json":
            self.check("distribution.structured." + ident, [actual.get("presentation"), actual["values"], actual["distinct"]],
                       ["structured", [], None])
            self.check("distribution.children." + ident, sorted(actual["children"]),
                       sorted(p for p, d in self.catalog.items() if d.get("parent") == ident))
        else:
            expected_rows = self.sql(f"SELECT {column}, count(*) AS frequency FROM population WHERE {predicate} "
                f"AND {column} IS NOT NULL GROUP BY {column} ORDER BY frequency DESC, {column} LIMIT ?", [*parameters, limit])
            expected = [[typed(value, descriptor), n] for value, n in expected_rows]
            self.check("distribution.values." + ident, [[r["value"], r["count"]] for r in actual["values"]], expected)
            distinct = self.sql(f"SELECT count(DISTINCT {column}) FROM population WHERE {predicate}", parameters)[0][0]
            self.check("distribution.truncation." + ident, [actual["distinct"], actual["truncated"]], [distinct, distinct > limit])
        if descriptor["type"] == "number":
            low, high, mean = self.sql(f"SELECT min(CAST({column} AS DOUBLE)), max(CAST({column} AS DOUBLE)), "
                f"avg(CAST({column} AS DOUBLE)) FROM population WHERE {predicate}", parameters)[0]
            self.check("distribution.extrema." + ident, [actual["min"], actual["max"]], [low, high])
            mean_correct = actual["mean"] is None if mean is None else math.isclose(actual["mean"], mean, rel_tol=1e-12, abs_tol=1e-10)
            self.check("distribution.mean." + ident, mean_correct, True, actual_mean=actual["mean"], expected_mean=mean)
            bins = actual["bins"]
            self.check("distribution.histogram_conservation." + ident, sum(b["count"] for b in bins), assigned)
            if bins:
                # Check every reported interval independently, including boundary ownership.
                expressions, bounds = [], []
                for b in bins:
                    operator = "<" if b.get("max_exclusive") else "<="
                    expressions.append(f"count(*) FILTER (WHERE CAST({column} AS DOUBLE) >= ? AND CAST({column} AS DOUBLE) {operator} ?)")
                    bounds.extend([b["min"], b["max"]])
                expected_bins = list(self.sql("SELECT " + ", ".join(expressions) + f" FROM population WHERE {predicate}",
                                             [*bounds, *parameters])[0])
                self.check("distribution.histogram_intervals." + ident, [b["count"] for b in bins], expected_bins)
        if ident.startswith("component."):
            availability = "availability." + ident.split(".")[1]
            if availability in self.columns:
                raw_reasons = self.sql(f"SELECT {quoted(availability)}, count(*) FROM population WHERE {predicate} "
                    f"AND {column} IS NULL GROUP BY {quoted(availability)}", parameters)
                expected = sorted([["field not present within assigned structured value" if reason == "assigned" and ident.count(".") > 1
                    else reason or "unrecorded", n] for reason, n in raw_reasons])
                self.check("distribution.unavailable." + ident,
                           sorted([[r["reason"], r["count"]] for r in actual["unavailable"]]), expected)
        return actual

    def cross(self, x, y, filters=None, predicate="TRUE", parameters=None, limit=10000):
        parameters = parameters or []
        actual = self.request("/api/crosstab", x=x, y=y, limit=limit, filters=filters or {})
        xc, yc = self.column(x), self.column(y)
        rows = self.sql(f"SELECT {xc}, {yc}, count(*) FROM population WHERE {predicate} GROUP BY {xc}, {yc}", parameters)
        expected = {key([typed(a, self.catalog[x]), typed(b, self.catalog[y])]): n for a, b, n in rows}
        returned = {key([r["x"], r["y"]]): r["count"] for r in actual["cells"]}
        self.check(f"crosstab.total.{x}.{y}", actual["total"], sum(expected.values()))
        self.check(f"crosstab.truncated.{x}.{y}", actual["truncated"], len(expected) > limit)
        if len(expected) <= limit:
            self.check(f"crosstab.cells.{x}.{y}", returned, expected)
        else:
            valid = len(returned) == limit and all(expected.get(k) == n for k, n in returned.items())
            self.check(f"crosstab.bounded_cells.{x}.{y}", valid, True, returned_count=len(returned), full_cells=len(expected))
            self.check(f"crosstab.bounded_order.{x}.{y}", sorted(returned.values(), reverse=True),
                       sorted(expected.values(), reverse=True)[:limit])

    def search(self, name, query="", offset=0, limit=5, filters=None, predicate="TRUE", parameters=None, mode="contains"):
        parameters = list(parameters or [])
        actual = self.request("/api/search", q=query, offset=offset, limit=limit, filters=filters or {}, mode=mode)
        if query:
            normalized = folded(query)
            if re.fullmatch("[0-9a-f]{32}", normalized):
                predicate += " AND uuid = ?"
                parameters.append(normalized)
            elif normalized.isdigit() and int(normalized) <= 2**63-1:
                predicate += ' AND "index" = ?'
                parameters.append(int(normalized))
            elif mode == "prefix":
                predicate += " AND (starts_with(search_name, ?) OR starts_with(search_last, ?))"
                parameters.extend([normalized, normalized])
            else:
                for token in normalized.split():
                    predicate += " AND contains(search_name, ?)"
                    parameters.append(token)
        total = self.sql("SELECT count(*) FROM population WHERE " + predicate, parameters)[0][0]
        expected = self.sql('SELECT "index", uuid, name, CAST("base.age" AS INTEGER), "base.sex", "base.kommun", "base.lan" '
                            'FROM population WHERE ' + predicate + ' ORDER BY "index" LIMIT ? OFFSET ?', [*parameters, limit, offset])
        fields = ["index", "uuid", "name", "age", "sex", "kommun", "lan"]
        self.check("search." + name, {"results": actual["results"], "total": actual["total"], "offset": actual["offset"], "limit": actual["limit"]},
                   {"results": [dict(zip(fields, row)) for row in expected], "total": total, "offset": offset, "limit": limit})
        self.check("search.age_type." + name, all(type(r["age"]) is int for r in actual["results"]), True)
        return actual

    def person(self, identifier, expected_index):
        actual = self.request("/api/person/" + str(identifier))
        rows = self.sql('SELECT * FROM population WHERE "index" = ?', [expected_index])
        if not rows:
            self.check("person.absent." + str(identifier), actual, None)
            return
        names = [row[0] for row in self.sql("DESCRIBE population")]
        row = dict(zip(names, rows[0]))
        self.check("person.identity." + str(identifier), [actual["index"], actual["uuid"], actual["name"]],
                   [row["index"], row["uuid"], row["name"]])
        expected = {ident: typed(row.get(ident), descriptor) for ident, descriptor in self.catalog.items() if ident in self.columns}
        # Keep per-person evidence compact: exact comparison plus hashes and differing IDs.
        self.check("person.properties." + str(identifier), key(actual["properties"]) == key(expected), True,
            property_count=len(expected), differing_properties=sorted(p for p in set(expected) | set(actual["properties"])
                if key(expected.get(p)) != key(actual["properties"].get(p))),
            expected_sha256=hashlib.sha256(key(expected).encode()).hexdigest())
        for prefix, field in (("availability.", "availability"), ("origin.", "origins")):
            expected = {p[len(prefix):]: value for p, value in row.items() if p.startswith(prefix) and value is not None}
            self.check("person." + field + "." + str(identifier), actual[field], expected)

    def run(self):
        manifest = json.loads((self.args.data / "manifest.json").read_text())
        self.evidence["contract_sha256"] = manifest["contract_sha256"]
        self.evidence["population_size"] = manifest["population_size"]
        if manifest.get("projection"):
            receipt = json.loads((self.args.data / "projection-acceptance.json").read_text())
            self.check("readiness.projection", [receipt.get("status"), receipt.get("population_size"), receipt.get("parent_contract_sha256")],
                       ["passed", manifest["population_size"], manifest["contract_sha256"]])
        else:
            supplement = json.loads((self.args.data / "supplement/manifest.json").read_text())
            self.check("readiness.supplement", [supplement.get("status"), supplement.get("rows"), supplement.get("population_contract_sha256")],
                       ["complete", manifest["population_size"], manifest["contract_sha256"]])
        integrity = self.sql('SELECT count(*), count(DISTINCT "index"), count(DISTINCT uuid), min("index"), max("index") FROM population')[0]
        n = integrity[0]
        self.check("population.integrity", list(integrity), [manifest["population_size"]]*3 + [0, manifest["population_size"]-1])
        self.check("release.population_size", n, n if self.args.fixture else 10_000_000)
        metadata = self.request("/api/metadata")
        self.check("metadata.identity", [metadata["contract_sha256"], metadata["population_size"], metadata["materialized_count"],
                   metadata["status"], metadata.get("foundation_outcomes_complete")], [manifest["contract_sha256"], n, n, "complete", True])
        descriptors = self.request("/api/properties")
        self.catalog = {d["id"]: d for d in descriptors}
        expected_catalog = json.loads((self.args.data / "properties.json").read_text())
        if (self.args.data / "supplement/properties.json").exists():
            expected_catalog.update(json.loads((self.args.data / "supplement/properties.json").read_text()))
        self.check("catalog.identifiers", sorted(self.catalog), sorted(expected_catalog))
        self.check("catalog.no_duplicates", len(descriptors), len(self.catalog))
        self.check("catalog.declared_types", {p: d["type"] for p, d in self.catalog.items()},
                   {p: d["type"] for p, d in expected_catalog.items()})
        self.check("catalog.physical_coverage", sorted(p for p in self.columns if p.startswith(("base.", "component.")) and p not in self.catalog), [])
        self.check("catalog.explanatory_metadata", [p for p, d in self.catalog.items() if not d.get("label") or not d.get("domain")
                   or not d.get("unit") or d.get("type") not in {"categorical", "number", "boolean", "json"}], [])
        identifiers = sorted(self.catalog)
        for start in range(0, len(identifiers), 40):
            batch = identifiers[start:start+40]
            counts = self.sql("SELECT " + ", ".join(f"count({self.column(p)})" for p in batch) + " FROM population")[0]
            self.counts.update(zip(batch, counts))
        summary = self.request("/api/summary")
        properties = summary["properties"]
        aggregate_identifiers = [p for p in identifiers if self.catalog[p].get("role") != "identifier"]
        self.check("summary.population_size", summary["population_size"], n)
        self.check("summary.all_property_ids", sorted(properties), aggregate_identifiers)
        failures = []
        for ident, expected_assigned in self.counts.items():
            if self.catalog[ident].get("role") == "identifier":
                continue
            item = properties.get(ident, {})
            if [item.get("total"), item.get("assigned"), item.get("missing")] != [n, expected_assigned, n-expected_assigned]:
                failures.append(ident)
        self.check("summary.all_property_denominators", failures, [], properties_checked=len(aggregate_identifiers),
                   identifiers_checked_separately=len(identifiers)-len(aggregate_identifiers))
        self.evidence["property_coverage"] = [{"id": p, "type": d["type"], "domain": d["domain"], "physical_column": p in self.columns,
            "assigned": self.counts[p], "missing": n-self.counts[p]} for p, d in sorted(self.catalog.items())]
        self.count_check("count.all", {}, "TRUE")
        self.count_check("count.null_base", {"base.occupation": [None]}, '"base.occupation" IS NULL')
        self.count_check("count.false_employee", {"component.grounded_employee_register_member": [False]},
                         '"component.grounded_employee_register_member" = ?', ["false"])
        self.count_check("count.null_employee", {"component.grounded_employee_register_member": [None]},
                         '"component.grounded_employee_register_member" IS NULL')
        self.count_check("count.false_or_null_employee", {"component.grounded_employee_register_member": [False, None]},
                         '("component.grounded_employee_register_member" = ? OR "component.grounded_employee_register_member" IS NULL)', ["false"])
        self.count_check("count.source_unknown_education", {"component.grounded_education_code": ["US"]},
                         '"component.grounded_education_code" = ?', ["US"])
        self.count_check("count.source_unknown_occupation", {"component.grounded_occupation_register_code": ["0002"]},
                         '"component.grounded_occupation_register_code" = ?', ["0002"])
        self.count_check("count.inclusive_age", {"base.age": {"min": 17, "max": 25}}, 'CAST("base.age" AS INTEGER) BETWEEN 17 AND 25')
        self.count_check("count.exclusive_age", {"base.age": {"min": 17, "max": 25, "max_exclusive": True}},
                         'CAST("base.age" AS INTEGER) >= 17 AND CAST("base.age" AS INTEGER) < 25')
        self.count_check("count.and_filters", {"base.age": {"min": 17, "max": 25}, "component.grounded_employee_register_member": [False, None]},
                         'CAST("base.age" AS INTEGER) BETWEEN 17 AND 25 AND ("component.grounded_employee_register_member" = ? '
                         'OR "component.grounded_employee_register_member" IS NULL)', ["false"])
        self.count_check("count.empty_subset", {"base.age": {"min": 120}}, 'CAST("base.age" AS INTEGER) >= 120')
        self.count_check("count.literal_sql_characters", {"base.sex": ["x' OR 1=1 --"]}, '"base.sex" = ?', ["x' OR 1=1 --"])

        selections = ["base.sex", "base.county_code", "base.age_is_lower_bound", "base.occupation", "component.grounded_education_code",
            "component.grounded_employee_register_member", "component.grounded_health_self_report.outcome",
            "component.grounded_health_self_report", "component.personality_big_five.openness"]
        for ident in selections:
            self.distribution(ident)
        age = self.distribution("base.age", limit=3)
        if age["bins"]:
            b = age["bins"][0]
            filters = {"base.age": {"min": b["min"], "max": b["max"], "max_exclusive": b["max_exclusive"]}}
            operator = "<" if b["max_exclusive"] else "<="
            self.count_check("count.clicked_histogram_bin", filters, f'CAST("base.age" AS DOUBLE) >= ? AND CAST("base.age" AS DOUBLE) {operator} ?',
                             [b["min"], b["max"]])
        child = next((p for p in identifiers if p.startswith("component.") and p.count(".") > 1 and 0 < self.counts[p] < n), None)
        if child:
            self.distribution(child)
        self.distribution("base.sex", filters={"base.age": {"min": 120}}, predicate='CAST("base.age" AS INTEGER) >= 120')
        self.distribution("base.age", filters={"base.age": {"min": 120}}, predicate='CAST("base.age" AS INTEGER) >= 120')
        self.cross("base.sex", "base.county_code")
        self.cross("component.grounded_employee_register_member", "component.grounded_health_self_report.outcome")
        self.cross("base.sex", "component.grounded_education_code", {"base.age": {"max": 30}}, 'CAST("base.age" AS INTEGER) <= 30')
        self.cross("base.age", "base.county_code", limit=3)

        first = self.sql('SELECT "index", uuid, name, search_name, "base.sex" FROM population ORDER BY "index" LIMIT 1')[0]
        last = self.sql('SELECT "index", uuid, name, search_name, "base.sex" FROM population ORDER BY "index" DESC LIMIT 1')[0]
        unicode = self.sql("SELECT name, search_name FROM population WHERE regexp_matches(name, '[^\\x00-\\x7F]') ORDER BY \"index\" LIMIT 1")
        self.check("search.unicode_fixture_present", bool(unicode), True)
        if unicode:
            full_name, normalized = unicode[0]
            self.check("search.stored_normalization", normalized, folded(full_name))
            self.search("unicode_full_name", full_name)
            self.search("unicode_folded_uppercase", normalized.upper())
            tokens = folded(full_name).split()
            fragment = " ".join(token[1:-1] if len(token) > 3 else token for token in tokens)
            self.search("middle_token_fragments", fragment)
            self.search("surname_prefix", tokens[-1][:3], mode="prefix")
        duplicate = self.sql('SELECT name, count(*) FROM population WHERE "index" < 100000 GROUP BY name HAVING count(*) > 1 ORDER BY 2 DESC, 1 LIMIT 1')
        if duplicate:
            self.search("duplicate_name", duplicate[0][0], limit=2)
        if not self.args.fixture:
            self.check("search.duplicate_name_present", bool(duplicate), True)
        self.evidence["duplicate_name_check"] = "tested" if duplicate else "no duplicate in first 100000 records; canonical fixture requirement pending"
        self.search("first_page")
        self.search("last_page", offset=max(0, n-5))
        self.search("terminal_page", offset=n)
        if n > 100005:
            self.search("beyond_old_100000_limit", offset=100001)
        self.evidence["deep_pagination_above_100000"] = "tested" if n > 100005 else "pending canonical run; fixture has fewer than 100006 records"
        self.search("last_uuid", last[1])
        self.search("last_index", str(last[0]))
        self.search("all_digit_uuid", "9"*32)
        self.search("literal_sql_characters", "x' OR 1=1 --")
        self.search("uuid_and_filter", last[1], filters={"base.sex": [last[4]]}, predicate='"base.sex" = ?', parameters=[last[4]])
        self.person(0, 0)
        self.person(last[0], last[0])
        self.person(last[1], last[0])
        self.person(n, n)

        for name, route, parameters in [
            ("unknown_property", "/api/count", {"filters": {"base.age;DROP TABLE population": [1]}}),
            ("oversized_page", "/api/search", {"limit": 101}),
            ("offset_beyond_population", "/api/search", {"offset": n+1}),
            ("categorical_range", "/api/count", {"filters": {"base.sex": {"min": 0}}}),
            ("bad_exclusive_flag", "/api/count", {"filters": {"base.age": {"max": 20, "max_exclusive": "yes"}}}),
            ("oversized_distribution", "/api/distribution", {"property": "base.sex", "limit": 1001}),
        ]:
            error = self.request(route, expected_status=400, **parameters)
            self.check("validation." + name, isinstance(error.get("error"), str), True)
        self.count_check("count.after_invalid_queries", {}, "TRUE")
        self.evidence["csv_input_contract"] = {
            "verified": "HTTP values preserve false, null counts, source-unknown codes, exact count/denominator and bounded table semantics.",
            "browser_download": "Separate check_report_browser.mjs gate; this runner does not claim to execute the frontend CSV exporter.",
            "frontend_format": "UTF-8 BOM, CRLF, quoted cells with doubled embedded quotes; value null is literal null, boolean false is literal false; missing share blank for assigned-only denominator.",
            "truncation": "CSV contains the displayed bounded value table plus missing row; histograms/counts still cover all matching records. Structured parent export is disabled."
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    server = parser.add_mutually_exclusive_group(required=True)
    server.add_argument("--url")
    server.add_argument("--serve", action="store_true")
    parser.add_argument("--fixture", action="store_true")
    parser.add_argument("--query-timeout", type=float, default=120)
    parser.add_argument("--budget-seconds", type=float, default=1200)
    parser.add_argument("--max-requests", type=int, default=100)
    parser.add_argument("--max-api-seconds", type=float, default=10,
                        help="Maximum measured time for any single request; latency distribution is also recorded")
    args = parser.parse_args()
    if min(args.query_timeout, args.budget_seconds, args.max_requests, args.max_api_seconds) <= 0:
        parser.error("Budgets must be positive")
    args.data, args.output = args.data.resolve(), args.output.resolve()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    evidence = {"version": VERSION, "started_utc": datetime.now(timezone.utc).isoformat(), "scope": "fixture" if args.fixture else "canonical_10000000",
        "canonical_acceptance": "pending" if args.fixture else "running", "passed": False, "data": str(args.data),
        "implementation_sha256": digest(Path(__file__)), "source_sha256": {name: digest(ROOT / name) for name in (
            "src/population_store.py", "src/report_assets.py", "report_v4/app.js")},
        "bounds": {"max_requests": args.max_requests, "query_timeout_seconds": args.query_timeout,
                   "budget_seconds": args.budget_seconds, "max_api_seconds": args.max_api_seconds,
                   "oracle_threads": 2, "oracle_memory_limit": "2GB", "oracle_temporary_disk_limit": "8GB", "browser_csv_gate": "separate"},
        "server_runtime_verification": "Owned temporary server uses recorded workspace sources" if args.serve else
            "External server contract and values verified; recorded source hashes describe the caller workspace, not a remote code attestation",
        "checks": [], "requests": [], "oracle_queries": []}
    started, acceptance = time.monotonic(), None
    try:
        supplement = args.data / "supplement/manifest.json"
        manifest = json.loads((args.data / "manifest.json").read_text())
        if not (manifest.get("projection") and manifest.get("foundation_outcomes_complete")):
            if not supplement.exists() or json.loads(supplement.read_text()).get("status") != "complete":
                raise ValueError("Complete foundation supplement or verified projection required before API acceptance")
        with report_server(args, evidence) as url:
            evidence["url"] = url
            acceptance = Acceptance(args, evidence, url)
            acceptance.run()
        slow = [{"route": r["route"], "parameters": r["parameters"], "seconds": r["seconds"]}
                for r in evidence["requests"] if r["seconds"] > args.max_api_seconds]
        acceptance.check("latency.bounded_responses", slow, [])
        evidence["passed"] = all(check["passed"] for check in evidence["checks"])
    except Exception as error:
        evidence["error"] = {"type": type(error).__name__, "message": str(error)}
    finally:
        if acceptance:
            acceptance.db.close()
            acceptance.temporary.cleanup()
        evidence["seconds"] = round(time.monotonic()-started, 6)
        evidence["finished_utc"] = datetime.now(timezone.utc).isoformat()
        if not args.fixture:
            evidence["canonical_acceptance"] = "passed" if evidence["passed"] else "failed"
        timings = sorted(r["seconds"] for r in evidence["requests"])
        evidence["latency"] = {"requests": len(timings), "median_seconds": timings[len(timings)//2] if timings else None,
            "p95_seconds": timings[min(len(timings)-1, math.ceil(len(timings)*.95)-1)] if timings else None,
            "max_seconds": max(timings) if timings else None, "method": "Sequential requests including first-use queries; independent oracle scans run between requests; not a concurrent load benchmark."}
        args.output.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": evidence["passed"], "scope": evidence["scope"], "canonical_acceptance": evidence["canonical_acceptance"],
        "checks": len(evidence["checks"]), "failed_checks": [c["name"] for c in evidence["checks"] if not c["passed"]],
        "requests": len(evidence["requests"]), "seconds": evidence["seconds"], "error": evidence.get("error"), "output": str(args.output)}, indent=2))
    return 0 if evidence["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
