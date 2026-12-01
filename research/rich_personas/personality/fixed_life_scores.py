"""Writer-only Big Five diagnostic on archived, identical life/work records."""
import argparse
import json
from pathlib import Path

from inference_client import GroundedClient
from rich_pipeline import PERSONALITY_RECIPE, digest, write_person_prose


NAMES = ("Sofia Samuelsson", "Fredrik Hedin")


def profiles(path):
    return {p["id"]: p for p in map(json.loads, (path / "profiles.jsonl").read_text().splitlines())}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--control", type=Path, required=True)
    ap.add_argument("--personality", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--key-file", required=True)
    args = ap.parse_args()
    control = profiles(args.control)
    personality = profiles(args.personality)
    rows = {r["id"]: r for r in json.loads((args.control / "sampled.json").read_text())}
    manifest = json.loads((args.control / "manifest.json").read_text())
    client = GroundedClient(manifest["model"], key_file=args.key_file, timeout=240)
    args.output.mkdir(parents=True, exist_ok=True)
    results = []
    for name in NAMES:
        original = next(p for p in control.values() if p["base"]["name"] == name)
        ident = original["id"]
        other = personality[ident]
        if original["base"] != other["base"] or rows[ident]["base"] != original["base"]:
            raise ValueError("Fixed base differs for " + name)
        assignment = next(a for a in other["initial_components"] if a["id"] == "personality_big_five")
        selected = [*original["selected_components"], assignment]
        plans = original["narrative_selection"]
        result = write_person_prose(
            rows[ident], selected, original["life_record"], args.output, client,
            narrative_seed=manifest["narrative_seed"], writer_style="swedish-guide-v1",
            anchors=plans["anchors"], passages=plans["passages"],
            established_work=original["established_work"],
            entrypoint=original["entrypoint_plan"], precise=True,
            relationship_context=True, recipe=PERSONALITY_RECIPE,
        )
        record = {"id": ident, "name": name, "base_sha256": digest(original["base"]),
                  "life_sha256": digest(original["life_record"]),
                  "work_sha256": digest(original["established_work"]),
                  "anchor_sha256": digest(plans["anchors"]),
                  "passage_sha256": digest(plans["passages"]),
                  "personality_assignment": assignment, "texts": result["texts"],
                  "skills_and_expertise_list": result["skills_and_expertise_list"],
                  "hobbies_and_interests_list": result["hobbies_and_interests_list"]}
        target = args.output / (ident + ".json")
        target.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n")
        results.append({"id": ident, "name": name,
                        "words": sum(len(v.split()) for v in result["texts"].values())})
        print(json.dumps(results[-1], ensure_ascii=False), flush=True)
    (args.output / "summary.json").write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
