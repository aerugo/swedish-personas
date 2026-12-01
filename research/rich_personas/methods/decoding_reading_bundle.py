"""Mask decoding labels for development reading; never alter generated texts."""
import argparse
import hashlib
import json
import random
from pathlib import Path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    text = json.dumps(value, ensure_ascii=False, indent=2) + "\n"
    if path.exists() and path.read_text() != text:
        raise ValueError("Reading artifact already exists with different contents: " + str(path))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def prepare(run, people=None):
    run = Path(run).resolve()
    manifest = json.loads((run / "manifest.json").read_text())
    cases = json.loads((run / "cases.json").read_text())
    arms = manifest["arms"]
    if len(arms) != 4 or len(set(arms)) != 4:
        raise ValueError("Expected four distinct frozen arms")
    if people:
        if not set(people) <= {case["id"] for case in cases}:
            raise ValueError("Unknown requested person")
        cases = [case for case in cases if case["id"] in people]
    key_path = run / "reading_key.json"
    key = json.loads(key_path.read_text()) if key_path.exists() else {
        "scope": "Keep separate from readers until their judgments are saved.", "cases": {}}
    for case in cases:
        order = list(arms)
        random.Random("decoding-reading-0.1:" + case["id"]).shuffle(order)
        bundle = {"id": case["id"], "name": case["name"],
                  "source_profile": "../source_snapshot/" + case["id"] + "/profile.json",
                  "scope": "Four fresh writer outputs. Labels hide settings, not identity. Read all eleven fields and both lists; use the supplied underlying record for fixed facts and editable fiction. This is a Codex development reading, not independent human review.",
                  "variants": {}}
        mapping = {}
        for index, arm in enumerate(order):
            label = "V" + str(index + 1)
            path = run / "arms" / arm / "profiles" / (case["id"] + ".json")
            p = json.loads(path.read_text())
            if p["id"] != case["id"]:
                raise ValueError("Person mismatch")
            bundle["variants"][label] = {k: p[k] for k in (
                "texts", "skills_and_expertise_list", "hobbies_and_interests_list")}
            mapping[label] = {"arm": arm, "profile": str(path.relative_to(run)), "sha256": sha(path)}
        path = run / "masked_reading" / (case["id"] + ".json")
        save(path, bundle)
        entry = {"variants": mapping, "bundle_sha256": sha(path)}
        if case["id"] in key["cases"] and key["cases"][case["id"]] != entry:
            raise ValueError("Previously masked person changed")
        key["cases"][case["id"]] = entry
    key_path.write_text(json.dumps(key, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"masked_cases": len(cases), "variants_per_case": len(arms)}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", required=True)
    parser.add_argument("--person", action="append", help="Mask a completed person while others are still running")
    args = parser.parse_args()
    prepare(args.run, args.person)
