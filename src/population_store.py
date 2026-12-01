"""Compact, exact statistical population values and read-only exploration.

Every Parquet row is a real deterministic rich-sampler draw. Source evidence and
the replay contract are shared; no biography is required to count a person.
Identifiers are indexed in SQLite, while DuckDB scans only selected properties.
"""
from __future__ import annotations

import argparse
import bisect
import json
import math
import re
import sqlite3
import threading
import unicodedata
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

VERSION = "rich-population-store-1"
IDENTIFIERS = {"uuid", "name", "first_name", "last_name"}
EXCLUDE_BASE = {"grounded_dossier", "naming_receipt", "family_birthplace_receipt"}


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def normalize_name(value):
    """Search fold only; stored/displayed Unicode names remain unchanged."""
    text = unicodedata.normalize("NFKD", str(value)).casefold()
    return " ".join("".join(c for c in text if not unicodedata.combining(c)).split())


def quote_identifier(value):
    return '"' + value.replace('"', '""') + '"'


def encode(value):
    return None if value is None else value if isinstance(value, str) else canonical(value)


def value_type(value):
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, (dict, list)):
        return "json"
    return "categorical"


def flatten_value(identifier, value, label, metadata, output, catalog):
    output[identifier] = encode(value)
    if catalog.get(identifier, {}).get("never_assigned_in_shard"):
        del catalog[identifier]
    descriptor = catalog.setdefault(identifier, {
        "id": identifier, "label": label, "type": value_type(value),
        "role": "property", **metadata})
    if value is not None and descriptor.get("type") == "categorical":
        descriptor["type"] = value_type(value)
    if isinstance(value, dict):
        for key, child in value.items():
            flatten_value(identifier + "." + key, child, label + " · " + key,
                          {**metadata, "parent": identifier}, output, catalog)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            flatten_value(identifier + "." + str(index), child,
                          label + " · item " + str(index+1),
                          {**metadata, "parent": identifier, "list_position": index}, output, catalog)


def project_row(row, catalog=None):
    """Preserve every base value, component value and unavailable reason.

    All property columns use canonical strings to keep shards schema-compatible
    even when rare first occurrences, nulls and structured values differ. Numeric
    metadata permits typed filtering and exact integer-score histograms.
    """
    catalog = {} if catalog is None else catalog
    base = row["base"]
    output = {"index": int(row["index"]), "uuid": row["id"],
              "name": base["name"], "search_name": normalize_name(base["name"]),
              "search_last": normalize_name(base["last_name"] + " " + base["first_name"])}
    for key, value in base.items():
        if key in EXCLUDE_BASE or value is None:
            continue
        flatten_value("base." + key, value, key.replace("_", " "),
                      {"domain": "demographics", "unit": "person", "source_ids": [],
                       "role": "identifier" if key in IDENTIFIERS else "property"}, output, catalog)
    present = set()
    for assignment in row["components"]["assignments"]:
        ident = assignment["id"]
        if ident in present:
            raise ValueError("Duplicate assignment: " + ident)
        present.add(ident)
        metadata = {k: assignment[k] for k in (
            "domain", "unit", "reference_period", "reference_year", "source_ids", "notes",
            "value_labels", "eligible_population", "narrative_policy") if k in assignment}
        metadata.setdefault("domain", "other")
        flatten_value("component." + ident, assignment["value"],
                      assignment.get("label_sv", ident), metadata, output, catalog)
        output["availability." + ident] = "assigned"
        output["origin." + ident] = assignment.get("origin", "unknown")
    for item in row["components"]["unavailable"]:
        if not isinstance(item, dict):
            continue
        ident = item.get("id")
        if not ident:
            continue
        if ident in present:
            continue
        output["availability." + ident] = item.get("reason", "unavailable")
        catalog.setdefault("component." + ident, {
            "id": "component." + ident, "label": ident, "domain": "unavailable",
            "type": "categorical", "unit": "unestablished", "role": "property",
            "source_ids": item.get("source_ids", []), "never_assigned_in_shard": True})
    for ident in present:
        catalog["component." + ident].pop("never_assigned_in_shard", None)
    return output


