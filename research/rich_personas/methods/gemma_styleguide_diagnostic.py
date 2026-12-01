"""Gemma Swedish style-guide diagnostic: frozen two-case development pilot.

Uses the real inference client, stage receipts and original eleven-field adapter.
Prompt, narrative projection, selector and three rejected fictional details change;
no isolated claim about which change causes improvement. No style judge.
"""
import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from inference_client import GroundedClient
from rich_context import project_components
from rich_pipeline import (StageRunner, WRITER_MODEL, base_context, cohort_summary,
                           digest, source_code_hashes, write_fixed_json)
from rich_salience import anchor_selection, passage_selection, prompt_selection, _constraint_only_reason
from rich_writer_interface import VERSION, normalize_prose, validate_writer_output

def read(path):
    return json.loads(path.read_text())

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def payload_for(case):
    life = case["life_record"]
    passage_by_id = {c["id"]: c for c in case["passages"]["candidates"]}
    material = []
    for detail in life["details"]:
        c = passage_by_id["detail:" + detail["id"]]
        if c.get("narrative_exclusion_reason"):
            continue
        material.append({**copy.deepcopy(detail), "prioriterad": c["selected"],
                         "status": "redigerbart fiktivt utkast"})
    material.sort(key=lambda d: (not d["prioriterad"], d["id"]))
    constraints = project_components(case["row"]["components"]["assignments"],
        case["base"]["grounded_dossier"]["population_reference_year"])
    items = constraints.pop("items")
    constraints["innehall"] = [i for i in items if not _constraint_only_reason(i["id"], i.get("value"))]
    constraints["endast_kontroll"] = [i for i in items if _constraint_only_reason(i["id"], i.get("value"))]
    assert len(items) == len(constraints["innehall"]) + len(constraints["endast_kontroll"])
    fixed = {k: copy.deepcopy(v) for k, v in life.items() if k != "details"}
    # A no-membership history was a model invention, not a required life event.
    # Keep it in the complete archived life, omit it from the narrative spine.
    fixed["major_attributes"] = [a for a in fixed["major_attributes"]
                                if a.get("attribute") != "tidigare kyrkomedlemskap"]
    return {"berattelsematerial": material,
            "prioriterade_uppgifter": prompt_selection(case["anchors"]),
            "givna_forhallanden": {"base": base_context(case["base"]), "liv": fixed},
            "statistiska_ramar": constraints,
            "writer_interface_version": VERSION}

def prepare(output, max_tokens):
    baseline = ROOT / "artifacts/rich/character_writer_v2"
    source = read(baseline / "manifest.json")
    cases = read(baseline / "cases.json")
    assert digest(cases) == source["cases_sha256"]
    for case in cases:
        changes = []
        life = case["life_record"]
        if case["base"]["name"] == "Stig Nilsson":
            a = life["major_attributes"][2]
            assert a["value"] == "civilförvaltare inom kommunal sektor"
            changes.append({"path": "/major_attributes/2/value", "before": a["value"],
                            "after": "arbetade med administration i kommunen",
                            "reason": "User rejected invented occupational title. Broad prior career remains fiction, not a sampled job."})
            a["value"] = changes[-1]["after"]
            for ident in ("d18", "d19"):
                d = next(d for d in life["details"] if d["id"] == ident)
                changes.append({"path": "/details/" + ident, "before": copy.deepcopy(d),
                                "after": None, "reason": "User rejected inherited invented holiday gesture; sampled holiday values unchanged."})
            life["details"] = [d for d in life["details"] if d["id"] not in ("d18", "d19")]
        case["current_reconciliation"] = changes
        case["anchors"] = anchor_selection(case["row"], case["row"]["components"]["assignments"],
                                            variant_seed=case["anchors"]["variant_seed"])
        case["passages"] = passage_selection(case["id"], life, case["anchors"],
                                             variant_seed=case["anchors"]["variant_seed"])
        case["payload"] = payload_for(case)
    prompt_path = ROOT / "research/rich_personas/methods/writer_styleguide_sv_v1.txt"
    prompt = prompt_path.read_text().strip()
    manifest = {
        "recipe": "gemma-swedish-style-guide-diagnostic-v1", "model": WRITER_MODEL,
        "n": len(cases), "expected_n": len(cases), "cohort_role": "development",
        "experiment": "Swedish editorial guide plus explicit fiction/constraint roles",
        "comparison_kind": "prompt_and_projection", "baseline_run": str(baseline),
        "baseline_profiles_sha256": sha(baseline / "profiles.jsonl"),
        "baseline_cases_sha256": sha(baseline / "cases.json"),
        "writer_interface_version": VERSION, "max_tokens": max_tokens, "temperature": 0.7,
        "cases_sha256": digest(cases), "sample_sha256": digest([c["row"] for c in cases]),
        "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
        "source_code_hashes": source_code_hashes(),
        "experiment_code_sha256": sha(Path(__file__)),
        "changed_inputs": ["Swedish editorial style guide", "explicitly editable fiction",
            "material before constraints", "absence-only anchors/passages excluded from priorities",
            "same narrative seed; suppression changes but unrelated positive draws preserved",
            "three user-rejected Stig inventions corrected or removed",
            "writer max_tokens 7000 to " + str(max_tokens)],
        "revision_policy": "One writer call per case, format retries only; no classifier, editor, style judge or candidate comparison.",
        "fresh_inference": True, "population_certified": False,
        "limits": ["Two repeatedly examined development cases, not a holdout or population sample.",
            "Several coupled changes; no isolated causal attribution to the style guide.",
            "Old life-stage material reused; user-directed corrections logged.",
            "All sampled values and provenance unchanged; selection is editorial.",
            "Not eligible for production export; production writer integration awaits quality evidence."]
    }
    output.mkdir(parents=True, exist_ok=True)
    for rel, expected in manifest["source_code_hashes"].items():
        original = ROOT / rel
        target = output / "code_snapshot" / rel
        if sha(original) != expected or (target.exists() and sha(target) != expected):
            raise ValueError("Source changed during snapshot")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(original.read_bytes())
    for name, value in (("manifest.json", manifest), ("cases.json", cases),
                         ("sampled.json", [c["row"] for c in cases]),
                         ("prompts.json", {"writer": prompt}),
                         ("registry.json", read(baseline / "registry.json"))):
        write_fixed_json(output / name, value)
    print(json.dumps({"prepared": len(cases), "model": WRITER_MODEL,
                      "prompt_words": len(prompt.split()),
                      "corrections": [len(c["current_reconciliation"]) for c in cases]}))

