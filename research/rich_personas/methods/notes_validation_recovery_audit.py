"""Compare validators on saved first responses; never repair or infer biographies."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from rich_pipeline import LIFE_SCHEMA_VERSION, LIFE_VALIDATION_VERSION, parse_json, validate_life, life_system
from rich_work import load_frozen_assets, work_context


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--initial", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    initial = args.initial.resolve()
    # Separate interpreter ensures the old family helper is used as well.
    code = '''
import sys,json
from pathlib import Path
p=Path(sys.argv[1]); sys.path.insert(0,str(p/'code_snapshot/src'))
from rich_pipeline import validate_life,parse_json,LIFE_SCHEMA_VERSION
rows=json.loads((p/'sampled.json').read_text()); result={}
for row in rows:
 d=p/'stages'/row['id']; life=parse_json(json.loads((d/'life.attempt1.json').read_text())['receipt']['text'])
 assignments=json.loads((d/'candidates.json').read_text())['edited']
 result[row['id']]=validate_life(life,row,assignments,schema_version=LIFE_SCHEMA_VERSION)
print(json.dumps(result,ensure_ascii=False))
'''
    old = json.loads(subprocess.check_output([sys.executable, "-c", code, str(initial)], text=True))
    manifest = json.loads((initial / "manifest.json").read_text())
    assets = load_frozen_assets(initial, manifest["prelife_work"])
    findings = []
    for row in json.loads((initial / "sampled.json").read_text()):
        folder = initial / "stages" / row["id"]
        path = folder / "life.attempt1.json"
        receipt = json.loads(path.read_text())["receipt"]
        life = parse_json(receipt["text"])
        before = json.dumps(life, sort_keys=True, ensure_ascii=False)
        assignments = json.loads((folder / "candidates.json").read_text())["edited"]
        context = work_context(json.loads((folder / "work_record.json").read_text()), assets)
        errors = validate_life(life, row, assignments, schema_version=LIFE_SCHEMA_VERSION,
                               context_references=True, established_work=context)
        assert not errors, (row["id"], errors)
        assert before == json.dumps(life, sort_keys=True, ensure_ascii=False)
        assert receipt["request"]["messages"][0]["content"] == life_system(editorial_material=True, work_before_life=True)
        findings.append({"id": row["id"], "receipt": str(path), "receipt_sha256": sha(path),
                         "old_errors": old[row["id"]], "new_errors": errors,
                         "life_changed": False, "life_prompt_changed": False})
    result = {"policy": LIFE_VALIDATION_VERSION, "scope": "mechanical reference/null validation, not portrait quality",
              "initial_run": str(initial), "first_life_responses": len(findings),
              "previously_rejected_first_responses": sum(bool(f["old_errors"]) for f in findings),
              "newly_valid_first_responses": len(findings), "inference_calls": 0,
              "source_hashes": {name: {"initial": sha(initial / "code_snapshot/src" / name),
                                        "current": sha(ROOT / "src" / name)}
                                for name in ("rich_pipeline.py", "rich_family.py")},
              "findings": findings}
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({k: result[k] for k in ("first_life_responses", "previously_rejected_first_responses", "newly_valid_first_responses", "inference_calls")}))


if __name__ == "__main__":
    main()
