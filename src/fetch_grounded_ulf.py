"""Freeze exact SCB ULF queries, responses, metadata and hashes for grounded mode."""
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/grounded_ulf"
API = "https://api.scb.se/OV0104/v1/doris/sv/ssd/"
GROUPS = ["16-24", "25-34", "35-44", "45-54", "55-64", "65-74", "75-84", "85+"]
TABLES = {
    "leisure": ("LE/LE0101/LE0101F/LE01012021F01", ["F555", "F569", "F586", "F556"]),
    "economy": ("LE/LE0101/LE0101E/LE01012021E01", ["E210", "E211"]),
    "wellbeing": ("LE/LE0101/LE0101C/LE01012021V2", None),
}


def fetch(url, payload=None):
    cmd = ["curl", "--fail", "--silent", "--show-error", "--max-time", "45", url]
    if payload is not None:
        cmd += ["-H", "Content-Type: application/json", "--data-binary", json.dumps(payload)]
    raw = subprocess.run(cmd, check=True, capture_output=True).stdout
    json.loads(raw.decode("utf-8-sig"))
    return raw


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for name, (path, indicators) in TABLES.items():
        url = API + path
        meta_path = OUT / (name + "_metadata.json")
        if not meta_path.exists():
            meta_path.write_bytes(fetch(url))
        meta = json.loads(meta_path.read_text(encoding="utf-8-sig"))
        variables = {v["code"]: v for v in meta["variables"]}
        contents = variables["ContentsCode"]
        content_codes = [c for c, t in zip(contents["values"], contents["valueTexts"])
                         if t in {"Andel personer, procent", "Felmarginal för andelen, procent"}]
        if len(content_codes) != 2:
            raise ValueError("Percentage and margin columns must both be available")
        year = "2025" if "2025" in variables["Tid"]["values"] else "2025-2025"
        selection = {"Indikator": indicators or variables["Indikator"]["values"],
                     "Redovisningsgrupp": GROUPS, "Kon": ["030", "020"],
                     "ContentsCode": content_codes, "Tid": [year]}
        for code, values in selection.items():
            if not set(values) <= set(variables[code]["values"]):
                raise ValueError("Unsupported source category: " + code)
        query = {"query": [{"code": k, "selection": {"filter": "item", "values": v}}
                           for k, v in selection.items()], "response": {"format": "json"}}
        query_path = OUT / (name + "_query.json")
        if query_path.exists() and json.loads(query_path.read_text()) != query:
            raise ValueError("Existing query differs; preserve previous source version")
        query_path.write_text(json.dumps(query, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        result_path = OUT / (name + "_2025.json")
        if not result_path.exists():
            result_path.write_bytes(fetch(url, query))
        paths = [meta_path, query_path, result_path]
        manifest[name] = {"publisher": "SCB", "url": url, "table_path": path,
                          "reference_year": 2025, "title": meta["title"],
                          "population": "Survey population aged 16+; use only the selected age/sex cells",
                          "unit": "percentage of people", "uncertainty": "published margin in percentage points",
                          "artifacts": {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}
        print(name, variables["Indikator"]["values"], "saved", flush=True)
    manifest_path = OUT / "manifest.json"
    if manifest_path.exists():
        old = json.loads(manifest_path.read_text())
        if old["sources"] != manifest:
            raise ValueError("Frozen ULF artifacts changed; create a new source version")
    else:
        manifest_path.write_text(json.dumps({"retrieved_utc": datetime.now(timezone.utc).isoformat(),
                                            "sources": manifest}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