def decode(value, descriptor):
    if value is None:
        return None
    if descriptor.get("type") in {"number", "boolean", "json"}:
        return json.loads(value)
    return value


def merge_catalog(target, incoming):
    for ident, descriptor in incoming.items():
        old = target.get(ident)
        if old is None or old.get("never_assigned_in_shard"):
            target[ident] = descriptor
            continue
        if descriptor.get("never_assigned_in_shard"):
            continue
        for key in ("source_ids", "notes"):
            target[ident][key] = list(dict.fromkeys(old.get(key, []) + descriptor.get(key, [])))
        if isinstance(descriptor.get("value_labels"), dict):
            target[ident].setdefault("value_labels", {}).update(descriptor["value_labels"])


def enrich_catalog(catalog, registry):
    """Explain stored values without changing the frozen statistical projection."""
    components = {item["id"]: item for item in registry.get("components", [])}
    sources = registry.get("sources", {})
    base_groups = {
        "education_level": ("education", ["scb_education_2025"]),
        "occupation": ("work", ["scb_occupation_2024"]),
        "occupation_code": ("work", ["scb_occupation_2024"]),
        "industry": ("work", ["scb_industry_2024"]),
        "employment_status": ("work", ["scb_occupation_2024", "scb_education_denominator_2024"]),
        "country_of_birth": ("migration", ["name_family_birthplaces_model"]),
        "country_of_birth_code": ("migration", ["name_family_birthplaces_model"]),
        "background": ("migration", ["scb_background_2025", "name_family_birthplaces_model"]),
        "parent_birth_countries": ("family", ["scb_parent_origin_2025", "name_family_birthplaces_model"]),
        "kommun": ("geography", ["scb_municipalities_2025"]),
        "kommun_code": ("geography", ["scb_municipalities_2025"]),
        "lan": ("geography", ["scb_population_2025"]),
        "county_code": ("geography", ["scb_population_2025"]),
        "country": ("geography", []),
    }
    domains = {
        "household_person_position": "household", "household_resident_child_count_group": "household",
        "person_registered_housing_form": "housing",
        "foreign_birth_country": "migration", "migration_residence_history": "migration",
        "registered_own_child_count_group": "family", "parental_loss_by_age18": "family",
        "parental_loss_by_current_age": "family", "child_registered_family_type": "family",
        "personal_religious_affiliation": "religion", "religion_personal_importance": "religion",
    }
    for ident, descriptor in catalog.items():
        parts = ident.split(".")
        root = parts[1] if len(parts) > 1 else ident
        if ident.startswith("base."):
            if root in base_groups:
                descriptor["domain"], descriptor["source_ids"] = base_groups[root]
            elif root in {"age", "age_is_lower_bound", "sex", "registered_sex_code", "marital_status"}:
                descriptor["source_ids"] = ["scb_population_2025"]
            elif root in {"name", "first_name", "last_name"}:
                descriptor["source_ids"] = ["name_family_birthplaces_model"]
            if root == "age":
                descriptor["measurement_scale"] = "Completed years; 100 represents the open 100+ source band."
            if root in {"sex", "registered_sex_code"}:
                descriptor["notes"] = list(dict.fromkeys(descriptor.get("notes", []) + [
                    "Registered source sex category; does not establish gender identity or pronouns."]))
        else:
            definition = components.get(root, {})
            if descriptor.get("domain") in {"other", "unavailable"}:
                descriptor["domain"] = definition.get("domain") or domains.get(root) or descriptor["domain"]
                if root.startswith("household_") or root.startswith("boat_"):
                    descriptor["domain"] = "housing" if "housing" in root else "household"
                elif root.startswith("personality_"):
                    descriptor["domain"] = "personality"
                elif root.startswith("crime_"):
                    descriptor["domain"] = "recorded_legal_history"
                elif root.startswith("health_"):
                    descriptor["domain"] = "health"
            if descriptor.get("label") == root and definition.get("label_sv"):
                descriptor["label"] = definition["label_sv"]
            for key in ("eligible_population", "reference_period", "reference_year", "narrative_policy"):
                if descriptor.get(key) is None and definition.get(key) is not None:
                    descriptor[key] = definition[key]
            descriptor["notes"] = list(dict.fromkeys(descriptor.get("notes", []) + definition.get("notes", [])))
            if descriptor.get("never_assigned_in_shard"):
                descriptor["notes"] = list(dict.fromkeys(descriptor["notes"] + [
                    "No final value is assigned by this recipe. The recorded availability reason explains the scope or evidence gap."]))
            if root in {"personality_big_five", "personality_bfas_aspects"}:
                descriptor["measurement_scale"] = "Modeled T score: 50 + 10z, rounded to integers and clipped to 20–80; not a measured individual test result."
        descriptor["source_labels"] = [sources.get(s, {}).get("title") or sources.get(s, {}).get("title_sv") or sources.get(s, {}).get("name") or s
                                       for s in descriptor.get("source_ids", [])]
        descriptor["source_urls"] = [sources[s]["url"] for s in descriptor.get("source_ids", [])
                                     if sources.get(s, {}).get("url")]
    return catalog


