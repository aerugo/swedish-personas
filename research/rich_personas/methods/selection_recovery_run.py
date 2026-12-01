"""Single-case writer diagnostic for a versioned narrative-selector change.

Keep all sampled facts, life material, model, prompt and budget fixed. Record
changed selection plans/payload explicitly. This does not regenerate a full run.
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
from rich_pipeline import (cohort_summary, digest, generation_contract, source_code_hashes,
                           write_fixed_json, write_person_prose)
from rich_salience import anchor_selection, passage_selection
from rich_styleguide import build_payload, contract, system_prompt


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(args):
    baseline = args.source_run.resolve()
    old_manifest = read(baseline / "manifest.json")
    prior = read(baseline / "profiles" / (args.person_id + ".json"))
    row = next(r for r in read(baseline / "sampled.json") if r["id"] == args.person_id)
    style = prior["writer_style"]
    cfg = contract(style)
    assert cfg == prior["writer_contract"] == old_manifest["writer_contract"]
    seed = old_manifest["narrative_seed"]
    anchors = anchor_selection(row, prior["selected_components"], variant_seed=seed)
    passages = passage_selection(args.person_id, prior["life_record"], anchors, variant_seed=seed)
    payload = build_payload(row["base"], prior["selected_components"], prior["life_record"], anchors, passages)
    folder = baseline / "stages" / args.person_id
    final = read(folder / "prose.json")
    attempt = final["validation_attempts"][-1]["attempt"]
    old_request = read(folder / ("prose.attempt" + str(attempt) + ".json"))["receipt"]["request"]
    old_payload = json.loads(old_request["messages"][1]["content"])
    assert old_request["messages"][0]["content"] == system_prompt(style)
    assert old_payload["givna_forhallanden"] == payload["givna_forhallanden"]
    assert old_payload["statistiska_ramar"] == payload["statistiska_ramar"]
    assert old_payload["prioriterade_uppgifter"] == payload["prioriterade_uppgifter"]
    old_material = {d["id"]: d for d in old_payload["berattelsematerial"]}
    new_material = {d["id"]: d for d in payload["berattelsematerial"]}
    assert all(new_material.get(k) == v for k, v in old_material.items())
    recovered = sorted(set(new_material) - set(old_material))
    assert recovered, "No material recovered; not a selection-recovery comparison"
    case = {"id": args.person_id, "row": row, "base": row["base"],
            "life_record": prior["life_record"], "source_profile": prior,
            "anchors": anchors, "passages": passages, "payload": payload}
    manifest = {"recipe": "rich-swedish-selection-recovery-diagnostic", "n": 1, "expected_n": 1,
        "model": old_manifest["model"], "writer_style": style, "writer_contract": cfg,
        "generation_contract": generation_contract(style), "narrative_seed": seed,
        "temperature": cfg["temperature"], "max_tokens": cfg["max_tokens"],
        "prompt_sha256": cfg["prompt_sha256"], "cohort_role": "development",
        "stage_scope": "writer_only", "fresh_inference": True, "population_certified": False,
        "baseline_run": str(baseline), "baseline_label": "Före urvalsfixen",
        "baseline_profiles_sha256": sha(baseline / "profiles.jsonl"),
        "cases_sha256": digest([case]), "source_code_hashes": source_code_hashes(),
        "runner_sha256": sha(Path(__file__)), "recovered_detail_ids": recovered,
        "experiment_description": "Ett riktat regressionsprov över samma Asha. Urvalsregeln återger blandat fiktivt material som tidigare föll bort; ett nytt skrivsvar visar om handlingen faktiskt används.",
        "fixed_inputs": ["Person, samplade fakta och hela livsunderlaget", "Valda sakuppgifter och alla tidigare synliga detaljförslag", "Skrivprompt, modell, temperatur och svarbudget"],
        "changed_inputs": ["Versionsmärkt urvalsregel för fiktiva passager med enbart negativa statistiska ankare"],
        "limits": ["One known regression case, not an independent quality or population test.", "The retained draft is not forced into the biography.", "Same prompt but a new stochastic answer; specific wording changes cannot all be attributed to selection."]}
    args.output.mkdir(parents=True, exist_ok=True)
    for name, value in (("manifest.json", manifest), ("cases.json", [case]),
            ("sampled.json", [row]), ("registry.json", read(baseline / "registry.json")),
            ("prompts.json", {"writer": system_prompt(style)}), ("prior_payload.json", old_payload)):
        write_fixed_json(args.output / name, value)
    write_fixed_json(args.output / "input_audit.json", {"cases_sha256": sha(args.output / "cases.json"),
        "base_life_and_statistical_constraints_exact": True, "old_visible_material_exact": True,
        "selected_fact_priorities_exact": True, "recovered_details": [new_material[i] for i in recovered],
        "old_plans": prior["narrative_selection"], "new_plans": {"anchors": anchors, "passages": passages}})
    for rel, expected in manifest["source_code_hashes"].items():
        source, target = ROOT / rel, args.output / "code_snapshot" / rel
        assert sha(source) == expected
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source.read_bytes())
    target = args.output / "code_snapshot/research/rich_personas/methods" / Path(__file__).name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(Path(__file__).read_bytes())
    print(json.dumps({"prepared": 1, "recovered_detail_ids": recovered}))


def infer(args):
    manifest = read(args.output / "manifest.json")
    cases = read(args.output / "cases.json")
    assert manifest["source_code_hashes"] == source_code_hashes()
    assert manifest["runner_sha256"] == sha(Path(__file__))
    assert manifest["cases_sha256"] == digest(cases)
    case = cases[0]
    client = GroundedClient(manifest["model"], key_file=args.key_file, timeout=240)
    result = write_person_prose(case["row"], case["source_profile"]["selected_components"],
        case["life_record"], args.output, client, narrative_seed=manifest["narrative_seed"],
        writer_style=manifest["writer_style"], anchors=case["anchors"], passages=case["passages"])
    profile = {**copy.deepcopy(case["source_profile"]), **result, "recipe": manifest["recipe"],
        "assessment_status": "unreviewed", "population_certified": False,
        "stage_lineage": {"sample_and_life": manifest["baseline_run"], "prose": str(args.output.resolve())}}
    write_fixed_json(args.output / "profiles" / (case["id"] + ".json"), profile)
    (args.output / "profiles.jsonl").write_text(json.dumps(profile, ensure_ascii=False) + "\n")
    write_fixed_json(args.output / "failures.json", [])
    write_fixed_json(args.output / "summary.json", {**cohort_summary([profile]), "expected_n": 1, "fully_completed_n": 1})
    print(json.dumps({"completed": 1, "id": case["id"]}))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source-run", type=Path, required=True)
    ap.add_argument("--person-id", required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--infer", action="store_true")
    ap.add_argument("--key-file")
    args = ap.parse_args()
    infer(args) if args.infer else prepare(args)