def infer(output, key_file):
    manifest = read(output / "manifest.json")
    cases = read(output / "cases.json")
    prompt = read(output / "prompts.json")["writer"]
    if source_code_hashes() != manifest["source_code_hashes"] or sha(Path(__file__)) != manifest["experiment_code_sha256"]:
        raise ValueError("Frozen code changed")
    if digest(cases) != manifest["cases_sha256"] or hashlib.sha256(prompt.encode()).hexdigest() != manifest["prompt_sha256"]:
        raise ValueError("Frozen inputs changed")
    client = GroundedClient(manifest["model"], key_file=key_file, timeout=240)
    runner = StageRunner(output, client)
    profiles, failures = [], []
    for case in cases:
        try:
            raw = runner.run(case["id"], "prose", prompt, case["payload"], validate_writer_output,
                             temperature=manifest["temperature"], max_tokens=manifest["max_tokens"])
            profile = {
                "id": case["id"], "recipe": manifest["recipe"], "base": case["base"],
                "initial_components": case["row"]["components"]["assignments"],
                "selected_components": case["row"]["components"]["assignments"],
                "life_record": case["life_record"], "editor_invoked": False,
                "writer_interface_version": VERSION, "assessment_status": "unreviewed",
                "population_certified": False,
                "narrative_selection": {"anchors": case["anchors"], "passages": case["passages"]},
                "diagnostic_inputs": {"prior_reconciliation": case["reconciliation"],
                                     "current_reconciliation": case["current_reconciliation"]},
                **normalize_prose(raw)}
            write_fixed_json(output / "profiles" / (case["id"] + ".json"), profile)
            profiles.append(profile)
            print(json.dumps({"name": case["base"]["name"], "status": "completed"}), flush=True)
        except Exception as error:
            failures.append({"id": case["id"], "error": str(error)})
            print(json.dumps({"name": case["base"]["name"], "status": "failed"}), flush=True)
    (output / "profiles.jsonl").write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in profiles))
    write_fixed_json(output / "failures.json", failures)
    write_fixed_json(output / "summary.json", {**cohort_summary(profiles), "expected_n": manifest["n"],
                     "completed_n": len(profiles), "fully_completed_n": len(profiles), "failures": failures})
    if failures:
        raise SystemExit(1)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--infer", action="store_true")
    ap.add_argument("--max-tokens", type=int, default=8192)
    ap.add_argument("--key-file")
    args = ap.parse_args()
    if args.infer:
        infer(args.output, args.key_file)
    else:
        prepare(args.output, args.max_tokens)