class PopulationStore:
    def __init__(self, directory):
        import duckdb
        self.directory = Path(directory).resolve()
        self.manifest = json.loads((self.directory / "manifest.json").read_text())
        self.catalog = json.loads((self.directory / "properties.json").read_text())
        self.shard_directory = self.directory / "shards"
        self.supplement = None
        supplement_path = self.directory / "supplement" / "manifest.json"
        if supplement_path.exists():
            self.supplement = json.loads(supplement_path.read_text())
            if (self.supplement.get("status") != "complete" or
                    self.supplement.get("population_contract_sha256") != self.manifest.get("contract_sha256") or
                    self.supplement.get("rows") != self.manifest["population_size"]):
                raise ValueError("Supplement does not match the complete population contract")
            merge_catalog(self.catalog, json.loads((supplement_path.parent / "properties.json").read_text()))
            self.shard_directory = supplement_path.parent / "shards"
        registry_path = self.directory / "registry.json"
        enrich_catalog(self.catalog, json.loads(registry_path.read_text()) if registry_path.exists() else {})
        self.connection = duckdb.connect()
        self.connection.execute("SET threads=2")
        self.connection.execute("SET memory_limit='4GB'")
        self.lock = threading.RLock()
        pattern = str(self.shard_directory / "*.parquet")
        self.connection.read_parquet(pattern, union_by_name=True).create_view("people")
        self.columns = {r[0] for r in self.connection.execute("DESCRIBE people").fetchall()}
        self.shard_ranges = []
        for path in self.shard_directory.glob("part-*.parquet"):
            match = re.fullmatch(r"part-(\d+)-(\d+)\.parquet", path.name)
            if match:
                self.shard_ranges.append((int(match[1]), int(match[2]), str(path)))
        self.shard_ranges.sort()
        self.shard_starts = [start for start, _, _ in self.shard_ranges]
        self.sqlite = None
        identity = self.directory / "identity.sqlite"
        if identity.exists():
            self.sqlite = sqlite3.connect("file:" + str(identity) + "?mode=ro", uri=True, check_same_thread=False)
            self.sqlite.row_factory = sqlite3.Row

    def close(self):
        self.connection.close()
        if self.sqlite:
            self.sqlite.close()

    def properties(self):
        return sorted(self.catalog.values(), key=lambda p: (p.get("domain", ""), p["id"]))

    def metadata(self):
        with self.lock:
            count = self.connection.execute("SELECT count(*) FROM people").fetchone()[0]
        return {**self.manifest, "materialized_count": count,
                "supplement": self.supplement,
                "foundation_outcomes_complete": self.supplement is not None or self.manifest.get("foundation_outcomes_complete", False),
                "status": "complete" if count == self.manifest["population_size"] else "partial"}

    def summary(self):
        path = self.directory / "summary.json"
        return json.loads(path.read_text()) if path.exists() else {"population_size": self.metadata()["materialized_count"], "properties": {}}

    def _column(self, ident):
        if ident not in self.catalog:
            raise ValueError("Unknown property: " + str(ident))
        return quote_identifier(ident) if ident in self.columns else "NULL"

    def _where(self, filters=None):
        clauses, params = [], []
        if not isinstance(filters or {}, dict) or len(filters or {}) > 24:
            raise ValueError("Expected at most 24 property filters")
        for ident, value in (filters or {}).items():
            column = self._column(ident)
            if isinstance(value, dict):
                if self.catalog[ident].get("type") != "number" or set(value) - {"min", "max", "max_exclusive"}:
                    raise ValueError("Ranges require a numeric property")
                if "max_exclusive" in value and (type(value["max_exclusive"]) is not bool or "max" not in value):
                    raise ValueError("max_exclusive requires a boolean and a maximum")
                for key, operator in (("min", ">="), ("max", "<=")):
                    if key in value:
                        if type(value[key]) not in (int, float) or not math.isfinite(value[key]):
                            raise ValueError("Range bound must be finite")
                        if key == "max" and value.get("max_exclusive"):
                            operator = "<"
                        clauses.append(f"TRY_CAST({column} AS DOUBLE) {operator} ?")
                        params.append(value[key])
            else:
                values = value if isinstance(value, list) else [value]
                if not values or len(values) > 200:
                    raise ValueError("Expected one to 200 filter values")
                choices = [encode(v) for v in values if v is not None]
                term = []
                if choices:
                    term.append(column + " IN (" + ",".join("?" for _ in choices) + ")")
                    params.extend(choices)
                if None in values:
                    term.append(column + " IS NULL")
                clauses.append("(" + " OR ".join(term) + ")")
        return " AND ".join(clauses) or "TRUE", params

    def count(self, filters=None):
        where, params = self._where(filters)
        with self.lock:
            return self.connection.execute("SELECT count(*) FROM people WHERE " + where, params).fetchone()[0]

    def distribution(self, property_id, filters=None, limit=200):
        if not 1 <= int(limit) <= 1000:
            raise ValueError("Distribution limit must be between 1 and 1000")
        column = self._column(property_id)
        where, params = self._where(filters)
        descriptor = self.catalog[property_id]
        with self.lock:
            structured = descriptor.get("type") == "json"
            distinct_query = "NULL" if structured else f"count(DISTINCT {column})"
            total, assigned, distinct = self.connection.execute(
                f"SELECT count(*), count({column}), {distinct_query} FROM people WHERE {where}", params).fetchone()
            values = [] if structured else self.connection.execute(
                f"SELECT {column}, count(*) AS n FROM people WHERE {where} AND {column} IS NOT NULL GROUP BY 1 ORDER BY n DESC, 1 LIMIT ?",
                [*params, int(limit)]).fetchall()
            stats = {}
            unavailable = []
            if property_id.startswith("component."):
                availability = "availability." + property_id.split(".")[1]
                if availability in self.columns:
                    reason_column = quote_identifier(availability)
                    if property_id.count(".") > 1:
                        reason_column = f"CASE WHEN {reason_column} = 'assigned' THEN 'field not present within assigned structured value' ELSE {reason_column} END"
                    unavailable = [{"reason": reason or "unrecorded", "count": n}
                        for reason, n in self.connection.execute(
                            f"SELECT {reason_column}, count(*) FROM people WHERE {where} AND {column} IS NULL GROUP BY 1 ORDER BY 2 DESC", params).fetchall()]
            if descriptor.get("type") == "number":
                minimum, maximum, mean = self.connection.execute(
                    f"SELECT min(TRY_CAST({column} AS DOUBLE)), max(TRY_CAST({column} AS DOUBLE)), avg(TRY_CAST({column} AS DOUBLE)) FROM people WHERE {where}", params).fetchone()
                stats = {"min": minimum, "max": maximum, "mean": mean}
                if assigned and distinct > int(limit) and minimum != maximum:
                    width = (maximum-minimum)/20
                    buckets = self.connection.execute(
                        f"SELECT least(19, floor((TRY_CAST({column} AS DOUBLE)-?)/?)) AS bucket, count(*) FROM people WHERE {where} AND {column} IS NOT NULL GROUP BY 1 ORDER BY 1",
                        [minimum, width, *params]).fetchall()
                    stats["histogram"] = [{"lower": minimum+i*width, "upper": maximum if i == 19 else minimum+(i+1)*width,
                                           "max_exclusive": i != 19, "count": n}
                                          for i, n in buckets]
        labels = descriptor.get("value_labels", {})
        entries = []
        for value, count in values:
            decoded = decode(value, descriptor)
            label = labels.get(value, value) if isinstance(labels, dict) else value
            entries.append({"value": decoded, "label": label, "count": count})
        if descriptor.get("type") == "number" and "histogram" not in stats:
            stats["histogram"] = sorted(entries, key=lambda row: row["value"])
        if descriptor.get("type") == "number":
            stats["bins"] = [{"min": row.get("lower", row.get("value")),
                              "max": row.get("upper", row.get("value")),
                              "max_exclusive": row.get("max_exclusive", False),
                              "label": (f"{row['lower']:.4g}–{row['upper']:.4g}" if "lower" in row else str(row["value"])),
                              "count": row["count"]} for row in stats["histogram"]]
        return {"property": descriptor, "total": total, "assigned": assigned,
                "missing": total-assigned, "distinct": distinct, "values": entries,
                "unavailable": unavailable, "truncated": False if structured else distinct > len(values),
                **({"presentation": "structured", "children": [p["id"] for p in self.catalog.values() if p.get("parent") == property_id]} if structured else {}),
                **stats}

    def crosstab(self, x, y, filters=None, limit=2000):
        xc, yc = self._column(x), self._column(y)
        if not 1 <= int(limit) <= 10000:
            raise ValueError("Cross-tab limit must be between 1 and 10000")
        where, params = self._where(filters)
        with self.lock:
            rows = self.connection.execute(
                f"SELECT {xc}, {yc}, count(*) AS n FROM people WHERE {where} GROUP BY 1,2 ORDER BY n DESC LIMIT ?",
                [*params, int(limit)+1]).fetchall()
            total = self.connection.execute("SELECT count(*) FROM people WHERE " + where, params).fetchone()[0]
        return {"x": x, "y": y, "total": total, "truncated": len(rows) > int(limit),
                "cells": [{"x": decode(a, self.catalog[x]), "y": decode(b, self.catalog[y]), "count": n}
                          for a, b, n in rows[:int(limit)]]}

    def search(self, query="", filters=None, limit=25, offset=0, mode="contains"):
        if not 1 <= int(limit) <= 100 or not 0 <= int(offset) <= self.manifest["population_size"]:
            raise ValueError("Invalid search page")
        query = normalize_name(query)
        if len(query) > 200 or len(query.split()) > 8 or mode not in {"contains", "prefix"}:
            raise ValueError("Search accepts at most eight name fragments and mode contains or prefix")
        fields = ['"index"', 'uuid', 'name'] + [quote_identifier("base." + k) for k in ("age", "sex", "kommun", "lan")]
        where, params = self._where(filters)
        if query:
            prefix_end = query + "\uffff"
            is_uuid = bool(re.fullmatch(r"[0-9a-f]{32}", query))
            is_index = not is_uuid and query.isdigit() and int(query) <= 2**63-1
            if is_uuid:
                predicate, args = "uuid = ?", [query]
            elif is_index:
                predicate, args = '"index" = ?', [int(query)]
            elif mode == "prefix":
                predicate = "(search_name >= ? AND search_name < ?) OR (search_last >= ? AND search_last < ?)"
                args = [query, prefix_end, query, prefix_end]
            else:
                predicate = " AND ".join("instr(search_name, ?) > 0" for _ in query.split())
                args = query.split()
            if self.sqlite and not filters:
                with self.lock:
                    total = self.sqlite.execute("SELECT count(*) FROM people WHERE " + predicate, args).fetchone()[0]
                    results = [dict(r) for r in self.sqlite.execute(
                        'SELECT "index",uuid,name,age,sex,kommun,lan FROM people WHERE ' + predicate + ' ORDER BY "index" LIMIT ? OFFSET ?',
                        [*args, int(limit), int(offset)])]
                return {"results": results, "total": total, "limit": int(limit), "offset": int(offset), "match_mode": "identifier" if is_uuid or is_index else mode}
            params.extend(args)
            where += " AND (" + predicate + ")"
        with self.lock:
            total = self.connection.execute("SELECT count(*) FROM people WHERE " + where, params).fetchone()[0]
            rows = self.connection.execute("SELECT " + ",".join(fields) + " FROM people WHERE " + where + ' ORDER BY "index" LIMIT ? OFFSET ?', [*params, int(limit), int(offset)]).fetchall()
        keys = ("index", "uuid", "name", "age", "sex", "kommun", "lan")
        results = [dict(zip(keys, row)) for row in rows]
        for row in results:
            row["age"] = int(row["age"]) if row["age"] is not None else None
        return {"results": results, "total": total, "limit": int(limit), "offset": int(offset), "match_mode": mode}

    def person(self, identifier):
        text = str(identifier).strip().lower()
        index = None
        if re.fullmatch(r"[0-9a-f]{32}", text):
            where, value = "uuid = ?", text
            if self.sqlite:
                with self.lock:
                    result = self.sqlite.execute('SELECT "index" FROM people WHERE uuid = ?', [text]).fetchone()
                if result is None:
                    return None
                index = result[0]
        elif text.isdigit() and int(text) <= 2**63-1:
            where, value, index = '"index" = ?', int(text), int(text)
        else:
            raise ValueError("Person lookup requires a population index or UUID")
        table, parameters = "people", [value]
        if index is not None and self.shard_ranges:
            position = bisect.bisect_right(self.shard_starts, index)-1
            if position < 0 or index >= self.shard_ranges[position][1]:
                return None
            table, parameters, where = "read_parquet(?)", [self.shard_ranges[position][2], index], '"index" = ?'
        with self.lock:
            result = self.connection.execute("SELECT * FROM " + table + " WHERE " + where, parameters)
            columns = [c[0] for c in result.description]
            data = result.fetchone()
        if data is None:
            return None
        record = dict(zip(columns, data))
        properties = {key: decode(record.get(key), self.catalog[key]) for key in self.columns
                      if key in self.catalog}
        return {"index": record["index"], "uuid": record["uuid"], "name": record["name"],
                "base": {key[5:]: value for key, value in properties.items() if key.startswith("base.") and "." not in key[5:]},
                "properties": properties,
                "availability": {k[13:]: v for k, v in record.items() if k.startswith("availability.") and v is not None},
                "origins": {k[7:]: v for k, v in record.items() if k.startswith("origin.") and v is not None}}


