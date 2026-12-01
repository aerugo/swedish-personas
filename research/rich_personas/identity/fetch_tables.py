"""Cache public research tables with exact queries and retrieval receipts."""
import datetime
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT = Path(__file__).parent / "raw"
API = "https://api.scb.se/OV0104/v1/doris/sv/ssd/"
TABLES = [
    ("scb_integration", "LE/LE0105/LE0105C/LE0105Demogr05", {"Tid":["2025"],"BakgrVar":["100","120","110","130","140","150","160","170","180","190"]}),
    ("scb_adoption", "LE/LE0102I/LE0102T26", {"Tid":["2025"]}),
    ("scb_household_position", "BE/BE0101/BE0101S/HushallT07CKM", {"Tid":["2025"]}),
    ("scb_household_children", "BE/BE0101/BE0101S/HushallT04konCKM", {"Tid":["2025"],"Region":["00"]}),
]
for name,path,selected in TABLES:
    metadata = json.loads((ROOT / (name + "_metadata.json")).read_text())
    query = {"query":[{"code":v["code"],"selection":{"filter":"item","values":selected.get(v["code"],v["values"])}} for v in metadata["variables"]],"response":{"format":"json-stat2"}}
    data = json.dumps(query,ensure_ascii=False).encode()
    cached_query = ROOT / (name+"_query.json")
    cached_data = ROOT / (name+"_data.json")
    cached_receipt = ROOT / (name+"_receipt.json")
    if cached_query.exists() and cached_data.exists() and cached_receipt.exists():
        receipt = json.loads(cached_receipt.read_text())
        same_query = json.loads(cached_query.read_text()) == query
        same_response = hashlib.sha256(cached_data.read_bytes()).hexdigest() == receipt["response_sha256"]
        if same_query and same_response:
            print(name,"verified cached response",receipt["cells"],flush=True)
            continue
    (ROOT / (name+"_query.json")).write_bytes(data)
    req = urllib.request.Request(API+path,data=data,headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=50) as response:
        raw=response.read()
    parsed=json.loads(raw)
    if parsed.get("class")!="dataset": raise ValueError("Not a dataset")
    (ROOT / (name+"_data.json")).write_bytes(raw)
    receipt=dict(url=API+path,retrieved_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),query_sha256=hashlib.sha256(data).hexdigest(),response_sha256=hashlib.sha256(raw).hexdigest(),cells=len(parsed["value"]))
    (ROOT / (name+"_receipt.json")).write_text(json.dumps(receipt,indent=2)+"\n")
    print(name,receipt["cells"],flush=True)
