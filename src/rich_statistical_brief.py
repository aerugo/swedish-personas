"""Lossless adjacency of existing statistical statements and their scope rules.

This changes presentation only. It supplies no new interpretation, summarization
or statistical evidence. Content and silent constraints retain their order;
unreviewed full-assignment fallbacks remain whole. All other writer roles are
copied unchanged. The inverse supports source-bound export checks.
"""
import copy
import json

MODE = "adjacent"
VERSION = "adjacent-statistical-frames-0.1"
PARTITIONS = ("innehall", "endast_kontroll")
COMMON = ("origin", "unit", "reference_period", "reference_year", "source_reference_periods")
REQUIRED = ("id", "value", "origin", "unit", "reference_period")
BLOCK_KEYS = {"gemensam_matram", "tolkningsregler", "observationer"}


def _require(value, message):
    if not value:
        raise ValueError(message)


def _identity(value):
    """JSON-type-sensitive equality, including absent versus explicit null."""
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False)


def _frame(payload):
    _require(isinstance(payload, dict) and isinstance(payload.get("statistiska_ramar"), dict),
             "Missing statistical frame")
    return payload["statistiska_ramar"]


def _rules(value):
    _require(isinstance(value, dict) and all(isinstance(k, str) and k and
             isinstance(v, str) and v for k, v in value.items()), "Invalid shared meaning rules")
    return value


def _row(row, seen):
    _require(isinstance(row, dict) and all(k in row for k in REQUIRED),
             "Incomplete statistical observation")
    ident = row["id"]
    _require(isinstance(ident, str) and ident and ident not in seen,
             "Statistical IDs must be nonempty and unique")
    seen.add(ident)
    # Validate serializability without coercing false, zero or explicit null.
    _identity(row)


def build_brief(full_payload):
    """Copy a full writer payload, replacing only its statistical frame.

    Contiguous rows share a header only when their common metadata and ordered
    rule references are exactly equal. No statement, boundary, uncertainty,
    history scope, unknown field or fictional detail is dropped.
    """
    original = _frame(full_payload)
    _require("version" in original and "global_rules" in original and
             not {"presentation_version", "unused_rules"} & set(original),
             "Unsupported or already projected statistical frame")
    shared = _rules(original.get("shared_rules"))
    result = copy.deepcopy(full_payload)
    frame = result["statistiska_ramar"]
    frame.pop("shared_rules")
    frame["presentation_version"] = VERSION
    seen, used = set(), set()
    for part in PARTITIONS:
        rows = original.get(part)
        _require(isinstance(rows, list), "Missing statistical partition: " + part)
        groups = []
        previous = None
        for row in rows:
            _row(row, seen)
            if row.get("projection") == "full_assignment_fallback":
                groups.append({"oforandrad_observation": copy.deepcopy(row)})
                previous = None
                continue
            ids = row.get("rule_ids")
            _require(isinstance(ids, list) and all(isinstance(r, str) and r in shared for r in ids)
                     and len(ids) == len(set(ids)), "Missing, duplicate or unknown meaning rule")
            _require(isinstance(row.get("sv"), str) and row["sv"],
                     "Reviewed observation lacks its Swedish meaning")
            common = {k: copy.deepcopy(row[k]) for k in COMMON if k in row}
            rules = [[r, shared[r]] for r in ids]
            signature = _identity([common, rules])
            item = {k: copy.deepcopy(v) for k, v in row.items()
                    if k not in common and k != "rule_ids"}
            if signature == previous:
                groups[-1]["observationer"].append(item)
            else:
                groups.append({"gemensam_matram": common, "tolkningsregler": rules,
                               "observationer": [item]})
            previous = signature
            used.update(ids)
        frame[part] = groups
    frame["unused_rules"] = {r: copy.deepcopy(v) for r, v in shared.items() if r not in used}
    _require(_identity(expand_statistics(result)) == _identity(original),
             "Adjacent statistics failed exact reconstruction")
    return result


def expand_statistics(payload):
    """Recover the exact original frame; reject ambiguous or malformed encodings.

    Equality to the archived source is the caller's responsibility. This parser
    does not authenticate source meaning and cannot make a tampered payload true.
    """
    projected = _frame(payload)
    _require(projected.get("presentation_version") == VERSION and
             "shared_rules" not in projected and "version" in projected and
             "global_rules" in projected, "Unsupported adjacent statistical projection")
    unused = _rules(projected.get("unused_rules"))
    shared = {}
    frame = {k: copy.deepcopy(v) for k, v in projected.items()
             if k not in {"presentation_version", "unused_rules", *PARTITIONS}}
    seen = set()
    for part in PARTITIONS:
        groups = projected.get(part)
        _require(isinstance(groups, list), "Missing adjacent partition: " + part)
        rows = []
        for group in groups:
            _require(isinstance(group, dict), "Invalid adjacent group")
            if set(group) == {"oforandrad_observation"}:
                row = copy.deepcopy(group["oforandrad_observation"])
                _require(isinstance(row, dict) and row.get("projection") == "full_assignment_fallback",
                         "Invalid full-assignment fallback")
                _row(row, seen)
                rows.append(row)
                continue
            _require(set(group) == BLOCK_KEYS, "Unknown or mixed adjacent group fields")
            common = group["gemensam_matram"]
            rules = group["tolkningsregler"]
            items = group["observationer"]
            _require(isinstance(common, dict) and set(common) <= set(COMMON) and
                     {"origin", "unit", "reference_period"} <= set(common),
                     "Incomplete or unsupported shared measurement scope")
            _require(isinstance(rules, list), "Meaning rules must be ordered pairs")
            ids = []
            for pair in rules:
                _require(isinstance(pair, list) and len(pair) == 2 and
                         all(isinstance(v, str) and v for v in pair), "Invalid ordered meaning rule")
                ident, text = pair
                _require(ident not in ids, "Duplicate rule in group")
                _require(ident not in shared or shared[ident] == text,
                         "Conflicting definitions of a shared rule")
                ids.append(ident)
                shared[ident] = text
            _require(isinstance(items, list) and items, "Empty or invalid observation group")
            for item in items:
                _require(isinstance(item, dict) and not set(item) & set(COMMON) and
                         "rule_ids" not in item and item.get("projection") != "full_assignment_fallback",
                         "Observation collides with shared scope or fallback encoding")
                _require(isinstance(item.get("sv"), str) and item["sv"],
                         "Reviewed observation lacks Swedish meaning")
                row = copy.deepcopy(item)
                row.update(copy.deepcopy(common))
                row["rule_ids"] = list(ids)
                _row(row, seen)
                rows.append(row)
        frame[part] = rows
    _require(not set(unused) & set(shared), "Unused rules overlap applied rules")
    shared.update(copy.deepcopy(unused))
    frame["shared_rules"] = shared
    return frame