def build_identity_index(directory):
    """Bulk build once from completed Parquet shards; replace atomically."""
    import duckdb
    directory = Path(directory)
    target = directory / "identity.sqlite"
    temp = target.with_suffix(".sqlite.tmp")
    if temp.exists():
        temp.unlink()
    sqlite = sqlite3.connect(temp)
    sqlite.execute("PRAGMA journal_mode=OFF")
    sqlite.execute("PRAGMA synchronous=OFF")
    sqlite.execute('CREATE TABLE people ("index" INTEGER PRIMARY KEY,uuid TEXT NOT NULL,name TEXT NOT NULL,search_name TEXT NOT NULL,search_last TEXT NOT NULL,age INTEGER,sex TEXT,kommun TEXT,lan TEXT)')
    db = duckdb.connect()
    db.read_parquet(str(directory / "shards" / "*.parquet"), union_by_name=True).create_view("population")
    cursor = db.execute('SELECT "index",uuid,name,search_name,search_last,TRY_CAST("base.age" AS INTEGER),"base.sex","base.kommun","base.lan" FROM population')
    while True:
        batch = cursor.fetchmany(25000)
        if not batch:
            break
        sqlite.executemany("INSERT INTO people VALUES (?,?,?,?,?,?,?,?,?)", batch)
    sqlite.execute("CREATE UNIQUE INDEX person_uuid ON people(uuid)")
    sqlite.execute("CREATE INDEX person_name ON people(search_name)")
    sqlite.execute("CREATE INDEX person_surname ON people(search_last)")
    sqlite.commit()
    sqlite.execute("ANALYZE")
    sqlite.commit()
    sqlite.close()
    db.close()
    temp.replace(target)


