"""Unmask saved complete-portrait readings and verify their quoted evidence."""
import argparse
import hashlib
import itertools
import json
import re
from pathlib import Path


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def summarize(run):
    run = Path(run).resolve()
    key = read(run / "reading_key.json")
    records = [read(run / ("masked_reading_" + name + ".json"))
               for name in ("stig", "asha", "caroline", "matilda")]
    assert {record["id"] for record in records} == set(key["cases"])
    sources, cases, quote_n = {}, [], 0
    for record in records:
        ident = record["id"]
        entry = key["cases"][ident]
        bundle_path = run / "masked_reading" / (ident + ".json")
        assert sha(bundle_path) == entry["bundle_sha256"]
        bundle = read(bundle_path)
        mapping = {label: item["arm"] for label, item in entry["variants"].items()}
        display = {"control": "A", "temperature_1": "B", "thinking": "C", "thinking_temperature_1": "D"}

        def unmask_text(text):
            text = re.sub(r"V([1-4])[–-]V([1-4])", lambda m: ", ".join(
                "V" + str(i) for i in range(int(m[1]), int(m[2]) + 1)), text)
            return re.sub(r"\bV[1-4]\b", lambda m: display[mapping[m[0]]], text)
        for item in entry["variants"].values():
            assert sha(run / item["profile"]) == item["sha256"]
            sources[item["profile"]] = item["sha256"]
        for path, digest in record["source_sha256"].items():
            assert sha(run / path) == digest, path
            sources[path] = digest
        pairs = record["pairwise_preferences"]
        assert len(pairs) == 6
        assert {frozenset((p["left"], p["right"])) for p in pairs} == {
            frozenset(pair) for pair in itertools.combinations(mapping, 2)}
        converted_pairs = []
        for pair in pairs:
            assert pair["preference"] in (pair["left"], pair["right"], "tie")
            converted_pairs.append({**pair, "left": mapping[pair["left"]],
                "right": mapping[pair["right"]],
                "preference": mapping.get(pair["preference"], "tie"),
                "reason": unmask_text(pair["reason"])})
        findings = []
        for finding in record["findings"]:
            quotes = {}
            for label, quote in finding.get("quotes", {}).items():
                variant = bundle["variants"][label]
                field = finding["field"]
                text = variant["texts"][field] if field in variant["texts"] else "\n".join(variant[field])
                assert quote and quote in text, (ident, label, field, quote)
                quotes[mapping[label]] = quote
                quote_n += 1
            findings.append({**finding, "quotes": quotes, "comment": unmask_text(finding["comment"])})
        cases.append({"id": ident, "name": record["name"],
            "preference": mapping.get(record["preference"], "tie"),
            "summary": unmask_text(record["summary"]), "pairwise_preferences": converted_pairs,
            "findings": findings})
    contrasts = {}
    comparisons = [("control", "temperature_1"), ("thinking", "thinking_temperature_1"),
                   ("control", "thinking"), ("temperature_1", "thinking_temperature_1"),
                   ("control", "thinking_temperature_1")]
    for left, right in comparisons:
        counts = {left: 0, right: 0, "tie": 0}
        for case in cases:
            pair = next(p for p in case["pairwise_preferences"]
                        if {p["left"], p["right"]} == {left, right})
            counts[pair["preference"]] += 1
        contrasts[left + "__" + right] = counts
    for name in ("stig", "asha", "caroline", "matilda"):
        path = "masked_reading_" + name + ".json"
        sources[path] = sha(run / path)
    for path in ("manifest.json", "cases.json", "reading_key.json", "input_receipt_usage_audit.json"):
        sources[path] = sha(run / path)
    result = {"scope": "Codex development judgments recorded with configuration labels masked, then unmasked. One response per cell; no independent human or population validation.",
              "conclusion": "Decision pending review of the saved contrasts and source errors.",
              "limitations": [], "contrasts": contrasts, "cases": cases,
              "quote_count": quote_n, "source_sha256": sources}
    target = run / "editorial_reading.unmasked.json"
    if target.exists():
        raise ValueError("Do not overwrite the editorial decision; use a new artifact for corrections")
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"cases": len(cases), "verified_quotes": quote_n, "contrasts": contrasts}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", required=True)
    summarize(parser.parse_args().run)