def serve(directory, frontend, host="127.0.0.1", port=8765):
    store = PopulationStore(directory)
    frontend = Path(frontend).resolve()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            parsed = urlparse(self.path)
            args = parse_qs(parsed.query)
            get = lambda key, default=None: args.get(key, [default])[0]
            try:
                filters = json.loads(get("filters", "{}"))
                route = parsed.path
                if route in ("/api/metadata", "/api/meta"):
                    result = store.metadata()
                elif route == "/api/properties":
                    result = store.properties()
                elif route == "/api/summary":
                    result = store.summary()
                elif route == "/api/search":
                    result = store.search(get("q", ""), filters, int(get("limit", 25)), int(get("offset", 0)), get("mode", "contains"))
                elif route == "/api/distribution":
                    result = store.distribution(get("property", get("id")), filters, int(get("limit", 200)))
                elif route == "/api/crosstab":
                    result = store.crosstab(get("x"), get("y"), filters, int(get("limit", 2000)))
                elif route == "/api/count":
                    result = {"count": store.count(filters)}
                elif route.startswith("/api/person/"):
                    result = store.person(unquote(route.rsplit("/", 1)[-1]))
                elif route.startswith("/api/trace/"):
                    from report_delivery import read_trace
                    result = read_trace(Path(directory), unquote(route.rsplit("/", 1)[-1]))
                elif route in ("/api/biographies", "/api/bios"):
                    path = Path(directory) / "biographies.json"
                    result = json.loads(path.read_text()) if path.exists() else {"items": [], "status": "pending"}
                elif route.startswith("/api/"):
                    self.send_error(404)
                    return
                else:
                    from report_assets import read_public_asset
                    asset = read_public_asset(route, frontend)
                    if asset is None:
                        self.send_error(404)
                        return
                    content, mime = asset
                    self.send_response(200)
                    self.send_header("Content-Type", mime)
                    self.send_header("Content-Length", str(len(content)))
                    self.end_headers()
                    self.wfile.write(content)
                    return
                content = canonical(result).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(content)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(content)
            except (ValueError, KeyError, TypeError) as error:
                content = canonical({"error": str(error)}).encode("utf-8")
                self.send_response(400)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.end_headers()
                self.wfile.write(content)

    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Population report: http://{host}:{server.server_port}", flush=True)
    try:
        server.serve_forever()
    finally:
        server.server_close()
        store.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--frontend", type=Path, default=Path(__file__).resolve().parents[1] / "report_v4")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    options = parser.parse_args()
    serve(options.data, options.frontend, options.host, options.port)
